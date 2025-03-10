import json
import logging
from typing import AsyncGenerator, Callable
from websockets import ClientConnection, InvalidURI
from websockets.asyncio.client import connect

from ...primary.symbols import extract_ticker
from ...arbitrage import Price
from . import APIClient

LOGGER = logging.getLogger(__name__)

def parse_message(msg):
    data = None
    try:
      data = json.loads(msg)
    except json.JSONDecodeError as e:
      print("Received non-JSON message")
      print(e)
    print(data)
    symbol = data["instrumentId"]["symbol"]
    Ticker = extract_ticker(symbol)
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
  async def run(self, symbols: list[str]) -> AsyncGenerator[Price, None]:
    try:
      async with connect(self.ws_url, additional_headers={"X-Auth-Token": self.token}) as ws:
        logging.debug("STARTED CONNECTION")
        self.ws = ws
        subscription_string = create_subscribe_str(symbols)
        logging.debug(f"SEND SUBSCRIPTION STRING\n{subscription_string}")
        await ws.send(subscription_string)
        logging.debug(f"SENDED SUBSCRIPTION STRING")
        async for message in ws:
          logging.debug(f"RECEIVED MESSAGE:\n{message}")
          price = parse_message(message)
          yield price
    except InvalidURI as e:
      logging.error("Check that you are logged in before running the server")
      raise e
    
  def stop(self):
    if self.ws == None:
      pass
    self.ws.close()