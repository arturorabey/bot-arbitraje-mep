import json
import logging
import queue
import sys
from typing import AsyncGenerator, Optional

import requests
import websockets
from websockets import ClientConnection, Data, InvalidURI
from websockets.asyncio.client import connect

from src.arbitrage_bot.arbitrage.prices import BymaPrice
from src.arbitrage_bot.interfaces import PrimarySymbol

from . import APIClient
from .symbols import extract_ticker

LOGGER = logging.getLogger(__name__) # TODO: Make this logger actually work

class HTTPClient(APIClient):
  def __init__(self, broker: str):
    super().__init__(broker)
  def get(self, endpoint: str, params: Optional[dict[str,str]] = None) -> dict[str,str]: # Added types to dicts
    """Send a GET request to the API."""
    url = f"{self.http_url}{endpoint}"
    headers = {"X-Auth-Token": self.token}
    
    response = requests.get(url, headers=headers, params=params)
    response.raise_for_status()
    return response.json()
  
class WSClient(APIClient):
  def __init__(
      self, 
      broker: str,
  ):
    super().__init__(broker)
    self.ws: None | ClientConnection = None
    # self.__queue = queue.Queue()

  @staticmethod # Made static
  def _parse_message(msg: Data):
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
  
  @staticmethod 
  def _create_subscribe_str(symbols: list[PrimarySymbol]) -> str: # Made static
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
    # Maybe a Queue is better for this
    try:
      async with connect(self.ws_url, additional_headers={"X-Auth-Token": self.token}) as ws:
        logging.debug("STARTED CONNECTION")
        self.ws = ws
        subscription_string = WSClient._create_subscribe_str(symbols)
        logging.debug(f"SEND SUBSCRIPTION STRING\n{subscription_string}")
        await ws.send(subscription_string)
        logging.debug(f"SENDED SUBSCRIPTION STRING")
        async for message in ws:
          logging.debug(f"RECEIVED MESSAGE:\n{message}")
          try:
            price = WSClient._parse_message(message)
            yield price
          except TypeError as e:
            logging.error(f"Error parsing message \n {message}\n {e}")
            pass
          except IndexError as e:
            logging.error(f"Error parsing message \n {message}\n {e}")
            pass
    except InvalidURI as e:
      logging.error("Check that you are logged in before running the server")
      if self.ws:
        await self.ws.close()
      raise e
    except websockets.exceptions.ConnectionClosed as e:
      logging.error("connection closed, trying to reconnect")
      if self.ws:
        await self.ws.close()
      # To reconnect, create a recursive async generator.
      async for price in self.run(symbols):
        yield price 
    except websockets.exceptions.InvalidMessage as e:
      logging.error(e, exc_info=sys.exc_info())
      # ¿Should I try to reconnect after invalid message?
      
    
  async def stop(self):
    if self.ws is not None:
        await self.ws.close()