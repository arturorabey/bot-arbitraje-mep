import pandas as pd
from pathlib import Path
from . import PrimarySymbol, byma_ticker_translator

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # Directorio del script actual

class BymaTickerTranslator():
  """
  Translate BymaTicker into PrimarySymbol
  """
  def __init__(self, broker:  str):
    
    self.file_path = BASE_DIR / 'instruments' / f'{broker}_instruments.pkl' 
    instruments: pd.DataFrame = pd.read_pickle(self.file_path)
    split_index = instruments.index.str.split(' - ', expand=True)

    # transform the MultiIndex "split_index" into a DataFrame
    symbols = split_index.to_frame(index=False)
    symbols.columns = ['market', 'exchange', 'ticker', "type"]
    self.symbols = symbols

  def get_CI_symbol(self, ticker: BymaTickerTranslator) -> PrimarySymbol:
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

  def getARSCI(self, ticker:str) -> PrimarySymbol:
    return self.get_CI_symbol(ticker)

  def getUSDCI(self, ticker:str) -> PrimarySymbol:
    return self.get_CI_symbol(f"{ticker}D")