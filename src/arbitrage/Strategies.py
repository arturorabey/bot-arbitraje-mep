import logging
import math
from .TickersInfo import MEPDictionary, TickersInfo
from .Price import Price 
from . import Portfolio, OrderBook, BrokerInterface
from dataclasses import dataclass

def calculateTariff(volume: int, price: float, tariff: float) -> float:
  return volume * price * tariff

def mep(portfolio: Portfolio, ARS: str, USD: str, symbol: str, tariff: float):
  T = 1 - tariff
  p_ARS = portfolio.order_book.get(ARS)
  p_USD = portfolio.order_book.get(USD)
  bid = p_ARS.bid / p_USD.ask
  ask = p_ARS.ask / p_USD.bid
  _mep = Price(bid, ask)
  _mep.symbol = symbol
  return _mep 

def corrected_mep(portfolio: Portfolio, ARS:str, USD:str, symbol: str, tariff: float):
  _mep = mep(portfolio, ARS, USD, symbol, tariff)
  _mep.bid = _mep.bid * math.pow(1 - tariff, 2)
  _mep.ask = _mep.ask * math.pow(1 - tariff, 2)
  return _mep

class SellOperationParams:
  def __init__(self, portfolio: Portfolio, ticker: TickersInfo, volume: int, tariff: float):
    self.PRICE_ARS = portfolio.order_book.get(ticker.symbol_ars)
    self.PRICE_USD = portfolio.order_book.get(ticker.symbol_usd)

    self.buy_tariff = calculateTariff(volume, self.PRICE_USD.ask, tariff)
    self.buy_costs = volume * self.PRICE_USD.ask + self.buy_tariff

    self.sell_tariff = calculateTariff(volume, self.PRICE_ARS.bid, tariff)
    self.sell_returns = volume * self.PRICE_ARS.bid - self.sell_tariff
    

class BuyOperationParams:
  def __init__(self, portfolio: Portfolio, ticker: TickersInfo, volume: int, tariff: float):
    self.PRICE_ARS = portfolio.order_book.get(ticker.symbol_ars)
    self.PRICE_USD = portfolio.order_book.get(ticker.symbol_usd)

    self.buy_tariff = calculateTariff(volume, self.PRICE_ARS.ask, tariff)
    self.buy_costs = volume * self.PRICE_ARS.ask + self.buy_tariff

    self.sell_tariff = calculateTariff(volume, self.PRICE_USD.bid, tariff)
    self.sell_returns = volume * self.PRICE_USD.bid - self.sell_tariff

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

  def __validate_sell_usd_conditions(self, portfolio: Portfolio, ticker: TickersInfo, Operation: SellOperationParams):
    if portfolio.USD < Operation.buy_costs:
      raise ValueError(f"Can't sell {self.volume} {ticker.name} assets in USD, because there are not enough USD")
  
  def __sell_usd(self, portfolio: Portfolio, ticker: TickersInfo, Operation: SellOperationParams):
    # Buy A assets in USD
    logging.info(f"Buying {self.volume} {ticker.name} assets in USD")
    self.broker.buy(ticker.symbol_usd, self.volume, Operation.PRICE_USD.ask)
    portfolio.addAssets(ticker.name, self.volume)
    portfolio.removeUSD(Operation.buy_costs)

    # Sell A assets in ARS
    logging.info(f"Selling {self.volume} {ticker.name} assets in ARS")
    self.broker.sell(ticker.symbol_ars, self.volume, Operation.PRICE_ARS.bid)
    portfolio.depositARS(Operation.sell_returns)
    portfolio.removeAssets(ticker.name, self.volume)
    
  def sellUSD(self, portfolio: Portfolio, ticker: TickersInfo):
    sell_operation = SellOperationParams(portfolio, ticker, self.volume, self.tariff)

    self.__validate_sell_usd_conditions(portfolio, ticker, sell_operation)
    self.__sell_usd(portfolio, ticker, sell_operation)
  
  def __validate_buy_usd_conditions(self, portfolio: Portfolio, ticker: TickersInfo, operation: BuyOperationParams):
    if not portfolio.hasParking(ticker.name, self.volume):
      raise ValueError(f"Can't buy {self.volume} {ticker.name} assets in USD, because there are no parking assets")
    
    if portfolio.ARS < operation.buy_costs:
      raise ValueError(f"Can't buy {self.volume} {ticker.name} assets in USD, because there are not enough ARS")
  
  def __buy_usd(self, portfolio: Portfolio, ticker: TickersInfo, operation: BuyOperationParams):
    # Buy B assets in ARS
    logging.info(f"Buying {self.volume} {ticker.name} assets in ARS")
    self.broker.buy(ticker.symbol_ars, self.volume, operation.PRICE_ARS.ask)
    portfolio.addAssets(ticker.name, self.volume)
    portfolio.removeARS(operation.buy_costs)

    # Sell B assets in USD
    logging.info(f"Selling {self.volume} {ticker.name} assets in USD")
    self.broker.sell(ticker.symbol_usd, self.volume, operation.PRICE_USD.bid)
    portfolio.depositUSD(operation.sell_returns)
    
    # Remove the same quantity of B assets and parking
    logging.info(f"Removing {ticker.name} parking")
    portfolio.removeParking(ticker.name, self.volume)
    portfolio.removeAssets(ticker.name,self.volume)
    
    
  def buyUSD(self, portfolio: Portfolio, tickers: TickersInfo):
    buy_operation = BuyOperationParams(portfolio, tickers, self.volume, self.tariff)

    self.__validate_buy_usd_conditions(portfolio, tickers, buy_operation)
    self.__buy_usd(portfolio, tickers, buy_operation)
    return
    
  
  def arbitrage(self, portfolio: Portfolio, sell_tickers: TickersInfo, buy_tickers: TickersInfo):
    TOSELL_OPERATION = SellOperationParams(portfolio, sell_tickers, self.volume, self.tariff)
    TOBUY_OPERATION = BuyOperationParams(portfolio, buy_tickers, self.volume, self.tariff)

    self.__validate_sell_usd_conditions(portfolio, sell_tickers, TOSELL_OPERATION)
    self.__validate_buy_usd_conditions(portfolio, buy_tickers, TOBUY_OPERATION)
    self.__sell_usd(portfolio, sell_tickers, TOSELL_OPERATION)
    self.__buy_usd(portfolio, buy_tickers, TOBUY_OPERATION)
    return
  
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
    # buy_B_MEP_ratio = (A_MEP.bid / B_MEP.ask) * (math.pow(T,2))
    buy_B_MEP_ratio = (A_MEP.bid / B_MEP.ask)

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

    
