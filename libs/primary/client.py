import json
import logging
from typing import Callable, Optional

import requests
import websocket

from libs.arbitrage.Strategies import Price
from .creds import loadCreds

url = {
  "remarkets": "api.remarkets.primary.com.ar",
  "veta": "api.veta.xoms.com.ar",
}
class APIClient:
  def __init__(
      self, 
      broker: str
  ):
    self.http_url = f"https://{url[broker]}"
    self.ws_url = f"wss://{url[broker]}"
    self.token = loadCreds(broker)["token"]

  # def get(self, endpoint: str, params: Optional[dict] = None) -> dict:
  #   """Send a GET request to the API."""
  #   url = f"{self.base_url}{endpoint}"
  #   headers = {"X-Auth-Token": self.token}
    
  #   response = requests.get(url, headers=headers, params=params)
  #   response.raise_for_status()
  #   return response.json()

class HTTPClient(APIClient):
  def __init__(self, broker: str):
    super().__init__(broker)
  def get(self, endpoint: str, params: Optional[dict] = None) -> dict:
    """Send a GET request to the API."""
    url = f"{self.http_url}{endpoint}"
    headers = {"X-Auth-Token": self.token}
    
    response = requests.get(url, headers=headers, params=params)
    response.raise_for_status()
    return response.json()

def onError(ws: websocket, error):
  logging.error("### error ###\n%s", error.__traceback__())

class WSClient(APIClient):
  def __init__(
      self, 
      broker: str,
      on_price: Callable[[Price], None],
  ):
    super().__init__(broker)
    self.ws = websocket.WebSocketApp(
      url=self.ws_url,
      header={
        "X-Auth-Token": self.token
      },
      on_message= lambda _, message: self.on_message(message, on_price),
      on_error= onError,
      on_close= lambda _: logging.info("### closed ###"),
      on_open = lambda _: self.ws.send(self.subscription_string)
    )
    self.subscription_string = ""
  def on_message(self, message, on_price: Callable[[Price], None]):
    # transform messsage string to JSON, if possible
    print("\n### Received message ###\n", message)
    data = None
    try:
      data = json.loads(message)
    except json.JSONDecodeError:
      print("Received non-JSON message")
    print(data)
    Ticker = data["instrumentId"]["symbol"]
    Bid = data["marketData"]["BI"][0]["price"]
    Ask = data["marketData"]["OF"][0]["price"]

    price = Price(Bid, Ask, Ticker)
    on_price(price)
  def run_forever(self):
    self.ws.run_forever()
  def subscribe_symbols(self, symbols: list[str]):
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
    self.subscription_string = json.dumps(message)
  def stop(self):
    self.ws.close()