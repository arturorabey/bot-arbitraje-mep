import math
from .BrokerInterface import BrokerInterface

"""
EN LOS PARKEADOS SE PUEDE COMPRAR Y/O VENDER DOLARES.
EN LOS NO PARKEADO SÓLO SE PUEDE VENDER DÓLARES.

¿Qué papales tineen un MEP < MEP AL30 al cierre de la rueda?
"""

class BondsPortfolio:
  def __init__(self):
    self.BondsPosition = {}
    self.BondsParking = {}
    # self.BondArbitrage = []
  def hasParking(self, bondName: str, amount: int):
    if len(self.BondsParking) == 0:
      return False
    if self.BondsParking[bondName] < amount:
      return False
    return True
  def addBonds(self, ticker:str, volume: int):
    if not (ticker in self.BondsPosition):
      self.BondsPosition[ticker] = volume

    self.BondsPosition[ticker] += volume
  def addParking(self, ticker:str, volume: int):
    if not (ticker in self.BondsParking):
      self.BondsParking[ticker] = volume

    self.BondsParking[ticker] += volume

class Price:
  def __init__(self, bid: float, ask: float):
    self.bid = bid
    self.ask = ask
  def __str__(self):
    return f"Bid: {self.bid:.2f} | Ask: {self.ask:.2f}"

class OrderBook:
  """
  The order book contains the last head of the bid and ask orders of a ticker.
  Doesn't hold an "Historic", and doesn't know the different orders that are
  running in the current time, just the "cheapest" bid and the "cheapest" ask
  """
  def __init__(self):
    self.Orders = {}
  def updatePrice(self, ticker:str, price: Price):
    self.Orders[ticker] = price
  def updateManyPrices(self, tickers: list[str], prices: list[Price]):
    _len = len(tickers)
    allSameLength = len(tickers) == len(prices)
    if not allSameLength:
      raise TypeError("tickers list, bids list and asks list must be all of the same length")
    
    self.Orders = {}
    for i in range(0,_len):
      self.Orders[tickers[i]] = prices[i]
  def get(self, ticker: str) -> Price :
    return self.Orders[ticker]
  def __str__(self):
    res = ""
    for k in self.Orders.keys():
      res += f"{k}: {str(self.Orders[k])}\n"
    return res

class Arbitrage:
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
    # self.bondsPortfolio: BondsPortfolio = BondsPortfolio
    # self. 
  def updateOrderBook(self, lastOrderBook: OrderBook):
    self.lastOrderBook = lastOrderBook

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

    ratio_compra_B = (priceA.bid / priceB.ask) * (math.pow(T,2))
    return ratio_compra_B
  def run(self, portfolio: BondsPortfolio, A: str, B: str):
    ratio_compra_B = self.calculateRatio(A,B)
    if ratio_compra_B > 1 + self.minimum_earnings:
      portfolio.hasParking(A)
      self.broker.sell(A, )
      self.broker.buy(B)