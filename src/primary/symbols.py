import pandas as pd
import logging

from ..arbitrage.TickersInfo import MEPDictionary

def extract_ticker(symbol: str):
  # MERV - XMEV - GD29 - CI
  sym = symbol.split(" - ")
  return sym[2]

class SymbolsMannager:
  def __init__(self, broker: str):
    self.file_path = f'./instruments/{broker}_instruments.pkl'
    instruments = pd.read_pickle(self.file_path)
    split_index = instruments.index.str.split(' - ', expand=True)

    # transform the MultiIndex "split_index" into a DataFrame
    symbols = split_index.to_frame(index=False)
    symbols.columns = ['market', 'exchange', 'ticker', "type"]
    self.symbols = symbols
  

  def get24hs(self, ticker: str):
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

  def getCI(self, ticker: str):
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

  def getARS24hs(self, ticker:str):
    return self.get24hs(ticker)

  def getUSD24hs(self, ticker:str):
    return self.get24hs(f"{ticker}D")

  def getARSCI(self, ticker:str):
    return self.getCI(ticker)

  def getUSDCI(self, ticker:str):
    return self.getCI(f"{ticker}D")

  def createCITable(self, tickers: list[str]):
    USD = []
    ARS = []
    new_tickets = []
    for t in tickers:
      try:
        USD.append(self.getUSDCI(t))
        ARS.append(self.getARSCI(t))
        new_tickets.append(t)
      except ValueError as e:
        logging.error(e)

    df = pd.DataFrame({"tickers": new_tickets, "USD": USD, "ARS": ARS})
    return df
  def create24hsTable(self, tickers: list[str]):
    USD = []
    ARS = []
    for t in tickers:
      USD.append(self.getUSD24hs(t))
      ARS.append(self.getARS24hs(t))

    df = pd.DataFrame({"tickers": tickers, "USD": USD, "ARS": ARS})
    return df

  def createCIMepDict(self, tickers: list[str]):
    df = self.createCITable(tickers)
    mep_dict = MEPDictionary()
    for i, row in df.iterrows():
      mep_dict.add(row['tickers'], row['ARS'], row['USD'])
    return mep_dict