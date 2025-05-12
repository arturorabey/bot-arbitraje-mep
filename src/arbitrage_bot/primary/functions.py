import pandas as pd

# TODO: Think a better name for this .py
# TODO: Are these functions being used? 

def createInstrumentsTable(data : pd.DataFrame): # TODO: Check if data is a DataFrame,
  market = []
  symbol = []
  cficode = []
  for inst in data["instruments"]:
    market.append(inst["instrumentId"]["marketId"])
    symbol.append(inst["instrumentId"]["symbol"]) # TODO: Check this types
    cficode.append(inst["cficode"])
  instruments = pd.DataFrame({"market":market,"symbol":symbol,"cficode":cficode})
  instruments.set_index("symbol", inplace=True)
  return instruments
  
# def extractPrice(data):
#   bid = data["marketData"]["BI"][0]["price"]
#   ask = data["marketData"]["OF"][0]["price"]
#   p = Price(bid, ask)
#   return p

# def bulkPriceRequest(client: HTTPClient, symbols: list[str]):
#   prices = []
#   for symbol in symbols:
#     params = {
#       "symbol": symbol,
#       "marketId": "ROFX",
#       "entries": "BI,OF,LA,OP,CL,SE,OI"
#     }
#     data = client.get("/rest/marketdata/get", params)
#     price = extractPrice(data)
#     prices.append(price)
#   return prices
