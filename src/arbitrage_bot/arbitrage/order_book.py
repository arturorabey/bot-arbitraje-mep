
from src.arbitrage_bot.arbitrage.prices import Price
from src.arbitrage_bot.interfaces import BymaTicker
from src.arbitrage_bot.translator import MepKey

type ListPrice = list[Price] 
# type DictPrice = dict[BymaTicker, BymaPrice] | dict[MepKey, MepPrice] | dict[MepKey|BymaPrice, MepPrice|BymaPrice]
class OrderBook:
  """
  The order book contains the last head of the bid and ask orders of a ticker.
  Doesn't hold an "Historic", and doesn't know the different orders that are
  running in the current time, just the "cheapest" bid and the "cheapest" ask
  """
  # OJO! ESTO SOLO DEBE RECIBIR BymaPrice. ¿No?
  def __init__(self):
    self.orders: dict[BymaTicker|MepKey, Price] = {}

  @staticmethod
  def copy(order_book: 'OrderBook'):
    copy_book = OrderBook()
    copy_book.orders = dict(order_book.orders)
    return copy_book
  
  def count(self):
    return len(self.orders.keys())
  
  def get_ticker_lists(self):
    return list(self.orders.keys())
  
  def updatePrice(self, price: Price):
    id = price.get_id()
    self.orders[id] = price

  def updateManyPrices(self, prices: ListPrice):
    for p in prices:
      id = p.get_id()
      self.orders[id] = p

  def get(self, ticker: str) -> Price:
    try:
      return self.orders[ticker]
    except KeyError as e:
      raise e
    
  def is_in(self, ticker: str) -> bool:
    return ticker in self.get_ticker_lists()
      
  def __str__(self):
    res = ""
    for k in self.orders.keys():
      res += f"{k}: {str(self.orders[k])}\n"
    return res