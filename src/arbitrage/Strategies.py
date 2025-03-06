import logging
import math

from .MepIinfo import MEPDictionary 

from .Price import Price 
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

class TickersInfo():
  def __init__(self, name: str, symbol_usd:str, symbol_ars:str):
    self.name = name
    self.symbol_usd = symbol_usd
    self.symbol_ars = symbol_ars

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
    volume: int,
    mep_dict: MEPDictionary = MEPDictionary()
    ):

    self.broker = broker
    self.lastOrderBook: OrderBook = None
    self.tariff: float = tariff
    self.minimum_earnings: float = minimum_earnings
    self.volume = volume
    self.mep_dict = mep_dict 

  # The order book object shouldn't be modified by the strategy
  # The strategy should only read the order book.
  
  # def updateOrderBook(self, lastOrderBook: OrderBook):
  #   self.lastOrderBook = lastOrderBook

  def Corrected_MEP(self, portfolio: Portfolio, ARS:str, USD:str, symbol: str):
    T = 1 - self.tariff
    p_ARS = portfolio.order_book.get(ARS)
    p_USD = portfolio.order_book.get(USD)
    bid = p_ARS.bid / p_USD.ask * (math.pow(T,2))
    ask = p_ARS.ask / p_USD.bid * (math.pow(T,2))
    mep = Price(bid, ask)
    mep.symbol = symbol
    return mep 

  def sellUSD(self, portfolio: Portfolio, tickers: TickersInfo):
    PRICE_ARS = portfolio.order_book.get(tickers.A_ARS)
    PRICE_USD = portfolio.order_book.get(tickers.A_USD)

    # Buy A assets in USD
    logging.info(f"Buying {self.volume} {tickers.name} assets in USD")
    self.broker.buy(tickers.symbol_usd, self.volume, PRICE_USD.bid)
    portfolio.addAssets(tickers.name, self.volume)

    # Sell A assets in ARS
    logging.info(f"Selling {self.volume} {tickers.A} assets in ARS")
    self.broker.sell(tickers.symbol_ars, self.volume, PRICE_ARS.ask)
    portfolio.removeAssets(tickers.name, self.volume)
  
  def buyUSD(self, portfolio: Portfolio, tickers: TickersInfo):
    PRICE_ARS = portfolio.order_book.get(tickers.symbol_ars)
    PRICE_USD = portfolio.order_book.get(tickers.symbol_usd)

    # Buy B assets in ARS
    logging.info(f"Buying {self.volume} {tickers.name} assets in ARS")
    self.broker.buy(tickers.B_ARS, self.volume, PRICE_ARS.bid)
    portfolio.addAssets(tickers.B, self.volume)
    # Sell B assets in USD
    logging.info(f"Selling {self.volume} {tickers.B} assets in USD")
    self.broker.sell(tickers.B_USD, self.volume, PRICE_USD.ask)
    # Remove the same quantity of B assets and parking
    logging.info(f"Removing {tickers.B} parking")
    portfolio.removeParking(tickers.B, self.volume)
    portfolio.removeAssets(tickers.B,self.volume)
    
  
  def arbitrage(self, portfolio: Portfolio, tickers: TickersInfo):

    self.sellUSD(portfolio, tickers)
    self.buyUSD(portfolio, tickers)
    
    logging.info(f"Arbitrage done, buying {self.volume} {A} assets and selling {self.volume} {B} assets")
    portfolio.depositUSD(self.volume * B_ASSET_USD.ask)
  
  def run(self, portfolio: Portfolio, A: str, B: str):
    if not self.mep_dict.isInside(A) or not self.mep_dict.isInside(B):
      raise ValueError("One or both of the given tickers are not in the MEP dictionary.")

    # --------------------------------- 'A' asset -------------------------------- #
    # Get tickers in ARS and USD for B
    A_TICKER_ARS = self.mep_dict.getARS(A)
    A_TICKER_USD = self.mep_dict.getUSD(A)

    # Get the MEP and assets for A
    A_MEP = self.Corrected_MEP(portfolio, A_TICKER_ARS, A_TICKER_USD)
    # A_ASSET_ARS = portfolio.order_book.get(A_TICKER_ARS)
    # A_ASSET_USD = portfolio.order_book.get(A_TICKER_USD)

    # --------------------------------- 'B' asset -------------------------------- #
    # Get the tickers in ARS and USD for B
    B_TICKER_ARS = self.mep_dict.getARS(B)
    B_TICKER_USD = self.mep_dict.getUSD(B)
    
    # get MEP and assets for B
    B_MEP = self.Corrected_MEP(portfolio, B_TICKER_ARS, B_TICKER_USD)
    # B_ASSET_ARS = portfolio.order_book.get(B_TICKER_ARS)
    # B_ASSET_USD = portfolio.order_book.get(B_TICKER_USD)


    # --------------------------------- Arbitrage -------------------------------- #
    T = 1 - self.tariff
    buy_B_MEP_ratio = (A_MEP.bid / B_MEP.ask) * (math.pow(T,2))
    # buy_A_MEP_ratio = (B_MEP.bid / A_MEP.ask) * (math.pow(T,2))

    logging.info(f"Buy {B}/{A} MEP ratio: {buy_B_MEP_ratio}")
    if buy_B_MEP_ratio > 1 + self.minimum_earnings:
      if not portfolio.hasParking(A):
        return

      # Buy A assets in USD
      logging.info(f"Buying {self.volume} {A} assets in USD")
      self.broker.buy(A_TICKER_USD, self.volume, A_ASSET_USD.bid)
      portfolio.addAssets(A, self.volume)
      # Sell A assets in ARS
      logging.info(f"Selling {self.volume} {A} assets in ARS")
      self.broker.sell(A_TICKER_ARS, self.volume, A_ASSET_ARS.ask)
      portfolio.removeAssets(A, self.volume)

      # Buy B assets in ARS
      logging.info(f"Buying {self.volume} {B} assets in ARS")
      self.broker.buy(B_TICKER_ARS, self.volume, B_ASSET_ARS.bid)
      portfolio.addAssets(B, self.volume)
      # Sell B assets in USD
      logging.info(f"Selling {self.volume} {B} assets in USD")
      self.broker.sell(B_TICKER_USD, self.volume, B_ASSET_USD.ask)
      # Remove the same quantity of B assets and parking
      logging.info(f"Removing {B} parking")
      portfolio.removeParking(B, self.volume)
      portfolio.removeAssets(B,self.volume)
      
      logging.info(f"Arbitrage done, buying {self.volume} {A} assets and selling {self.volume} {B} assets")
      portfolio.depositUSD(self.volume * B_ASSET_USD.ask)

class MepListStrategy(MepStrategy):
  def __init__(self, *args, **keywargs):
    super(*args, **keywargs)
    
  def createMepList(self, portfolio: Portfolio, tickers: list[str]):
    mep_list: list[Price] = []
    for t in tickers:
      ars = self.mep_dict.getARS(t)
      usd = self.mep_dict.getUSD(t)
      mep = self.Corrected_MEP(portfolio, ars, usd, t)
      mep_list.append(mep)

    return mep_list
  
  def run(self, portfolio, tickers: list[str]):
    mep_list: list[Price] = self.createMepList(portfolio, tickers)
    ordered_ask = sorted(mep_list, key=lambda mep: mep.ask)
    ordered_bid = sorted(mep_list, key=lambda mep: mep.bid)

    greatest_ask = ordered_ask[-1]
    greatest_bid = ordered_bid[0]

    
