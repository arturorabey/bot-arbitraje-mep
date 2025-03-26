from . import MepKey, BymaTicker
from dataclasses import dataclass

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