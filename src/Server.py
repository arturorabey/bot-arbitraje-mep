import asyncio
import json
import logging
from typing import AsyncGenerator, TypedDict
from websockets import ServerConnection
from websockets.asyncio.server import serve

from src.arbitrage import BrokerInterface, Price


from .arbitrage.Strategies import MepListStrategy
from .arbitrage import Portfolio
from .primary import symbols
from .primary.client.websocket import WSClient
from .arbitrage import OrderBook

class OrderRow(TypedDict):
  ticker: str
  action: str
  quantity: int
  price: float
  amount: float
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

# type ClientResponse = dict[]
class Response(TypedDict):
  mep_list: list[Price]
  orders_list: list[OrderRow]
  ars: float
  usd: float
async def price_handler():
  tickers_list = []
  with open('./tickers.txt', 'r') as file:
    tickers_list = [line.strip() for line in file.readlines()]
  tickers_list = mep_dict.generateSymbolsList()

  portfolio = Portfolio()
  mep_dict = symbols.createCIMepDict(tickers_list)
  broker = FakeBroker()
  mep_list_strategy = MepListStrategy(
    broker,
    tariff = 0.1,
    minimum_earnings = 0.1,
    volume = 30
  )

  client = WSClient("veta")
  async for price in client.run(tickers_list):
    portfolio.order_book.updatePrice(price.ticker, price)
    loop = asyncio.get_running_loop()
    mep_list = await loop.run_in_executor(None, mep_list_strategy.run, portfolio, tickers_list)
    orders_list = broker.orders_list
    response: Response = {
      "mep_list":mep_list, 
      "orders_list": orders_list, 
      "ars": portfolio.ARS, 
      "usd": portfolio.USD
    }
    yield response

async def ws_server(response_yield_future: AsyncGenerator[Response]):
  async def connection_handler(ws: ServerConnection):
    async for res in response_yield_future:
      ws.send(json.dumps(res))
  async with serve(connection_handler, "", 8000) as server:
    logging.info("Server up!")
    await server.serve_forever()
    logging.warning("server donw!")

async def main():
  response_yield_future = price_handler()
  server_future = ws_server(response_yield_future)
  await server_future
  # asyncio.gather(*[data_future, server_future])