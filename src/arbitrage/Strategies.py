import logging
import math

from .TickersInfo import MEPDictionary, TickersInfo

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
  def calculateTariff(self, volume: int, price: float):
    return volume * price * self.tariff

  def mep(self, portfolio: Portfolio, ARS: str, USD: str, symbol: str):
    T = 1 - self.tariff
    p_ARS = portfolio.order_book.get(ARS)
    p_USD = portfolio.order_book.get(USD)
    bid = p_ARS.bid / p_USD.ask
    ask = p_ARS.ask / p_USD.bid
    mep = Price(bid, ask)
    mep.symbol = symbol
    return mep 

  def corrected_mep(self, portfolio: Portfolio, ARS:str, USD:str, symbol: str):
    mep = self.mep(portfolio, ARS, USD, symbol)
    mep.bid = mep.bid * math.pow(1 - self.tariff, 2)
    mep.ask = mep.ask * math.pow(1 - self.tariff, 2)
    return mep

  def sellUSD(self, portfolio: Portfolio, ticker: TickersInfo):
    PRICE_ARS = portfolio.order_book.get(ticker.symbol_ars)
    PRICE_USD = portfolio.order_book.get(ticker.symbol_usd)

    buy_tariff = self.calculateTariff(self.volume, PRICE_USD.ask)
    buy_costs = self.volume * PRICE_USD.ask + buy_tariff

    sell_tariff = self.calculateTariff(self.volume, PRICE_ARS.bid)
    sell_returns = self.volume * PRICE_ARS.bid - sell_tariff

    if portfolio.USD < buy_costs:
      raise ValueError(f"Can't sell {self.volume} {ticker.name} assets in USD, because there are not enough USD")

    # Buy A assets in USD
    logging.info(f"Buying {self.volume} {ticker.name} assets in USD")
    self.broker.buy(ticker.symbol_usd, self.volume, PRICE_USD.ask)
    portfolio.addAssets(ticker.name, self.volume)
    portfolio.removeUSD(buy_costs)

    # Sell A assets in ARS
    logging.info(f"Selling {self.volume} {ticker.name} assets in ARS")
    self.broker.sell(ticker.symbol_ars, self.volume, PRICE_ARS.bid)
    portfolio.depositARS(sell_returns)
    portfolio.removeAssets(ticker.name, self.volume)
  
  def buyUSD(self, portfolio: Portfolio, tickers: TickersInfo):
    PRICE_ARS = portfolio.order_book.get(tickers.symbol_ars)
    PRICE_USD = portfolio.order_book.get(tickers.symbol_usd)

    buy_tariff = self.calculateTariff(self.volume, PRICE_ARS.ask)
    buy_costs = self.volume * PRICE_ARS.ask + buy_tariff

    sell_tariff = self.calculateTariff(self.volume, PRICE_USD.bid)
    sell_returns = self.volume * PRICE_USD.bid - sell_tariff

    if not portfolio.hasParking(tickers.name, self.volume):
      raise ValueError(f"Can't buy {self.volume} {tickers.name} assets in USD, because there are no parking assets")
    
    if portfolio.ARS < buy_costs:
      raise ValueError(f"Can't buy {self.volume} {tickers.name} assets in USD, because there are not enough ARS")

    # Buy B assets in ARS
    logging.info(f"Buying {self.volume} {tickers.name} assets in ARS")
    self.broker.buy(tickers.symbol_ars, self.volume, PRICE_ARS.ask)
    portfolio.addAssets(tickers.name, self.volume)
    portfolio.removeARS(buy_costs)

    # Sell B assets in USD
    logging.info(f"Selling {self.volume} {tickers.name} assets in USD")
    self.broker.sell(tickers.symbol_usd, self.volume, PRICE_USD.bid)
    sell_tariff = self.calculateTariff(self.volume, PRICE_USD.bid)
    portfolio.depositUSD(sell_returns)
    
    # Remove the same quantity of B assets and parking
    logging.info(f"Removing {tickers.name} parking")
    portfolio.removeParking(tickers.name, self.volume)
    portfolio.removeAssets(tickers.name,self.volume)
    return
    
  
  def arbitrage(self, portfolio: Portfolio, sell_tickers: TickersInfo, buy_tickers: TickersInfo):

    self.sellUSD(portfolio, sell_tickers)
    self.buyUSD(portfolio, buy_tickers)
    
    logging.info(f"Arbitrage done, buying {self.volume} {A} assets and selling {self.volume} {B} assets")
    portfolio.depositUSD(self.volume * B_ASSET_USD.ask)
  
  def run(self, portfolio: Portfolio, A: str, B: str):
    if not self.mep_dict.isInside(A) or not self.mep_dict.isInside(B):
      raise ValueError("One or both of the given tickers are not in the MEP dictionary.")

    # --------------------------------- 'A' asset -------------------------------- #
    # Get tickers in ARS and USD for B
    A_TICKER_ARS = self.mep_dict.getARS(A)
    A_TICKER_USD = self.mep_dict.getUSD(A)
    A_TICKERS_INFO = TickersInfo(A, A_TICKER_USD, A_TICKER_ARS)

    # Get the MEP and assets for A
    A_MEP = self.corrected_mep(portfolio, A_TICKER_ARS, A_TICKER_USD)

    # --------------------------------- 'B' asset -------------------------------- #
    # Get the tickers in ARS and USD for B
    B_TICKER_ARS = self.mep_dict.getARS(B)
    B_TICKER_USD = self.mep_dict.getUSD(B)
    B_TICKERS_INFO = TickersInfo(B, B_TICKER_USD, B_TICKER_ARS)
    
    # get MEP and assets for B
    B_MEP = self.corrected_mep(portfolio, B_TICKER_ARS, B_TICKER_USD)


    # --------------------------------- Arbitrage -------------------------------- #
    T = 1 - self.tariff
    buy_B_MEP_ratio = (A_MEP.bid / B_MEP.ask) * (math.pow(T,2))
    # buy_A_MEP_ratio = (B_MEP.bid / A_MEP.ask) * (math.pow(T,2))

    logging.info(f"Buy {B}/{A} MEP ratio: {buy_B_MEP_ratio}")
    if buy_B_MEP_ratio > 1 + self.minimum_earnings:
      if not portfolio.hasParking(A):
        return

      self.arbitrage(portfolio, A_TICKERS_INFO, B_TICKERS_INFO)

class MepListStrategy(MepStrategy):
  def __init__(self, *args, **keywargs):
    super(*args, **keywargs)
    
  def createMepList(self, portfolio: Portfolio, tickers: list[str]):
    mep_list: list[Price] = []
    for t in tickers:
      ars = self.mep_dict.getARS(t)
      usd = self.mep_dict.getUSD(t)
      mep = self.corrected_mep(portfolio, ars, usd, t)
      mep_list.append(mep)

    return mep_list
  
  def run(self, portfolio, tickers: list[str]):
    mep_list: list[Price] = self.createMepList(portfolio, tickers)
    ordered_ask = sorted(mep_list, key=lambda mep: mep.ask)
    ordered_bid = sorted(mep_list, key=lambda mep: mep.bid)

    greatest_ask = ordered_ask[-1]
    greatest_bid = ordered_bid[0]

    
