
from .Price import BymaPrice, MepPrice, get_price_id
from ..Interfaces import BymaTicker, MepKey

type ListPrice = list[BymaPrice] | list[MepPrice] | list[BymaPrice | MepPrice]
# type DictPrice = dict[BymaTicker, BymaPrice] | dict[MepKey, MepPrice] | dict[MepKey|BymaPrice, MepPrice|BymaPrice]
class OrderBook:
  """
  The order book contains the last head of the bid and ask orders of a ticker.
  Doesn't hold an "Historic", and doesn't know the different orders that are
  running in the current time, just the "cheapest" bid and the "cheapest" ask
  """
  # OJO! ESTO SOLO DEBE RECIBIR BymaPrice. ¿No?
  def __init__(self):
    self.orders: dict[BymaTicker|MepKey, BymaPrice|MepPrice] = {}
  def count(self):
    return len(self.orders.keys())
  def get_ticker_lists(self):
    return list(self.orders.keys())
  def updatePrice(self, price: BymaPrice | MepPrice):
    id = get_price_id(price)
    self.orders[id] = price
  def updateManyPrices(self, prices: ListPrice):
    for p in prices:
      id = get_price_id(p)
      self.orders[id] = p
  def get(self, ticker: str) -> BymaPrice | MepPrice :
    try:
      return self.orders[ticker]
    except KeyError as e:
      raise e
  def is_in(self, ticker: str) -> bool:
    if ticker in self.get_ticker_lists():
      return True
    return False
  def __str__(self):
    res = ""
    for k in self.orders.keys():
      res += f"{k}: {str(self.orders[k])}\n"
    return res