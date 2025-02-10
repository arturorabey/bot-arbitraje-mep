from libs.arbitrage.Strategies import Price
from libs.primary.client import WSClient

if __name__ == "__main__":
  client = WSClient("veta", lambda x: print(x))
  client.subscribe_symbols(["MERV - XMEV - AL30 - 24hs"])
  client.run_forever()