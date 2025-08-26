from src.arbitrage_bot.primary.creds import load_creds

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
    self.token = load_creds(broker)["token"] 

# TODO: Esta mal implementado lo del token.