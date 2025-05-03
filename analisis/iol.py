import yaml
import requests as req
import pandas as pd
import os

DATOS = "./datos/"

def loadCreds():
  """Carga las credenciales en credenciales_iol.yml

  Returns:
      dict: {"token": str, "refresh": str}
  """
  creds = None
  with open("./credenciales_iol.yml", 'r') as f: # TODO: Change to importlib.resources (for portability)
    creds = yaml.safe_load(f) 
  return creds

def _createPath(ticker):
  return DATOS + f"{ticker}.pkl"

def _loadTicker(ticker: str):
  path = _createPath(ticker)
  return pd.read_pickle(path)
def _pullTicker(ticker: str, token: str):
  # do request
  url = f"https://api.invertironline.com/api/v2/bCBA/Titulos/{ticker}/Cotizacion/seriehistorica/2024-01-01/2025-01-01/sinAjustar"
  headers = {"Authorization": "Bearer " + token}
  r = req.get(url, headers=headers)

  # parse data
  data = r.json()
  prices = []
  dates = []
  if (not isinstance(data, list)):
    raise TypeError(f"Returned data isn't a list, check for authentication\n{data}")
  for row in data:
    prices.append(row["ultimoPrecio"])
    dates.append(row["fechaHora"])
  
  # clean dataframe
  df = pd.DataFrame(data={"Price": prices, "Date": dates}) 
  df["Date"] = pd.to_datetime(df["Date"], format="ISO8601")
  df.set_index("Date", inplace=True)
  
  return df 

def _checkTicker(ticker: str):
  path = _createPath(ticker)
  return os.path.exists(path)

def getTicker(ticker: str, token: str):
  if _checkTicker(ticker):
    return _loadTicker(ticker)
  df = _pullTicker(ticker, token)
  path = _createPath(ticker)
  df.to_pickle(path)
  return df