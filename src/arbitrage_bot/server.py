import asyncio
import json
import logging
from dataclasses import asdict
from typing import TypedDict

import websockets
from websockets import ServerConnection
from websockets.asyncio.server import serve

# from src.arbitrage.Price import MepPrice 
from src.arbitrage_bot.arbitrage.portfolio import Portfolio
from src.arbitrage_bot.arbitrage.strategies import MepListStrategy
from src.arbitrage_bot.interfaces import BrokerInterface
from src.arbitrage_bot.primary.clients import WSClient
from src.arbitrage_bot.primary.symbols import *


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


class Response(TypedDict):
  ordered_mep_bid: list[dict[str, str]]
  ordered_mep_ask: list[dict[str, str]]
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
    broker=broker,
    tariff=0.1,
    minimum_earnings=0.1,
    money_volume=1000,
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
    try:
      await loop.run_in_executor(None, mep_list_strategy.run, portfolio, tickers_to_arbitrate)
    except ValueError as e: # type: ignore
      # pass
      continue
    orders_list = broker.orders_list

    ordered_mep_bid = [asdict(x) for x in mep_list_strategy.last_ordered_bid]
    ordered_mep_ask = [asdict(x) for x in mep_list_strategy.last_ordered_ask]
    # orders_list_dict = [asdict(x) for x in orders_list]
    response: Response = {
      "ordered_mep_bid": ordered_mep_bid,
      "ordered_mep_ask": ordered_mep_ask,
      "orders_list": orders_list, 
      "ars": portfolio.ars, 
      "usd": portfolio.usd
    }
    yield response

connections : list[ServerConnection] = [] # Added type
async def new_connection(ws: ServerConnection):
    logging.info(f"New client {ws} connected")
    try:
        connections.append(ws)
        async for msg in ws:
            pass
    except websockets.exceptions.ConnectionClosed:
        print('Client desconnected')
    finally:
        if ws in connections:
            connections.remove(ws) 

async def broadcast_price():
  async for res in price_handler():
    if connections:
        try:
            await asyncio.gather(*(client.send(json.dumps(res)) for client in connections if None != client))
        except Exception as e:
            print(e)

async def ws_server():
  async with serve(new_connection, "", 8000) as server:
    logging.info("Server up!")
    await server.serve_forever()
    logging.warning("server donw!")


async def run_ws_server():
  server_future = ws_server()
  asyncio.create_task(broadcast_price())
  await server_future
  # asyncio.gather(*[data_future, server_future])