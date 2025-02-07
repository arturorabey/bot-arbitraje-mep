import math

from . import Price
from . import BondsPortfolio, OrderBook, BrokerInterface

# from .BrokerInterface import BrokerInterface

"""
EN LOS PARKEADOS SE PUEDE COMPRAR Y/O VENDER DOLARES.
EN LOS NO PARKEADO SÓLO SE PUEDE VENDER DÓLARES.

¿Qué papales tineen un MEP < MEP AL30 al cierre de la rueda?
"""

class MepInfo:
  def __init__(self, ARS:str, USD:str):
    self.ARS = ARS
    self.USD = USD 
class DiccionarioMEP:
  def __init__(self):
    self.diccionarioMEP: dict[str, MepInfo] = {}
  def getARS(self, ticker:str):
    return self.diccionarioMEP[ticker].ARS
  def getUSD(self, ticker:str):
    return self.diccionarioMEP[ticker].USD
  def add(self, ticker:str, ARS:str, USD:str):
    self.diccionarioMEP[ticker] = MepInfo(ARS, USD)
class MepStrategy:
  """
  Attributes:
    lastOrderBook (OrderBook): is the order book available for the arbitrage.
    volume(int): the quantity of securities to sell on each operation.
    tariff (float): the costs of each transaction in %.
    minimum_earnings (float): the minimum earnings in % expected to make an order.
  """
  def __init__(
    self,
    broker: BrokerInterface,
    tariff: float, 
    minimum_earnings: float, 
    volume: int):

    self.broker = broker
    self.lastOrderBook: OrderBook = None
    self.tariff: float = tariff
    self.minimum_earnings: float = minimum_earnings
    self.volume = volume
    self.MEPDict: DiccionarioMEP = DiccionarioMEP()

  def updateOrderBook(self, lastOrderBook: OrderBook):
    self.lastOrderBook = lastOrderBook

  # This should be in a differente module, but for the sake of simplicity, I'll leave it here.
  def Corrected_MEP(self, ARS:str, USD:str):
    T = 1 - self.tariff
    p_ARS = self.lastOrderBook.get(ARS)
    p_USD = self.lastOrderBook.get(USD)
    bid = p_ARS.bid / p_USD.ask * (math.pow(T,2))
    ask = p_ARS.ask / p_USD.bid * (math.pow(T,2))
    MEP = Price(bid, ask)
    return MEP

  def calculateRatio(self, A:str, B:str):
    T = 1 - self.tariff

    priceA = self.lastOrderBook.get(A)
    priceB = self.lastOrderBook.get(B)

    buy_ratio = (priceA.bid / priceB.ask) * (math.pow(T,2))
    return buy_ratio, priceA, priceB

  def run(self, portfolio: BondsPortfolio, A: str, B: str):
    buy_ratio, priceA, priceB = self.calculateRatio(A,B)

    if buy_ratio > 1 + self.minimum_earnings:
      if not portfolio.hasParking(A):
        return
      self.broker.sell(A, self.volume, priceA.ask)
      portfolio.removeParking(A, self.volume)
      portfolio.removeBonds(A, self.volume)
      self.broker.buy(B, self.volume, priceB.bid)
      portfolio.addBonds(B, self.volume)