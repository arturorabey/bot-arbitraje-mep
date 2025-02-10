import math

from .MepIinfo import DiccionarioMEP

from . import Price
from . import Portfolio, OrderBook, BrokerInterface

# from .BrokerInterface import BrokerInterface

"""
EN LOS PARKEADOS SE PUEDE COMPRAR Y/O VENDER DOLARES.
EN LOS NO PARKEADO SÓLO SE PUEDE VENDER DÓLARES.

¿Qué papales tineen un MEP < MEP AL30 al cierre de la rueda?
"""


# ESTRATEGIA MEP, ejemplo
# Tengo 1100 en ARS
# Tengo 1 USD

# BONO_1 = 1100
# BONO_1D = 1

# BONO_2 = 1200
# BONO_2D = 1

# ratio_compro_1 = 12/11 = 1.09

# == VENDO MEP_BONO2 ==
# COMPRO BONO_2D
# VENDO BONO_2

# == COMPRO MEP_BONO1 ==
# COMPRO BONO_1
# VENDO BONO 2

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

  # def calculateRatio(self, A:str, B:str):
  #   T = 1 - self.tariff

  #   priceA = self.lastOrderBook.get(A)
  #   priceB = self.lastOrderBook.get(B)

  #   buy_ratio = (priceA.bid / priceB.ask) * (math.pow(T,2))
  #   return buy_ratio, priceA, priceB

  def run(self, portfolio: Portfolio, A: str, B: str):
    if not self.MEPDict.isInside(A) or not self.MEPDict.isInside(B):
      raise ValueError("One or both of the given tickers are not in the MEP dictionary.")

    # --------------------------------- 'A' asset -------------------------------- #
    # Get tickers in ARS and USD for B
    A_TICKER_ARS = self.MEPDict.getARS(A)
    A_TICKER_USD = self.MEPDict.getUSD(A)

    # Get the MEP and assets for A
    A_MEP = self.Corrected_MEP(A_TICKER_ARS, A_TICKER_USD)
    A_ASSET_ARS = portfolio.get(A_TICKER_ARS)
    A_ASSET_USD = portfolio.get(A_TICKER_USD)

    # --------------------------------- 'B' asset -------------------------------- #
    # Get the tickers in ARS and USD for B
    B_TICKER_ARS = self.MEPDict.getARS(B)
    B_TICKER_USD = self.MEPDict.getUSD(B)
    
    # get MEP and assets for B
    B_MEP = self.Corrected_MEP(B_TICKER_ARS, B_TICKER_USD)
    B_ASSET_ARS = portfolio.get(B_TICKER_ARS)
    B_ASSET_USD = portfolio.get(B_TICKER_USD)


    # --------------------------------- Arbitrage -------------------------------- #
    T = 1 - self.tariff
    buy_B_MEP_ratio = (A_MEP.bid / B_MEP.ask) * (math.pow(T,2))
    # buy_A_MEP_ratio = (B_MEP.bid / A_MEP.ask) * (math.pow(T,2))

    if buy_B_MEP_ratio > 1 + self.minimum_earnings:
      if not portfolio.hasParking(A):
        return

      # Buy A assets in USD
      self.broker.buy(A_TICKER_USD, self.volume, A_ASSET_USD.bid)
      portfolio.addAssets(A, self.volume)
      # Sell A assets in ARS
      self.broker.sell(A_TICKER_ARS, self.volume, A_ASSET_ARS.ask)
      portfolio.removeAssets(A, self.volume)

      # Buy B assets in ARS
      self.broker.buy(B_TICKER_ARS, self.volume, B_ASSET_ARS.bid)
      portfolio.addAssets(B, self.volume)
      # Sell B assets in USD
      self.broker.sell(B_TICKER_USD, self.volume, B_ASSET_USD.ask)
      # Remove the same quantity of B assets and parking
      portfolio.removeParking(B, self.volume)
      portfolio.removeAssets(B,self.volume)
      
      portfolio.depositUSD(self.volume * B_ASSET_USD.ask)