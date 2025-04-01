import asyncio
import json
import logging
from typing import AsyncGenerator, TypedDict
from websockets import ServerConnection
from websockets.asyncio.server import serve
from dataclasses import asdict 

from src.arbitrage.Strategies import MepListStrategy
# from src.arbitrage.Price import MepPrice 
from src.arbitrage.Portfolio import Portfolio
from src.arbitrage.BrokerInterface import BrokerInterface
from src.primary import symbols
from src.primary.client.websocket import WSClient

class OrderRow(TypedDict):
  ticker: str
  action: str
  quantity: int
  price: float
  cost: float
class FakeBroker(BrokerInterface):
  def __init__(self):
    self.orders_list: list[OrderRow] = []
    pass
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

# type ClientResponse = dict[]
class Response(TypedDict):
  mep_list: list[dict[str, str]]
  orders_list: list[OrderRow]
  ars: float
  usd: float
async def price_handler():
  portfolio = Portfolio()
  sm = symbols.SymbolsMannager("veta")
  broker = FakeBroker()

  subscribe_tickers_list = []
  with open('./tickers.txt', 'r') as file:
    subscribe_tickers_list = [line.strip() for line in file.readlines()]
  subscribe_tickers_set = set(subscribe_tickers_list)

  mep_dict = sm.createCIMepDict(subscribe_tickers_list)
  subscribe_symbols_list = mep_dict.generateSymbolsList()

  mep_list_strategy = MepListStrategy(
    broker,
    tariff = 0.1,
    minimum_earnings = 0.1,
    volume = 30,
    mep_dict=mep_dict
  )

  portfolio.depositARS(1_000_000)
  portfolio.depositUSD(1_000)
  
  client = WSClient("veta")
  async for price in client.run(subscribe_symbols_list):
    if price is None:
      continue
    
    portfolio.order_book.updatePrice(price)
    
    if portfolio.order_book.count() < 2:
      continue

    loop = asyncio.get_running_loop()
    tickers_list = portfolio.order_book.get_ticker_lists()
    tickers_set = set(tickers_list)
    tickers_to_arbitrate = list(tickers_set & subscribe_tickers_set )
    mep_list = mep_list_strategy.last_mep_list
    try:
      mep_list = await loop.run_in_executor(None, mep_list_strategy.run, portfolio, tickers_to_arbitrate)
    except ValueError as e: # type: ignore
      # pass
      continue
    orders_list = broker.orders_list

    mep_list_dict = [asdict(x) for x in mep_list]
    # orders_list_dict = [asdict(x) for x in orders_list]
    response: Response = {
      "mep_list": mep_list_dict,
      "orders_list": orders_list, 
      "ars": portfolio.ars, 
      "usd": portfolio.usd
    }
    yield response

async def ws_server(response_yield_future: AsyncGenerator[Response, None]):
  async def connection_handler(ws: ServerConnection):
    logging.info("new connection")
    async for res in response_yield_future:
      await ws.send(json.dumps(res))
  
  async with serve(connection_handler, "", 8000) as server:
    logging.info("Server up!")
    await server.serve_forever()
    logging.warning("server donw!")

async def run_ws_server():
  response_yield_future = price_handler()
  server_future = ws_server(response_yield_future)
  await server_future
  # asyncio.gather(*[data_future, server_future])