from datetime import date, datetime
import logging
import math
from dataclasses import dataclass

from src.arbitrage_bot.primary.order_mannager import StrategyExecution
from src.arbitrage_bot.id_types import MepKey, get_ars_ticker, get_usd_ticker
from src.arbitrage_bot.broker import Broker, Optional
from src.arbitrage_bot.arbitrage.portfolio import OrderBook, Portfolio
from src.arbitrage_bot.arbitrage.prices import *
from src.arbitrage_bot.translator import MepKeyDictionary
from src.arbitrage_bot.orders_manager import Execution, Order, OrderParameters,Operation


# TODO: This file is 300 lines long. might be a good idea to split it.
# TODO: The portfolio logic was completely updated, there is a looot of code deprecated. But this is for other moment.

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
  tariff_bid = (1-tariff)/(1+tariff)
  tariff_ask = (1+tariff)/(1-tariff)
  _mep.bid = _mep.bid * tariff_bid
  _mep.ask = _mep.ask * tariff_ask
  return _mep

def calculate_ratio(portfolio: Portfolio, to_sell: MepKey, to_buy: MepKey, tariff: float):
  SELL_MEP = corrected_mep(portfolio, to_sell, tariff)
  BUY_MEP = corrected_mep(portfolio, to_buy, tariff)

  ratio = (SELL_MEP.bid / BUY_MEP.ask)
  return ratio

type usd = float
type ars = float

@dataclass
class OperationParams:
  PRICE_USD: BymaPrice
  PRICE_ARS: BymaPrice
  unit_volume: int
  mep_key: MepKey

@dataclass
class SellOperation(OperationParams):
  cost: usd
  returns: ars

@dataclass
class BuyOperation(OperationParams):
  cost: ars
  returns: usd
  pass

class ArbitrageParams:
  def __init__(
    self,
    to_sell: MepKey,
    to_buy: MepKey,
    order_book: OrderBook,
    usd: float, 
    tariff: float, 
    ):

    TOSELL_USD = order_book.get(get_usd_ticker(to_sell))
    TOSELL_ARS = order_book.get(get_ars_ticker(to_sell))
    
    TOBUY_USD = order_book.get(get_usd_ticker(to_buy))
    TOBUY_ARS = order_book.get(get_ars_ticker(to_buy))

    # sell usd action
    volume_to_sell = math.floor(usd/TOSELL_USD.ask)
    sell_costs = volume_to_sell * TOSELL_USD.ask * (1+tariff)
    usd_after_sell = usd - sell_costs
    sell_returns = volume_to_sell * TOSELL_ARS.bid * (1-tariff) 
    ars_after_sell = sell_returns
    
    # buy usd action
    volume_to_buy = math.floor(ars_after_sell/TOBUY_ARS.ask)
    buy_costs = volume_to_buy * TOBUY_ARS.ask * (1+tariff)
    ars_after_buy = ars_after_sell - buy_costs
    buy_returns = volume_to_buy * TOBUY_USD.bid * (1 - tariff) 
    usd_after_buy = usd_after_sell + buy_returns

    self.initial_usd = usd
    self.final_usd = usd_after_buy
    self.final_ars = ars_after_buy
    self.sell_operation = SellOperation(
      TOSELL_USD, # type: ignore
      TOSELL_ARS, # type: ignore
      volume_to_sell,
      to_sell,
      cost = sell_costs,
      returns = sell_returns
      )
    self.buy_operation = BuyOperation(
      TOBUY_USD, # type: ignore
      TOBUY_ARS, # type: ignore
      volume_to_sell,
      to_buy,
      cost = buy_costs,
      returns = buy_returns
      )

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
    broker: Broker,
    tariff: float, 
    minimum_earnings: float, 
    money_volume: float,
    mep_dict: MepKeyDictionary
    ):

    self.broker = broker
    # self.lastOrderBook: OrderBook = None
    self.tariff: float = tariff
    self.minimum_earnings: float = minimum_earnings
    self.money_volume = money_volume
    self.mep_dict = mep_dict 
  
  @staticmethod
  def copy(strategy: 'MepStrategy'):
    copy = MepStrategy(
      broker=strategy.broker,
      tariff=strategy.tariff,
      minimum_earnings=strategy.minimum_earnings,
      money_volume=strategy.money_volume,
      mep_dict=strategy.mep_dict
    )
    return copy
    
  def __sell_usd(self, portfolio: Portfolio, operation: SellOperation, execution_id):
    # TODO: Lo que hay que chequear es el orden de ejecución.
    op = operation  

    # ---------------------------- Buy A assets in USD --------------------------- #
    buy_parameters = OrderParameters(
      kind=Operation.BUY, 
      ticker=op.mep_key, 
      price=op.PRICE_USD.ask,
      quantity=op.unit_volume
    )

    def buy_security_in_usd_validation():
      money = self.broker.get_money_available()
      if money == None:
        raise ValueError("broker.get_money_available() returned None, therefore there was an ereror returned from Primary API")
      else:
        return money["usd_d"] >= op.cost

    def buy_security_in_usd_execution():
      logging.info(f"Buying {op.unit_volume} {op.mep_key} assets in USD")
      self.broker.buy(get_usd_ticker(op.mep_key), op.unit_volume, op.PRICE_USD.ask, execution_id)
      return True
    
    buy_order = Order(
      buy_parameters, buy_security_in_usd_validation, buy_security_in_usd_execution
    )

    # --------------------------- Sell A assets in ARS --------------------------- #
    buy_parameters = OrderParameters(
      kind=Operation.SELL,
      ticker=op.mep_key,
      price=op.PRICE_USD.bid,
      quantity=op.unit_volume
    )

    def sell_security_in_ars_validation():
      positions = self.broker.get_position()
      # La posición del activo que queremos vender, debe ser mayor a la cantidad
      # (volumen) que queremos vender.
      return positions[op.mep_key] >= op.unit_volume

    def sell_security_in_ars():
      logging.info(f"Selling {op.unit_volume} {op.mep_key} assets in ARS")
      self.broker.sell(get_ars_ticker(op.mep_key), op.unit_volume, op.PRICE_ARS.bid, execution_id)
      return True
    
    sell_order = Order(buy_parameters, sell_security_in_ars_validation, sell_security_in_ars)

    return [buy_order,sell_order]

  # TODO: NO lanza el PositionIncoherence
  def __buy_usd(self, portfolio: Portfolio, operation: BuyOperation, execution_id):
    # ---------------------------- Buy B assets in ARS --------------------------- #
    buy_params = OrderParameters(
      kind=Operation.BUY,
      ticker=operation.mep_key,
      price=operation.PRICE_ARS.ask,
      quantity=operation.unit_volume 
    )

    def buy_validation():
      money = self.broker.get_money_available()
      if money == None:
        raise ValueError("broker.get_money_available() returned None, therefore there was an ereror returned from Primary API")
      else:
        return money["ars"] >= operation.cost

    def buy_execution():
      logging.info(f"Buying {operation.unit_volume} {operation.mep_key} assets in ARS")
      self.broker.buy(get_ars_ticker(operation.mep_key), operation.unit_volume, operation.PRICE_ARS.ask, execution_id)
      return True

    buy_order = Order(
      buy_params, buy_validation, buy_execution
    )

    # --------------------------- Sell B assets in USD --------------------------- #
    sell_params = OrderParameters(
      kind = Operation.SELL,
      ticker = operation.mep_key,
      price=operation.PRICE_USD.bid,
      quantity=operation.unit_volume
    )
    def sell_validation():
      positions = self.broker.get_position()
      return positions[operation.mep_key] >= operation.unit_volume

    def sell_execution():
      logging.info(f"Selling {operation.unit_volume} {operation.mep_key} assets in USD")
      self.broker.sell(get_usd_ticker(operation.mep_key), operation.unit_volume, operation.PRICE_USD.bid, execution_id)
      return True
    
    sell_order = Order(buy_params, buy_validation, buy_execution)

    return [buy_order, sell_order]
  
  def can_arbitrate(self, portfolio: Portfolio, arbitrage_params: ArbitrageParams):
    sell = arbitrage_params.sell_operation
    buy = arbitrage_params.buy_operation
    logging.info(f"sell {sell.mep_key} and buy {buy.mep_key}")

    if not (sell.unit_volume > 0 and buy.unit_volume > 0):
      logging.info("no hay suficientes unidades de compra y venta para ejecuta la operación")
      return False
    
    if not (arbitrage_params.final_usd > arbitrage_params.initial_usd * (1 + self.minimum_earnings)):
      logging.info(f"no hay suficientes ganancias esperadas\n{arbitrage_params.final_usd} <= {arbitrage_params.initial_usd * (1 + self.minimum_earnings)}")
      return False

    ratio = arbitrage_params.final_usd /arbitrage_params.initial_usd
    logging.info(f"candidato {sell.mep_key}/{buy.mep_key} = {ratio}, ganancias esperadas = {self.minimum_earnings}")
    
    # if not portfolio.hasParking(buy.mep_key, buy.unit_volume):
    #   return False 

    return True

  def arbitrage(self, portfolio: Portfolio, arbitrage_params: ArbitrageParams, execution_id):

    sell_usd_orders = self.__sell_usd(portfolio, arbitrage_params.sell_operation, execution_id)
    buy_usd_orders = self.__buy_usd(portfolio, arbitrage_params.buy_operation, execution_id)

    return sell_usd_orders + buy_usd_orders
  
  def __validate_can_run(self, to_sell: str, to_buy: str):
    if not self.mep_dict.isInside(to_sell) or not self.mep_dict.isInside(to_buy):
      raise ValueError("One or both of the given tickers are not in the MEP dictionary.")

  def run(self, portfolio: Portfolio, to_sell: MepKey, to_buy: MepKey) -> Optional[Execution]:
    self.__validate_can_run(to_sell, to_buy)

    execution_id = str(datetime.now())

    arbitrage_params = ArbitrageParams(to_sell, to_buy, portfolio.order_book, self.money_volume, self.tariff)

    if not self.can_arbitrate(portfolio, arbitrage_params):
      return

    def validate():
      self.__validate_can_run(to_sell, to_buy)
      return self.can_arbitrate(portfolio, arbitrage_params)

    def generate_orders():
      logging.info(f"Arbitrage {to_buy}/{to_sell}")
      orders = self.arbitrage(portfolio, arbitrage_params, execution_id)
      return orders

    execution = Execution(
      id=execution_id,
      validation=validate,
      orders_generation=generate_orders,
    ) 

    return execution
    


class MepListStrategy(MepStrategy):
  last_mep_list: list[MepPrice] = []
  last_ordered_bid: list[MepPrice] = []
  last_ordered_ask: list[MepPrice] = []
   
  #TODO: create corrected mep list to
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

    self.last_ordered_bid = ordered_bid
    self.last_ordered_ask = ordered_ask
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
    
  def run(self, portfolio: Portfolio, tickers: list[str]) -> Optional[Execution]:  # type: ignore
    self.validate_can_run(portfolio, tickers)

    to_sell, to_buy = self.get_candidates(portfolio, tickers) 
    
    execution_id = str(datetime.now())

    arbitrage_params = ArbitrageParams(to_sell, to_buy, portfolio.order_book, self.money_volume, self.tariff)

    if not self.can_arbitrate(portfolio, arbitrage_params):
      return

    def validate():
      self.__validate_can_run(to_sell, to_buy)
      return self.can_arbitrate(portfolio, arbitrage_params)

    def generate_orders():
      logging.info(f"Arbitrage {to_buy}/{to_sell}")
      orders = self.arbitrage(portfolio, arbitrage_params, execution_id)
      return orders

    execution = Execution(
      id=execution_id,
      validation=validate,
      orders_generation=generate_orders,
    ) 

    return execution