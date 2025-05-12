import logging

import pandas as pd

from src.arbitrage_bot.interfaces import (BymaTicker,
                                                     MepKeyDictionary)

type PrimarySymbol = str

def extract_ticker(symbol: PrimarySymbol):
  # MERV - XMEV - GD29 - CI
  sym = symbol.split(" - ")
  return sym[2]

# src\arbitrage_bot\data\instruments\veta_instruments.pkl
class SymbolsMannager:
  def __init__(self, broker: str):
    self.file_path = f'src/arbitrage_bot/data/instruments/{broker}_instruments.pkl' # TODO: Check if path is correct
    instruments = pd.read_pickle(self.file_path)
    split_index = instruments.index.str.split(' - ', expand=True)

    # transform the MultiIndex "split_index" into a DataFrame
    symbols = split_index.to_frame(index=False)
    symbols.columns = ['market', 'exchange', 'ticker', "type"]
    self.symbols = symbols
  
  def has24hs(self, ticker: BymaTicker):
    return self.symbols[(self.symbols['ticker'] == ticker) & (self.symbols['type'] == '24hs')].shape[0] > 0

  def hasCI(self, ticker: BymaTicker):
    return self.symbols[(self.symbols['ticker'] == ticker) & (self.symbols['type'] == 'CI')].shape[0] > 0

  def get_24hs_tickers(self, tickers: list[BymaTicker]):
    return list(set([t for t in tickers if self.has24hs(t)]))
  
  def get_CI_tickers(self, tickers: list[BymaTicker]):
    return list(set([t for t in tickers if self.hasCI(t)]))

  def get24hs(self, ticker: BymaTicker):
    # Filter the rows with ticker = "AL30" and type = "24hs"
    filtered_rows = self.symbols[(self.symbols['ticker'] == ticker) & (self.symbols['type'] == '24hs')]
    res = ""
    # Check the number of rows
    if len(filtered_rows) > 1:
      raise ValueError(f"More than one row found for ticker = '{ticker}' and type = '24hs'")
    elif len(filtered_rows) == 1:
      res = ' - '.join(filtered_rows.iloc[0])
    else:
      raise ValueError(f"No rows found for ticker = '{ticker}' and type = '24hs'")
    return res

  def getCI(self, ticker: BymaTicker):
    # Filter the rows with ticker = "AL30" and type = "CI"
    filtered_rows = self.symbols[(self.symbols['ticker'] == ticker) & (self.symbols['type'] == 'CI')]
    res = ""
    # Check the number of rows
    if len(filtered_rows) > 1:
      raise ValueError(f"More than one row found for ticker = '{ticker}' and type = 'CI'")
    elif len(filtered_rows) == 1:
      res = ' - '.join(filtered_rows.iloc[0])
    else:
      raise ValueError(f"No rows found for ticker = '{ticker}' and type = 'CI'")
    return res

  def getARS24hs(self, ticker:BymaTicker):
    return self.get24hs(ticker)

  def getUSD24hs(self, ticker:BymaTicker):
    return self.get24hs(f"{ticker}D")

  def getARSCI(self, ticker:BymaTicker):
    return self.getCI(ticker)

  def getUSDCI(self, ticker:BymaTicker):
    return self.getCI(f"{ticker}D")

  def createCITable(self, tickers: list[BymaTicker]):
    USD: list[BymaTicker] = []
    ARS: list[BymaTicker] = []
    # new_tickets: = []
    for t in tickers:
      try:
        USD.append(self.getUSDCI(t))
        ARS.append(self.getARSCI(t))
        # new_tickets.append(t)
      except ValueError as e:
        logging.error(e)

    df = pd.DataFrame({"tickers": tickers, "USD": USD, "ARS": ARS})
    return df
  def create24hsTable(self, tickers: list[BymaTicker]):
    USD: list[BymaTicker] = []
    ARS: list[BymaTicker] = []
    for t in tickers:
      USD.append(self.getUSD24hs(t))
      ARS.append(self.getARS24hs(t))

    df = pd.DataFrame({"tickers": tickers, "USD": USD, "ARS": ARS})
    return df

  def createCIMepDict(self, tickers: list[BymaTicker]):
    df = self.createCITable(tickers)
    mep_dict = MepKeyDictionary()
    for i, row in df.iterrows(): # type: ignore
      mep_dict.add(row['tickers'], row['ARS'], row['USD']) # type: ignore
    return mep_dict