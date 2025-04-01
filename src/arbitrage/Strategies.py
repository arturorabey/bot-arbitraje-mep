import logging
import math

from ..Interfaces.MepKeyDictionary import MepKeyDictionary
from ..Interfaces import MepKey, get_ars_ticker, get_usd_ticker
from .Price import MepPrice 
from .Portfolio import Portfolio
from .BrokerInterface import BrokerInterface

def calculateTariff(volume: int, price: float, tariff: float) -> float:
  return volume * price * tariff

def mep(portfolio: Portfolio, mep_key: MepKey, tariff: float):
  p_ARS = portfolio.order_book.get(get_ars_ticker(mep_key))
  p_USD = portfolio.order_book.get(get_usd_ticker(mep_key))
  bid = p_ARS.bid / p_USD.ask
  ask = p_ARS.ask / p_USD.bid
  _mep = MepPrice(bid, ask, mep_key)
  return _mep 

def corrected_mep(portfolio: Portfolio, mep_key: MepKey, tariff: float):
  _mep = mep(portfolio, mep_key, tariff)
  _mep.bid = _mep.bid * math.pow(1 - tariff, 2)
  _mep.ask = _mep.ask * math.pow(1 - tariff, 2)
  return _mep

class SellOperationParams:
  def __init__(self, portfolio: Portfolio, mep_key: MepKey , volume: int, tariff: float):
    self.PRICE_ARS = portfolio.order_book.get(get_ars_ticker(mep_key))
    self.PRICE_USD = portfolio.order_book.get(get_usd_ticker(mep_key))

    self.buy_tariff = calculateTariff(volume, self.PRICE_USD.ask, tariff)
    self.buy_costs = volume * self.PRICE_USD.ask + self.buy_tariff

    self.sell_tariff = calculateTariff(volume, self.PRICE_ARS.bid, tariff)
    self.sell_returns = volume * self.PRICE_ARS.bid - self.sell_tariff
    

class BuyOperationParams:
  def __init__(self, portfolio: Portfolio, mep_key: MepKey , volume: int, tariff: float):
    self.PRICE_ARS = portfolio.order_book.get(get_ars_ticker(mep_key))
    self.PRICE_USD = portfolio.order_book.get(get_usd_ticker(mep_key))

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
    mep_dict: MepKeyDictionary
    ):

    self.broker = broker
    # self.lastOrderBook: OrderBook = None
    self.tariff: float = tariff
    self.minimum_earnings: float = minimum_earnings
    self.volume = volume
    self.mep_dict = mep_dict 

  def __validate_sell_usd_conditions(self, portfolio: Portfolio, mep_key: MepKey, Operation: SellOperationParams):
    if portfolio.usd < Operation.buy_costs:
      raise ValueError(f"Can't sell {self.volume} {mep_key} assets in USD, because there are not enough USD")
  
  def __sell_usd(self, portfolio: Portfolio, mep_key: MepKey, Operation: SellOperationParams):
    # Buy A assets in USD
    logging.info(f"Buying {self.volume} {mep_key} assets in USD")
    self.broker.buy(get_usd_ticker(mep_key), self.volume, Operation.PRICE_USD.ask)
    portfolio.addAssets(mep_key, self.volume)
    portfolio.removeUSD(Operation.buy_costs)

    # Sell A assets in ARS
    logging.info(f"Selling {self.volume} {mep_key} assets in ARS")
    self.broker.sell(get_ars_ticker(mep_key), self.volume, Operation.PRICE_ARS.bid)
    portfolio.depositARS(Operation.sell_returns)
    portfolio.removeAssets(mep_key, self.volume)
    
  def sellUSD(self, portfolio: Portfolio, mep_key: MepKey):
    sell_operation = SellOperationParams(portfolio, mep_key, self.volume, self.tariff)

    self.__validate_sell_usd_conditions(portfolio, mep_key, sell_operation)
    self.__sell_usd(portfolio, mep_key, sell_operation)
  
  def __validate_buy_usd_conditions(self, portfolio: Portfolio, mep_key: MepKey, operation: BuyOperationParams):
    if not portfolio.hasParking(mep_key, self.volume):
      raise ValueError(f"Can't buy {self.volume} {mep_key} assets in USD, because there are no parking assets")
    
    if portfolio.ars < operation.buy_costs:
      raise ValueError(f"Can't buy {self.volume} {mep_key} assets in USD, because there are not enough ARS")
  
  def __buy_usd(self, portfolio: Portfolio, mep_key: MepKey, operation: BuyOperationParams):
    # Buy B assets in ARS
    logging.info(f"Buying {self.volume} {mep_key} assets in ARS")
    self.broker.buy(get_ars_ticker(mep_key), self.volume, operation.PRICE_ARS.ask)
    portfolio.addAssets(mep_key, self.volume)
    portfolio.removeARS(operation.buy_costs)

    # Sell B assets in USD
    logging.info(f"Selling {self.volume} {mep_key} assets in USD")
    self.broker.sell(get_usd_ticker(mep_key), self.volume, operation.PRICE_USD.bid)
    portfolio.depositUSD(operation.sell_returns)
    
    # Remove the same quantity of B assets and parking
    logging.info(f"Removing {mep_key} parking")
    portfolio.removeParking(mep_key, self.volume)
    portfolio.removeAssets(mep_key,self.volume)
    return
    
    
  def buyUSD(self, portfolio: Portfolio, mep_key: MepKey):
    buy_operation = BuyOperationParams(portfolio, mep_key, self.volume, self.tariff)

    self.__validate_buy_usd_conditions(portfolio, mep_key, buy_operation)
    self.__buy_usd(portfolio, mep_key, buy_operation)
    return
    
  
  def arbitrage(self, portfolio: Portfolio, sell_mep_key: MepKey, buy_mep_key: MepKey):
    TOSELL_OPERATION = SellOperationParams(portfolio, sell_mep_key, self.volume, self.tariff)
    TOBUY_OPERATION = BuyOperationParams(portfolio, buy_mep_key, self.volume, self.tariff)

    self.__validate_sell_usd_conditions(portfolio, sell_mep_key, TOSELL_OPERATION)
    self.__validate_buy_usd_conditions(portfolio, buy_mep_key, TOBUY_OPERATION)
    self.__sell_usd(portfolio, sell_mep_key, TOSELL_OPERATION)
    self.__buy_usd(portfolio, buy_mep_key, TOBUY_OPERATION)
    return
  
  def calculate_ratio(self, portfolio: Portfolio, to_sell: MepKey, to_buy: MepKey):
    SELL_MEP = corrected_mep(portfolio, to_sell, self.tariff)
    BUY_MEP = corrected_mep(portfolio, to_buy, self.tariff)

    ratio = (SELL_MEP.bid / BUY_MEP.ask)
    return ratio
    
  def validate_can_run(self, to_sell: str, to_buy: str):
    if not self.mep_dict.isInside(to_sell) or not self.mep_dict.isInside(to_buy):
      raise ValueError("One or both of the given tickers are not in the MEP dictionary.")
  
  def can_arbitrate(self, portfolio: Portfolio, to_sell: MepKey, to_buy: MepKey):
    ratio = self.calculate_ratio(portfolio, to_sell, to_buy)
    has_ratio = ratio > 1 + self.minimum_earnings
    has_parking = portfolio.hasParking(to_sell, self.volume)
    return has_parking and has_ratio
  
  def run(self, portfolio: Portfolio, to_sell: MepKey, to_buy: MepKey):
    self.validate_can_run(to_sell, to_buy)
    if self.can_arbitrate(portfolio, to_sell, to_buy):
      logging.info(f"Buy {to_buy}/{to_sell}")
      self.arbitrage(portfolio, to_sell, to_buy)

class MepListStrategy(MepStrategy):
  last_mep_list: list[MepPrice] = []
   
  def create_mep_list(self, portfolio: Portfolio, mep_keys: list[MepKey]):
    mep_list: list[MepPrice] = []
    for key in mep_keys:
      _mep = mep(portfolio, key, self.tariff)
      mep_list.append(_mep)

    self.last_mep_list = mep_list
    return mep_list
  
  def get_candidates(self, portfolio: Portfolio, mep_keys: list[MepKey]):
    mep_list: list[MepPrice] = self.create_mep_list(portfolio, mep_keys)
    ordered_ask = sorted(mep_list, key=lambda mep: mep.ask)
    ordered_bid = sorted(mep_list, key=lambda mep: mep.bid)

    # sell high
    to_sell = ordered_bid[-1].mep_key
    # buy_low
    to_buy = ordered_ask[0].mep_key
    return to_sell, to_buy
    
  def validate_can_run(self, portfolio: Portfolio, mep_keys: list[MepKey]): # type: ignore
   for t in mep_keys:
      if not self.mep_dict.isInside(t):
        message = f"{t} isn't in the MEP dictionary"
        logging.error(message)
        raise ValueError(message)
      ars_ticker = get_ars_ticker(t)
      usd_ticker = get_usd_ticker(t)
      if not portfolio.order_book.is_in(ars_ticker):
        message = f"{ars_ticker} isn't in the orders book dictionary"
        logging.error(message)
        raise ValueError(message)
      if not portfolio.order_book.is_in(usd_ticker):
        message = f"{usd_ticker} isn't in the orders book dictionary"
        logging.error(message)
        raise ValueError(message)
        
    
  def run(self, portfolio: Portfolio, tickers: list[str]): # type: ignore
    self.validate_can_run(portfolio, tickers)

    to_sell, to_buy = self.get_candidates(portfolio, tickers) 
    if self.can_arbitrate(portfolio, to_sell, to_buy):
      logging.info(f"Buy {to_buy}/{to_sell}")
      self.arbitrage(portfolio, to_sell, to_buy)
    
    return self.last_mep_list
