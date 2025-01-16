import yaml
# import requests as req
import pandas as pd
# import os

def loadCreds(env = "primary"):
  """Carga las credenciales en credenciales_primary.yml

  Returns:
      dict: {"token": str, "refresh": str}
  """
  creds = None
  with open(f"./credenciales_{env}.yml", 'r') as f:
    creds = yaml.safe_load(f) 
  return creds

def createInstrumentsTable(data):
  market = []
  symbol = []
  cficode = []
  instrumentos = pd.DataFrame()
  for inst in data["instruments"]:
    market.append(inst["instrumentId"]["marketId"])
    symbol.append(inst["instrumentId"]["symbol"])
    cficode.append(inst["cficode"])
  instruments = pd.DataFrame({"market":market,"symbol":symbol,"cficode":cficode})
  instruments.set_index("symbol", inplace=True)
  return instruments
  