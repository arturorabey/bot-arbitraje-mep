import asyncio
from datetime import datetime
import pandas as pd

# from src.arbitrage.Price import MepPrice 
from src.primary import symbols
from src.primary.client.websocket import WSClient

async def run_data_pull():
  sm = symbols.SymbolsMannager("veta")

  subscribe_tickers_list = []
  with open('./tickers.txt', 'r') as file: # TODO: Change to importlib.resources (for portabilty)
    subscribe_tickers_list = [line.strip() for line in file.readlines()]

  mep_dict = sm.createCIMepDict(subscribe_tickers_list)
  subscribe_symbols_list = mep_dict.generateSymbolsList()

  
  cols = ["ticker", "datetime", "bid", "ask"]
  data_frame = pd.DataFrame(columns=cols) 
  client = WSClient("veta")
  async for price in client.run(subscribe_symbols_list):
    if price is None:
      continue

    new_row = pd.Series([price.byma_ticker, datetime.now(), price.bid, price.ask], index=cols)
    data_frame = pd.concat([data_frame, new_row.to_frame().T], ignore_index=True)
    print("\t Actual Df\n", data_frame.tail(5))
    data_frame.to_csv("./ticker_price_example.csv")
    
if __name__ == "__main__":
  asyncio.run(run_data_pull())
