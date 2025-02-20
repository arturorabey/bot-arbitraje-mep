
class MepInfo:
  def __init__(self, ARS:str, USD:str):
    self.ARS = ARS
    self.USD = USD 

class MEPDictionary:
  """
  A class to manage a dictionary of MEP information.

  Attributes:
  -----------
  diccionarioMEP : dict[str, MepInfo]
    A dictionary where the key are internal symbols (str) and the value is an
    instance of MepInfo containing ARS and USD XOMS symbols.

  Methods:
  --------
  getARS(ticker: str) -> str:
    Returns the ARS value for the given ticker.
  
  getUSD(ticker: str) -> str:
    Returns the USD value for the given ticker.
  
  add(ticker: str, ARS: str, USD: str) -> None:
    Adds a new entry to the dictionary with the given ticker, ARS, and USD values.
  
  isInside(ticker: str) -> bool:
    Checks if the given ticker is present in the dictionary.
  """
  def __init__(self):
    self.__dict: dict[str, MepInfo] = {}
    self.tickers = []
  def getARS(self, ticker:str):
    return self.__dict[ticker].ARS
  def getUSD(self, ticker:str):
    return self.__dict[ticker].USD
  def add(self, ticker:str, ARS:str, USD:str):
    self.__dict[ticker] = MepInfo(ARS, USD)
    self.tickers.append(ticker)
  def generateSymbolsList(self):
    symbols_list = []
    for t in self.tickers:
      symbols_list.append(self.getARS(t))
      symbols_list.append(self.getUSD(t))
    return symbols_list
  def isInside(self, ticker:str):
    return ticker in self.__dict