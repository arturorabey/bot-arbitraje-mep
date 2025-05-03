from abc import abstractmethod
from ..Interfaces import BymaTicker, BymaTickerTranslator
from ..Interfaces.BymaTickerTranslator import BymaTickerTranslator

class BrokerInterface():
  byma_traslator: BymaTickerTranslator
  @abstractmethod
  def __init__(self):
    pass
  @abstractmethod
  def buy(self, ticker: BymaTicker, quantity: int, price: float):
    pass
  @abstractmethod
  def sell(self, ticker: BymaTicker, quantity: int, price: float):
    pass