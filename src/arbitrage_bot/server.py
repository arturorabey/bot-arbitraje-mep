import asyncio
import queue
import json
import logging
from dataclasses import asdict
from typing import AsyncGenerator, TypedDict
from datetime import datetime

import websockets
from websockets import ServerConnection
from websockets.asyncio.server import serve

# from src.arbitrage.Price import MepPrice 
from src.arbitrage_bot.arbitrage.prices import BymaPrice
from src.arbitrage_bot.arbitrage.portfolio import Portfolio
from src.arbitrage_bot.arbitrage.strategies import MepListStrategy
from src.arbitrage_bot.interfaces import BrokerInterface
from src.arbitrage_bot.primary.clients import WSClient
from src.arbitrage_bot.primary.symbols import *

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s'
)

type OrdersList = list[OrderRow]
class OrderRow(TypedDict):
  ticker: str
  action: str
  quantity: int
  price: float
  cost: float
class FakeBroker(BrokerInterface):
  def __init__(self):
    self.orders_list: OrdersList = []
    # The use of queue.Queue is because the "run" method in a "Strategy" class
    # is executed in a separate thread, via "loop.run_executor" in
    # "price_handler".
    self._order_queue: queue.Queue[OrdersList] = queue.Queue()
    self.stream = True

  def buy(self, ticker: str, quantity: int, price:float):
    values: OrderRow = {
      "ticker":ticker,
      "action": "Buy",
      "quantity": quantity,
      "price": price,
      "cost": price * quantity
      }
    
    logging.info("On Buy: %s", values)
    self.orders_list.append(values)
    try:
      self._order_queue.put(self.orders_list.copy())
    # Notice that this shouldn't throw an exception, because we are using a blocking queue.
    except queue.Full as e:
      logging.error("Order queue is full, unable to broadcast new order.")
      self._order_queue.put(self.orders_list.copy())  # Retry adding the current order

  def sell(self, ticker: str, quantity: int, price: float):
    values: OrderRow = {
      "ticker":ticker,
      "action": "Sell",
      "quantity": quantity,
      "price": price,
      "cost": price * quantity
      }
    logging.info("On Sell: %s", values)
    self.orders_list.append(values)
    # Notice that this shouldn't throw an exception, because we are using a blocking queue.
    try:
      self._order_queue.put(self.orders_list.copy())
    # Notice that this shouldn't throw an exception, because we are using a blocking queue.
    except queue.Full as e:
      logging.error("Order queue is full, unable to broadcast new order.")
      self._order_queue.put(self.orders_list.copy())  # Retry adding the current order

  async def order_stream(self) -> AsyncGenerator[OrdersList, None]:
    """
    An async generator that yields the updated orders list after each buy or sell action.
    
    Yields:
        A copy of the current orders list
    """
    while self.stream:
      if not self._order_queue.empty():
        # Get the orders list from the queue
        try:
          orders = self._order_queue.get(block=False)
          yield orders
        except queue.Empty:
          logging.error("Order queue is empty, unable to retrieve orders.")
          continue
  def stop(self):
    self.stream = False
    logging.info("Orders stream stopped")

# TODO: transform this into a fuckin class
current_run = f"./logs/prices_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.csv"
current_run_cols = ["ticker", "datetime", "bid", "ask"]
tickers_log: list[BymaTicker] = []
datetime_log: list[datetime] = []
ask_log: list[float] = []
bid_log: list[float] = []

async def save_new_price(price: BymaPrice):
    tickers_log.append(price.byma_ticker)
    datetime_log.append(datetime.now())
    ask_log.append(price.ask)
    bid_log.append(price.bid)
    
    df = pd.DataFrame({"ticker": tickers_log, "datetime": datetime_log, "bid": bid_log, "ask": ask_log})
    df.to_csv(current_run)

class StrategyResponse(TypedDict):
  ordered_mep_bid: list[dict[str, str]]
  ordered_mep_ask: list[dict[str, str]]
  ars: float
  usd: float
async def price_handler(broker: FakeBroker):
  portfolio = Portfolio()
  sm = SymbolsMannager("veta")

  subscribe_tickers_list = []
  with open('./tickers.txt', 'r') as file:
    subscribe_tickers_list = [line.strip() for line in file.readlines()]
  subscribe_tickers_set = set(subscribe_tickers_list)

  mep_dict = sm.createCIMepDict(subscribe_tickers_list)
  subscribe_symbols_list = mep_dict.generateSymbolsList()

  mep_list_strategy = MepListStrategy(
    broker=broker,
    tariff=0,
    minimum_earnings=0,
    money_volume=1000,
    mep_dict=mep_dict
  )

  portfolio.depositARS(100_000_000)
  portfolio.depositUSD(1_000_000)
  
  client = WSClient("veta")
  async for price in client.run(subscribe_symbols_list):
    if price is None:
      continue
    
    portfolio.order_book.updatePrice(price)
    
    # only gods knows why is this here
    # TODO: comment this
    if portfolio.order_book.count() < 2:
      continue

    asyncio.create_task(save_new_price(price))

    loop = asyncio.get_running_loop()
    tickers_list = portfolio.order_book.get_ticker_lists()
    tickers_set = set(tickers_list)
    tickers_to_arbitrate = list(tickers_set & subscribe_tickers_set )
    try:
      await loop.run_in_executor(None, mep_list_strategy.run, portfolio, tickers_to_arbitrate)
    except ValueError as e:
      # pass
      continue

    ordered_mep_bid = [asdict(x) for x in mep_list_strategy.last_ordered_bid]
    ordered_mep_ask = [asdict(x) for x in mep_list_strategy.last_ordered_ask]
    # orders_list_dict = [asdict(x) for x in orders_list]
    response: StrategyResponse = {
      "ordered_mep_bid": ordered_mep_bid,
      "ordered_mep_ask": ordered_mep_ask,
      "ars": portfolio.ars, 
      "usd": portfolio.usd
    }
    yield response

connections : list[ServerConnection] = [] # Added type
async def new_connection(ws: ServerConnection):
    logging.info(f"New client {ws} connected")
    try:
        connections.append(ws)
        async for _ in ws:
            pass
    except websockets.exceptions.ConnectionClosed:
        logging.info('Client desconnected')
    finally:
        if ws in connections:
            connections.remove(ws) 

async def broadcast_price(broker: FakeBroker):
  async for strategy_response in price_handler(broker):
    if connections:
      try:
          res: dict[str, str | StrategyResponse] = {"type": "strategy_response", "data": strategy_response}
          await asyncio.gather(*(client.send(json.dumps(res)) for client in connections))
      except Exception as e:
          logging.error(f"Error during broadcast: {e}")  

async def broadcast_orders_list(broker: FakeBroker):
  async for orders in broker.order_stream():
    if connections:
      res: dict[str, str | OrdersList] = {"type": "orders_list","data": orders}
      try:
          await asyncio.gather(*(client.send(json.dumps(res)) for client in connections))
      except Exception as e:
        logging.error(f"Error during broadcast: {e}")

async def ws_server():
  async with serve(new_connection, "", 8000) as server:
    logging.info("Server up!")
    await server.serve_forever()
    logging.warning("server donw!")


async def run_ws_server():
  broker = FakeBroker()
  server_future = ws_server()
  asyncio.create_task(broadcast_price(broker))
  asyncio.create_task(broadcast_orders_list(broker))
  await server_future
  # asyncio.gather(*[data_future, server_future])

# TODO:
# logging.info and logging.error writes to a file "bot_log_{date}_{hour:min:sec}.log"