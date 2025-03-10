import json
from typing import AsyncGenerator, Callable
from websockets import ClientConnection
from websockets.asyncio.client import connect

from arbitrage import Price
from . import APIClient

def parse_message(msg):
    data = None
    try:
      data = json.loads(msg)
    except json.JSONDecodeError:
      print("Received non-JSON message")
    print(data)
    Ticker = data["instrumentId"]["symbol"]
    Bid = data["marketData"]["BI"][0]["price"]
    Ask = data["marketData"]["OF"][0]["price"]
    price = Price(Bid, Ask, Ticker)
    return price

def create_subscribe_str(symbols: list[str]):
    products = []
    for symbol in symbols:
      products.append({"symbol": symbol, "marketId": "ROFX"})
    message = {
      "type": "smd",
      "level": 1,
      "entries": ["OF", "BI"],
      "products": products,
      "depth": 2
    }
    return json.dumps(message)
  
class WSClient(APIClient):
  def __init__(
      self, 
      broker: str,
  ):
    super().__init__(broker)
    self.ws: None | ClientConnection = None
  async def run(self, symbols: list[str]) -> AsyncGenerator[Price]:
    async with connect() as ws:
      subscription_string = create_subscribe_str(symbols)
      ws.send(subscription_string)
      self.ws = ws
      async for message in ws:
        price = parse_message(message)
        yield price
    
  def stop(self):
    if self.ws == None:
      pass
    self.ws.close()