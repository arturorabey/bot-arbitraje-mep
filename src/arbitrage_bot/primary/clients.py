import json
import logging
import queue
import sys
from typing import AsyncGenerator, Optional, TypedDict

import requests
import websockets
from websockets import ClientConnection, Data, InvalidURI
from websockets.asyncio.client import connect

from src.arbitrage_bot.arbitrage.prices import BymaPrice
from src.arbitrage_bot.id_types import PrimarySymbol


from . import APIClient
from .symbols import extract_ticker

LOGGER = logging.getLogger(__name__) # TODO: Make this logger actually work

class HTTPClient(APIClient):
  def __init__(self, broker: str):
    super().__init__(broker)

  def get(self, endpoint: str, params: Optional[dict[str,str]] = None) -> dict[str,str]: # Added types to dicts
    # PARAMETRIZAR
    """Send a GET request to the API."""
    url = f"{self.http_url}{endpoint}"
    headers = {"X-Auth-Token": self.token}
    # PARAMITRAZR
    response = requests.get(url, headers=headers, params=params)
    response.raise_for_status()
    return response.json()
  
  def account_report(self, account: str):
    res = self.get(f"/rest/risk/accountReport/{account}")
    return res
  
  def positions(self, account: str):
    return self.get(f"/rest/risk/position/getPositions/{account}")
  
  def last_price(self, symbol:str, market_id:str):
    parameters = {
      "marketId":market_id,
      "symbol": symbol,
      "entries":["BI,OF,LA"],
    }
    return self.get("/rest/marketdata/get", params=parameters)
  
  def buy(self,market_id, ticker: str, price: float, 
          quantity: int, account,
          ord_type: str = "Limit", tif: str = "Day"):
    return self.operation(market_id, ticker, price, quantity, account, 'Buy', ord_type, tif)

  def sell(self,market_id, ticker: str, price: float,
          quantity: int, account,
          ord_type: str = "Limit", tif: str = "Day"):
    return self.operation(market_id, ticker, price, quantity, account, 'Sell', ord_type, tif)

  def operation(self, market_id, ticker: str, price: float, quantity: int, account, side,
             ord_type: str = "Limit", tif: str = "Day") -> dict[str,str]:
        """
        Envía una orden de venta a Primary y devuelve el order_id.
        """
        params = {
            "marketId": market_id,
            "symbol": ticker,
            "price": price,
            "orderQty": quantity,
            "ordType": ord_type,
            "side": side,
            "timeInForce": tif,
            "account": str(account),  # en string para la query
        }

        return self.get("/rest/order/newSingleOrder", params=params)

  def cancel_order(self, cl_ord_id: str, proprietary) -> dict[str,str]:
        """
        Cancela una orden en Primary usando el clOrdId original.
        Devuelve el nuevo clOrdId generado para la cancelación.
        """
        params = {
            "clOrdId": cl_ord_id,
            "proprietary": proprietary,
        }
        return self.get("/rest/order/cancelById", params=params)

class WSMarketDataClient(APIClient):
  def __init__(
      self, 
      broker: str,
  ):
    super().__init__(broker)
    self.ws: None | ClientConnection = None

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
        subscription_string = WSMarketDataClient._create_subscribe_str(symbols)
        logging.debug(f"SEND SUBSCRIPTION STRING\n{subscription_string}")
        await ws.send(subscription_string)
        logging.debug(f"SENDED SUBSCRIPTION STRING")
        async for message in ws:
          logging.debug(f"RECEIVED MESSAGE:\n{message}")
          try:
            price = WSMarketDataClient._parse_message(message)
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

class OrderStatus(TypedDict):
  order_id: str
  symbol: str
  status: str
  text: str

class WSOrdersClient(APIClient):
  def __init__(
      self, 
      broker: str,
  ):
    super().__init__(broker)
    self.ws: None | ClientConnection = None
  
  @staticmethod
  def subscription_string():
    req = {"type":"os"}
    return json.dumps(req)
  
  @staticmethod
  def parse_response(msg: Data):
    data = None
    try:
      data = json.loads(msg)
    except json.JSONDecodeError as e:
      print("Received non-JSON message")
      print(e)
    
    if data == None:
      return None
    
    if data["type"] != "or":
      logging.info(f"Order report received an unexpected message:\n{data}")
      return None


    order_report = data["orderReport"] 
    order_id = order_report["orderId"]
    symbol = order_report["instrumentId"]["symbol"]
    status = order_report["status"]
    text = order_report["text"]

    return OrderStatus(
      order_id=order_id, 
      symbol=symbol, 
      status=status, 
      text=text
    )

  async def run(self, on_action = None):
    try:
      async with connect(self.ws_url, additional_headers={"X-Auth-Token": self.token}) as websocket:
        logging.debug("STARTED CONNECTION")
        self.ws = websocket
        subscription_string = self.subscription_string()

        logging.debug(f"SEND SUBSCRIPTION STRING\n{subscription_string}")
        await websocket.send(subscription_string)
        logging.debug("SENDED SUBSCRIPTION STRING")

        async for message in websocket:
          logging.debug(f"RECEIVED ORDER:\n{message}")

          try:
            order = self.parse_response(message)
            yield order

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
      # TODO: Cambiar esto.
      async for order in self.run():
        yield order
    
    except websockets.exceptions.InvalidMessage as e:
      logging.error(e, exc_info=sys.exc_info())
    