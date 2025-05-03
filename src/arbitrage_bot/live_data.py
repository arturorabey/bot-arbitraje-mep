from src.arbitrage_bot.arbitrage.Price import *
from src.arbitrage_bot.primary.clients import WSClient

if __name__ == "__main__":
  client = WSClient("veta", lambda x: print(x)) # what does this lambda does?
  client.subscribe_symbols(["MERV - XMEV - AL30 - 24hs"]) #  TODO: suscribe_symbols does not exists.
  client.run_forever() # TODO: run_forever does not exists. If this .py is deprecated, delete.