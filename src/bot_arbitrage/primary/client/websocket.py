import json
import logging
from typing import AsyncGenerator 
from websockets import ClientConnection, Data, InvalidURI
from websockets.asyncio.client import connect

from ...primary.symbols import extract_ticker
from ...arbitrage.price import BymaPrice
from ...interfaces import PrimarySymbol
from . import APIClient

# TODO: Search for the inicialization of this logger and actually use it
LOGGER = logging.getLogger(__name__)

class WSClient(APIClient): # Encapsuled functions into this class.
  def __init__(self, broker: str):
    super().__init__(broker)
    self.ws: None | ClientConnection = None

  # TODO: This method is intended for internanl use only. Statich method
  @staticmethod
  def _parse_message(msg: Data) -> None | BymaPrice: # Added type 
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

  # TODO: This method is intended for internanl use only. Statich method
  @staticmethod
  def _create_subscribe_str(symbols: list[PrimarySymbol]) -> str:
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

  async def run(self, symbols: list[str]) -> AsyncGenerator[BymaPrice | None, None]:
    try:
      async with connect(self.ws_url, additional_headers={"X-Auth-Token": self.token}) as ws:
        logging.debug("STARTED CONNECTION")
        self.ws = ws
        subscription_string : str = WSClient._create_subscribe_str(symbols)
        logging.debug(f"SEND SUBSCRIPTION STRING\n{subscription_string}")
        await ws.send(subscription_string)
        logging.debug(f"SENDED SUBSCRIPTION STRING")
        async for message in ws:
          logging.debug(f"RECEIVED MESSAGE:\n{message}")
          price = WSClient._parse_message(message)
          yield price
    except InvalidURI as e:
      logging.error("Check that you are logged in before running the server")
      raise e
  
  # TODO: this function is not being used. Should be removed.
  async def stop(self):
    if self.ws is not None:
        await self.ws.close()