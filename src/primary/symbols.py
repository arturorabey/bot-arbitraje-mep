import pandas as pd
import logging

from ..arbitrage.TickersInfo import MEPDictionary

instruments = pd.read_pickle('./datos/veta_instruments.pkl')
split_index = instruments.index.str.split(' - ', expand=True)

# transform the MultiIndex "split_index" into a DataFrame
symbols = split_index.to_frame(index=False)
symbols.columns = ['market', 'exchange', 'ticker', "type"]
# transform the MultiIndex "split_index" into a DataFrame
symbols = split_index.to_frame(index=False)
symbols.columns = ['market', 'exchange', 'ticker', "type"]

def get24hs(ticker: str):
  # Filter the rows with ticker = "AL30" and type = "24hs"
  filtered_rows = symbols[(symbols['ticker'] == ticker) & (symbols['type'] == '24hs')]
  res = ""
  # Check the number of rows
  if len(filtered_rows) > 1:
    raise ValueError(f"More than one row found for ticker = '{ticker}' and type = '24hs'")
  elif len(filtered_rows) == 1:
    res = ' - '.join(filtered_rows.iloc[0])
  else:
    raise ValueError(f"No rows found for ticker = '{ticker}' and type = '24hs'")
  return res

def getCI(ticker: str):
  # Filter the rows with ticker = "AL30" and type = "CI"
  filtered_rows = symbols[(symbols['ticker'] == ticker) & (symbols['type'] == 'CI')]
  res = ""
  # Check the number of rows
  if len(filtered_rows) > 1:
    raise ValueError(f"More than one row found for ticker = '{ticker}' and type = 'CI'")
  elif len(filtered_rows) == 1:
    res = ' - '.join(filtered_rows.iloc[0])
  else:
    raise ValueError(f"No rows found for ticker = '{ticker}' and type = 'CI'")
  return res

def getARS24hs(ticker:str):
  return get24hs(ticker)

def getUSD24hs(ticker:str):
  return get24hs(f"{ticker}D")

def getARSCI(ticker:str):
  return getCI(ticker)

def getUSDCI(ticker:str):
  return getCI(f"{ticker}D")

def createCITable(tickers: list[str]):
  USD = []
  ARS = []
  new_tickets = []
  for t in tickers:
    try:
      USD.append(getUSDCI(t))
      ARS.append(getARSCI(t))
      new_tickets.append(t)
    except ValueError as e:
      logging.error(e)

  df = pd.DataFrame({"tickers": new_tickets, "USD": USD, "ARS": ARS})
  return df
def create24hsTable(tickers: list[str]):
  USD = []
  ARS = []
  for t in tickers:
    USD.append(getUSD24hs(t))
    ARS.append(getARS24hs(t))

  df = pd.DataFrame({"tickers": tickers, "USD": USD, "ARS": ARS})
  return df

def createCIMepDict(tickers: list[str]):
  df = createCITable(tickers)
  mep_dict = MEPDictionary()
  for i, row in df.iterrows():
    mep_dict.add(row['tickers'], row['ARS'], row['USD'])
  return mep_dict