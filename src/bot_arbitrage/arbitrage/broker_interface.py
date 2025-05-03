from abc import abstractmethod
from ..interfaces import BymaTicker, byma_ticker_translator
from ..interfaces import byma_ticker_translator

class BrokerInterface():
  byma_traslator: byma_ticker_translator
  @abstractmethod
  def __init__(self):
    pass
  @abstractmethod
  def buy(self, ticker: BymaTicker, quantity: int, price: float):
    pass
  @abstractmethod
  def sell(self, ticker: BymaTicker, quantity: int, price: float):
    pass