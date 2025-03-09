from typing import Optional
from . import APIClient

import requests

url = {
  "remarkets": "api.remarkets.primary.com.ar",
  "veta": "api.veta.xoms.com.ar",
}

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