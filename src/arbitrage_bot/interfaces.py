from abc import abstractmethod
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from arbitrage_bot.primary.order_mannager import OrderManager

from . import BymaTicker, MepKey, PrimarySymbol

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # Directorio del script actual

class BymaTickerTranslator(): 
  """
  Translate BymaTicker into PrimarySymbol
  """
  def __init__(self, broker:  str):
    
    self.file_path = BASE_DIR / 'src' / 'arbitrage_bot' / 'data' / 'instruments' / f'{broker}_instruments.pkl' # TODO; Not a good practice to manage in this way the paths. Check if the change is done correctlye
    instruments: pd.DataFrame = pd.read_pickle(self.file_path)
    split_index = instruments.index.str.split(' - ', expand=True)

    # transform the MultiIndex "split_index" into a DataFrame
    symbols = split_index.to_frame(index=False)
    symbols.columns = ['market', 'exchange', 'ticker', "type"]
    self.symbols = symbols

  def get_CI_symbol(self, ticker: BymaTicker) -> PrimarySymbol: #TODDO: Check types. Corrected ticker : BymaTickerTranslator to ticker: BymaTicker
      # Filter the rows with ticker = "AL30" and type = "CI"
      filtered_rows = self.symbols[(self.symbols['ticker'] == ticker) & (self.symbols['type'] == 'CI')]
      res = ""
      # Check the number of rows
      if len(filtered_rows) > 1:
        raise ValueError(f"More than one row found for ticker = '{ticker}' and type = 'CI'")
      elif len(filtered_rows) == 1:
        res : str = ' - '.join(filtered_rows.iloc[0]) # type: ignore # TODO: Check type
      else:
        raise ValueError(f"No rows found for ticker = '{ticker}' and type = 'CI'")
      return res

  def getARSCI(self, ticker:str) -> PrimarySymbol: # TODO: deprecate Symbols
    return self.get_CI_symbol(ticker)

  def getUSDCI(self, ticker:str) -> PrimarySymbol:
    return self.get_CI_symbol(f"{ticker}D")
  
@dataclass
class MepKeyInfo:
  ars_ticker: BymaTicker
  usd_ticker: BymaTicker

class MepKeyDictionary:
  def __init__(self):
    self.__dict: dict[MepKey, MepKeyInfo] = {}
    self.tickers: list[str] = []
  def getARS(self, mep_key:MepKey) -> BymaTicker:
    try:
      return self.__dict[mep_key].ars_ticker
    except KeyError:
      raise KeyError(f"Ticker {mep_key} not found in dictionary")
  def getUSD(self, ticker:str) -> BymaTicker:
    try:
      return self.__dict[ticker].usd_ticker
    except KeyError:
      raise KeyError(f"Ticker {ticker} not found in dictionary")
  def add(self, ticker:str, ars_ticker:BymaTicker, usd_ticker:BymaTicker):
    self.__dict[ticker] = MepKeyInfo(ars_ticker, usd_ticker)
    self.tickers.append(ticker)
  def generateSymbolsList(self):
    symbols_list: list[BymaTicker] = []
    for t in self.tickers:
      symbols_list.append(self.getARS(t))
      symbols_list.append(self.getUSD(t))
    return symbols_list
  def isInside(self, ticker:str):
    return ticker in self.__dict
  
class BrokerInterface():
  byma_traslator: BymaTickerTranslator
  order_manager: OrderManager
  @abstractmethod
  def __init__(self):
    pass
  @abstractmethod
<<<<<<< Updated upstream
  def buy(self, ticker: BymaTicker, quantity: int, price: float, execution_id):
    pass
  @abstractmethod
  def sell(self, ticker: BymaTicker, quantity: int, price: float, execution_id):
=======
  def buy(self, ticker: BymaTicker, quantity: int, price: float, execution_id: int):
    pass
  @abstractmethod
  def sell(self, ticker: BymaTicker, quantity: int, price: float, execution_id: int):
>>>>>>> Stashed changes
    pass


 