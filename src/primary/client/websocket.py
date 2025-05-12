import json
import logging
from typing import AsyncGenerator 
from websockets import ClientConnection, Data, InvalidURI
from websockets.asyncio.client import connect

from ...primary.symbols import extract_ticker
from ...arbitrage.Price import BymaPrice
from ...Interfaces import PrimarySymbol
from . import APIClient

LOGGER = logging.getLogger(__name__)

def parse_message(msg: Data):
    data = None
    try:
      data = json.loads(msg)
    except json.JSONDecodeError as e:
      print("Received non-JSON message")
      print(e)
    
    if data == None:
      return None
    symbol = data["instrumentId"]["symbol"]
    Ticker = extract_ticker(symbol)
    Bid = data["marketData"]["BI"][0]["price"]
    Ask = data["marketData"]["OF"][0]["price"]
    price = BymaPrice(Bid, Ask, Ticker)
    return price

def create_subscribe_str(symbols: list[PrimarySymbol]) -> str:
    products = []
    for symbol in symbols:
      products.append({"symbol": symbol, "marketId": "ROFX"}) # type: ignore
    message = { # type: ignore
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
  async def run(self, symbols: list[str]) -> AsyncGenerator[BymaPrice | None, None]:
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
          # data: dict[str, Any] | None = None
          # try:
          #   data = json.loads(message)
          # except json.JSONDecodeError as e:
          #   logging.error(f"Received non-JSON message\n {e}")
          # if data is None:
          #   pass
          # if data["marketData"]["OF"] is None: # type: ignore
          #   logging.info(f"Received None OF\n {message}")
          #   pass
          # if data["marketData"]["BI"] is None: # type: ignore
          #   logging.info(f"Received None OF\n {message}")
          #   pass
          try:
            price = parse_message(message)
            yield price
          except TypeError as e:
            logging.error(f"Error parsing message \n {message}\n {e}")
            pass
          except IndexError as e:
            logging.error(f"Error parsing message \n {message}\n {e}")
            pass
    except InvalidURI as e:
      logging.error("Check that you are logged in before running the server")
      raise e
    
  async def stop(self):
    if self.ws is not None:
        await self.ws.close()