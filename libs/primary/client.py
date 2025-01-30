from typing import Optional

import requests
from .functions import loadCreds

class APIClient:
  def __init__(
      self, 
      base_url: str, 
      env: str
  ):
    self.base_url = base_url
    self.token = loadCreds(env)["token"]

  def get(self, endpoint: str, params: Optional[dict] = None) -> dict:
    """Send a GET request to the API."""
    url = f"{self.base_url}{endpoint}"
    headers = {"X-Auth-Token": self.token}
    
    response = requests.get(url, headers=headers, params=params)
    response.raise_for_status()
    return response.json()