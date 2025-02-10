from typing import Optional
import yaml
import pandas as pd
from ..arbitrage.Strategies import Price

def loadCreds(env = "remarkets"):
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
  for inst in data["instruments"]:
    market.append(inst["instrumentId"]["marketId"])
    symbol.append(inst["instrumentId"]["symbol"])
    cficode.append(inst["cficode"])
  instruments = pd.DataFrame({"market":market,"symbol":symbol,"cficode":cficode})
  instruments.set_index("symbol", inplace=True)
  return instruments
  
def extractPrice(data):
  bid = data["marketData"]["BI"][0]["price"]
  ask = data["marketData"]["OF"][0]["price"]
  p = Price(bid, ask)
  return p
