
from .Price import Price


class OrderBook:
  """
  The order book contains the last head of the bid and ask orders of a ticker.
  Doesn't hold an "Historic", and doesn't know the different orders that are
  running in the current time, just the "cheapest" bid and the "cheapest" ask
  """
  def __init__(self):
    self.orders = {}
  def updatePrice(self, ticker:str, price: Price):
    self.orders[ticker] = price
  def updateManyPrices(self, tickers: list[str], prices: list[Price]):
    _len = len(tickers)
    allSameLength = len(tickers) == len(prices)
    if not allSameLength:
      raise TypeError("tickers list, bids list and asks list must be all of the same length")
    
    for i in range(0,_len):
      self.orders[tickers[i]] = prices[i]
  def get(self, ticker: str) -> Price :
    return self.orders[ticker]
  def __str__(self):
    res = ""
    for k in self.orders.keys():
      res += f"{k}: {str(self.orders[k])}\n"
    return res