import json
import logging
from typing import Callable, Optional

import requests
import websocket

from ...arbitrage.Strategies import Price
from ..creds import loadCreds

class APIClient:
  def __init__(
      self, 
      broker: str
  ):
    self.http_url = f"https://{url[broker]}"
    self.ws_url = f"wss://{url[broker]}"
    self.token = loadCreds(broker)["token"]