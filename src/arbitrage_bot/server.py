import asyncio
import json
import logging
import os
# import queue
import sys
from dataclasses import asdict
from datetime import datetime
from typing import TypedDict

import websockets
from src.arbitrage_bot.arbitrage.portfolio import Portfolio
from src.arbitrage_bot.arbitrage.prices import BymaPrice
from src.arbitrage_bot.arbitrage.strategies import MepListStrategy
# from src.arbitrage_bot.interfaces import BrokerInterface
from src.arbitrage_bot.primary.clients import WSMarketDataClient
from src.arbitrage_bot.primary.symbols import *
from src.arbitrage_bot.broker import Broker
from dotenv import load_dotenv
from websockets import ServerConnection
from websockets.asyncio.server import serve

load_dotenv()

PROVIDER = "veta"
ACCOUNT = "CUENTA_VETA"
PROPRIETARY = None

LOGS_ROOT = os.environ.get('LOGS_ROOT')
LOGS_ERRORS = os.environ.get('LOGS_ERRORS')
LOGS_PRICES = os.environ.get('LOGS_PRICES')
LOGS_ORDERS = os.environ.get('LOGS_ORDERS')
LOGS_GENERAL = os.environ.get('LOGS_GENERAL')

PATHS = [LOGS_ROOT, LOGS_ERRORS, LOGS_PRICES, LOGS_ORDERS, LOGS_GENERAL]
PATH_NAMES = ['LOGS_ROOT', 'LOGS_ERRORS', 'LOGS_PRICES', 'LOGS_ORDERS', 'LOGS_GENERAL']

for path, name in zip(PATHS, PATH_NAMES):
  if path is None:
    raise ValueError(f"Environment variable {name} is not set.")
  if not os.path.exists(path):
    os.makedirs(path, exist_ok=True)


logs_filename = f"{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.log" # general logs will be writen here.

errors_logs_filename = os.path.join(LOGS_ERRORS,logs_filename) # type: ignore
prices_logs_filename = os.path.join(LOGS_PRICES,logs_filename) # type: ignore
orders_logs_filename = os.path.join(LOGS_ORDERS,logs_filename) # type: ignore
general_logs_filename = os.path.join(LOGS_GENERAL,logs_filename) # type: ignore

logging.basicConfig(
    level=logging.INFO,  
    format='%(asctime)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s',
    handlers=[
        logging.FileHandler(general_logs_filename), # writes on the file
        logging.StreamHandler(sys.stdout)         # prints on the console.
    ]
)

error_handler = logging.FileHandler(errors_logs_filename)
error_handler.setLevel(logging.ERROR) 
error_handler.setFormatter(logging.Formatter(
    '%(asctime)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s'
))

logging.getLogger().addHandler(error_handler) # adds the error handler to the logger

# type OrdersList = list[OrderRow]
# class OrderRow(TypedDict):
#   ticker: str
#   action: str
#   quantity: int
#   price: float
#   cost: float

# type PrimaryOrderId = str

# class MoneyAvailable(TypedDict):
#   ars: float
#   usd_d: float

# type Positions = dict[BymaTicker, int]

# class Broker(BrokerInterface):
#   def __init__(self, provider :str,account=ACCOUNT, proprietary=PROPRIETARY):
#     self.orders_list: OrdersList = []
#     # The use of queue.Queue is because the "run" method in a "Strategy" class
#     # is executed in a separate thread, via "loop.run_executor" in
#     # "price_handler".
#     self._order_queue: queue.Queue[OrdersList] = queue.Queue()
#     self.stream = True
#     self.order_manager = OrderManager(provider) 
#     self.http_client = HTTPClient(provider)
#     self.account = account  
#     self.sym = SymbolsMannager(provider)

#   def set_orders_storage(self,storage):
#     self.orders_storage = storage

#   def get_money_available(self):

#     res = self.http_client.account_report(self.account)

#     reports = res["accountData"]["detailedAccountReports"]

#     available_ars = 0
#     available_usdd = 0
#     for rep in reports:
#       available_cash = reports[rep]["availableToOperate"]["cash"]["detailedCash"]
#       available_ars += available_cash["ARS"]
#       available_usdd += available_cash["USD D"]
    
#     return MoneyAvailable(ars = available_ars, usd_d = available_usdd)

#   def get_position(self) -> Positions:
#     res = self.http_client.positions("CUENTA_VETA")

#     positions = {}
#     for pos in res["positions"]:
#       ref = (pos["instrument"]["symbolReference"])
#       positions[ref] = int(pos["buySize"])
    
#     return positions

#   def buy(self, ticker: str, quantity: int, price:float, execution_id: int): # type: ignore # TODO: Ver market id
#     values: OrderRow = {
#       "ticker": ticker,
#       "action": "Buy",
#       "quantity": quantity,
#       "price": price,
#       "cost": price * quantity
#       }
#     logging.info("On Buy: %s", values)
#     self.orders_list.append(values)
#     self._order_queue.put(self.orders_list.copy())
#     response = None
#     primary_symbol = self.sym.getCI(ticker)
#     try:
#       response= self.http_client.buy(
#         market_id="ROFX",
#         #TODO: Replace "ticker" by "prymary_symbol"
#         ticker=primary_symbol,
#         price=price,
#         quantity=quantity,
#         account=self.account
#       ) # Trabar la ejecución hasta que se reciba el id de la orden.
#       # Ok esto que arme mandalo ->>>
#       # <---- Ok lo recibi y lo arme´, este es tu primary_order_id
#       print(response)
#       order:PrimaryOrder = PrimaryOrder('0',
#                                         client_order_id=response['order']['clientId'],
#                                         status=response['status'],
#                                         action=values["action"],
#                                         quantity=values['quantity'],
#                                         price=values['price'],
#                                         cost=values['cost'],
#                                         ticker=values['ticker'],
#                                         text='Order created from Broker',
#                                         datetime=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
#       self.order_manager.add_order(order, execution_id) 
#     except Exception as e:
#       logging.error(f"Error saving new order\nResponse: {response}\n{e}", exc_info=sys.exc_info())

#   def sell(self, ticker: str, quantity: int, price: float, execution_id: int): # type: ignore
#     values: OrderRow = {
#       "ticker":ticker,
#       "action": "Sell",
#       "quantity": quantity,
#       "price": price,
#       "cost": price * quantity
#       }
#     logging.info("On Sell: %s", values)
#     self.orders_list.append(values)
#     self._order_queue.put(self.orders_list.copy())
#     primary_symbol = self.sym.getCI(ticker)
#     try:
#       response = self.http_client.sell(
#       market_id="ROFX",
#       #TODO: Replace "ticker" by "prymary_symbol"
#       ticker=primary_symbol,
#       price=price,
#       quantity=quantity,
#       account=self.account
#   )
#       order:PrimaryOrder = PrimaryOrder('0',
#                                         client_order_id=response['order']['clientId'],
#                                         status=response['status'],
#                                         action=values["action"],
#                                         quantity=values['quantity'],
#                                         price=values['price'],
#                                         cost=values['cost'],
#                                         ticker=values['ticker'],
#                                         text='Order created from Broker',
#                                         datetime=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#                                         )
#       self.order_manager.add_order(order, execution_id) 
#     except Exception as e:
#       logging.error(f"Error saving new order\n{e}", exc_info=sys.exc_info())
  
#   async def order_stream(self) -> AsyncGenerator[OrdersList, None]:
#     """
#     An async generator that yields the updated orders list after each buy or sell action.
#     Yields:
#         A copy of the current orders list
#     """
#     loop = asyncio.get_event_loop()
#     while self.stream:       
#       # Get the orders list from the queue
#       try:
#         orders =  await loop.run_in_executor(None, self._order_queue.get_nowait) 
#         yield orders
#       except queue.Empty:
#         # logging.error("Order queue is empty, unable to retrieve orders.")
#         yield [] # Returns an empty order list

#   def stop(self):
#     self.stream = False
#     logging.info("Orders stream stopped")

# TODO: transform this into a fuckin class

class PriceStorage():
  
  current_run = prices_logs_filename
  # current_run_cols = ["ticker", "action", "quantity", "price", "cost"]
  tickers_log: list[BymaTicker] = []
  datetime_log: list[datetime] = []
  ask_log: list[float] = []
  bid_log: list[float] = []

  def save_new_price(self, price: BymaPrice):

    self.tickers_log.append(price.byma_ticker)
    self.datetime_log.append(datetime.now())
    self.ask_log.append(price.ask)
    self.bid_log.append(price.bid)
    try:
      df = pd.DataFrame({"ticker": self.tickers_log, "datetime": self.datetime_log, "bid": self.bid_log, "ask": self.ask_log})
      df.to_csv(self.current_run)
    except ValueError as e:
      logging.error(f"Error saving new price\n{e}", exc_info=sys.exc_info())

class StrategyResponse(TypedDict):
  ordered_mep_bid: list[dict[str, str]]
  ordered_mep_ask: list[dict[str, str]]
  ars: float
  usd: float
  
async def price_handler(broker: Broker):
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
    minimum_earnings=0.00025,
    money_volume=100,
    mep_dict=mep_dict
  )

  portfolio.depositARS(170_000)
  portfolio.depositUSD(110)
  
  client = WSMarketDataClient(PROVIDER)
  price_storage = PriceStorage()
  async for price in client.run(subscribe_symbols_list):
    if price is None:
      continue
    
    portfolio.order_book.updatePrice(price)
    
    # only god knows why is this here
    # TODO: comment this
    if portfolio.order_book.count() < 2:
      continue

    loop = asyncio.get_running_loop()

    price_storage.save_new_price(price)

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

async def broadcast_price(broker: Broker):
  async for strategy_response in price_handler(broker):
    if connections:
      try:
          res: dict[str, str | StrategyResponse] = {"type": "strategy_response", "data": strategy_response}
          await asyncio.gather(*(client.send(json.dumps(res)) for client in connections))
      except Exception as e:
          logging.error(f"Error during broadcast: {e}", exc_info=sys.exc_info())  

async def broadcast_orders_list(broker: Broker):
  async for orders in broker.order_stream():
    if connections:
      res: dict[str, str | OrdersList] = {"type": "orders_list","data": orders}
      try:
          await asyncio.gather(*(client.send(json.dumps(res)) for client in connections))
      except Exception as e:
        logging.error(f"Error during broadcast: {e}", exc_info=sys.exc_info())

async def ws_server():
  async with serve(new_connection, "", 8000) as server:
    logging.info("Server up!")
    await server.serve_forever()
    logging.warning("server donw!")


async def run_ws_server():
  broker = Broker(provider=PROVIDER, account=ACCOUNT, proprietary="")
  server_future = ws_server()
  asyncio.create_task(broadcast_price(broker))
  asyncio.create_task(broadcast_orders_list(broker))
  await server_future