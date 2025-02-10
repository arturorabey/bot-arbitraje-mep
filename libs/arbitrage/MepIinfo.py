
class MepInfo:
  def __init__(self, ARS:str, USD:str):
    self.ARS = ARS
    self.USD = USD 

class DiccionarioMEP:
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
    self.diccionarioMEP: dict[str, MepInfo] = {}
  def getARS(self, ticker:str):
    return self.diccionarioMEP[ticker].ARS
  def getUSD(self, ticker:str):
    return self.diccionarioMEP[ticker].USD
  def add(self, ticker:str, ARS:str, USD:str):
    self.diccionarioMEP[ticker] = MepInfo(ARS, USD)
  def isInside(self, ticker:str):
    return ticker in self.diccionarioMEP