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
  
  def calculate_ratio(self, portfolio: Portfolio, SELL_INFO: TickersInfo, BUY_INFO: TickersInfo):
    SELL_MEP = corrected_mep(portfolio, SELL_INFO.symbol_ars, SELL_INFO.symbol_usd, tariff=self.tariff)
    BUY_MEP = corrected_mep(portfolio, BUY_INFO.symbol_ars, BUY_INFO.symbol_usd, tariff=self.tariff)

    ratio = (SELL_MEP.bid / BUY_MEP.ask)
    return ratio
    
  def validate_can_run(self, to_sell: str, to_buy: str):
    if not self.mep_dict.isInside(to_sell) or not self.mep_dict.isInside(to_buy):
      raise ValueError("One or both of the given tickers are not in the MEP dictionary.")
  
  def can_arbitrate(self, portfolio: Portfolio, to_sell, to_buy):
    ratio = self.calculate_ratio(portfolio, to_sell, to_buy)
    has_ratio = ratio > 1 + self.minimum_earnings
    has_parking = portfolio.hasParking(to_sell)
    return has_parking and has_ratio
  
  def run(self, portfolio: Portfolio, to_sell: str, to_buy: str):
    self.validate_can_run(to_sell, to_buy)
    SELL_INFO = self.mep_dict.getTickersInfo(to_sell)
    BUY_INFO = self.mep_dict.getTickersInfo(to_buy)

    if self.can_arbitrate(portfolio, to_sell, to_buy):
      logging.info(f"Buy {to_buy}/{to_sell}")
      self.arbitrage(portfolio, SELL_INFO, BUY_INFO)

class MepListStrategy(MepStrategy):
  last_mep_list: list[Price] = []
   
  def createMepList(self, portfolio: Portfolio, tickers: list[str]):
    mep_list: list[Price] = []
    for t in tickers:
      ars = self.mep_dict.getARS(t)
      usd = self.mep_dict.getUSD(t)
      mep = corrected_mep(portfolio, ars, usd, t, self.tariff)
      mep_list.append(mep)

    self.last_mep_list = mep_list
    return mep_list
  
  def get_candidates(self, portfolio: Portfolio, tickers: list[str]):
    mep_list: list[Price] = self.createMepList(portfolio, tickers)
    ordered_ask = sorted(mep_list, key=lambda mep: mep.ask)
    ordered_bid = sorted(mep_list, key=lambda mep: mep.bid)

    # sell high
    to_sell = ordered_bid[-1].ticker
    # buy_low
    to_buy = ordered_ask[0].ticker
    return to_sell, to_buy
    
  def validate_can_run(self, tickers: list[str]):
    for t in tickers:
      if not self.mep_dict.isInside(t):
        message = f"{t} isn't in the MEP dictionary"
        logging.error(message)
        raise ValueError(message)
    
  def run(self, portfolio: Portfolio, tickers: list[str]):
    self.validate_can_run(tickers)

    to_sell, to_buy = self.get_candidates(portfolio, tickers) 
    SELL_INFO = self.mep_dict.getTickersInfo(to_sell)
    BUY_INFO = self.mep_dict.getTickersInfo(to_buy)
    if self.can_arbitrate(portfolio, to_sell, to_buy):
      logging.info(f"Buy {to_buy}/{to_sell}")
      self.arbitrage(portfolio, SELL_INFO, BUY_INFO)
    
    return self.last_mep_list
