import os
import sys

# Agrega la raíz del proyecto al path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))


import numpy as np
import pytest

from src.arbitrage_bot.arbitrage.portfolio import (Portfolio,
                                                   PositionIncoherence)
from src.arbitrage_bot.arbitrage.prices import BymaPrice, MepPrice
from src.arbitrage_bot.arbitrage.strategies import (ArbitrageParams,
                                                    BuyOperation,
                                                    MepListStrategy,
                                                    MepStrategy, SellOperation,
                                                    calculateTariff,
                                                    corrected_mep, mep)
from src.arbitrage_bot.interfaces import (BrokerInterface,
                                          BymaTickerTranslator,
                                          MepKeyDictionary)


class TestBroker(BrokerInterface):
  def __init__(self):
    self.sellHistory: list[str] = []
    self.buyHistory: list[str] = []
  def buy(self, ticker: str, quantity: int, price:float):
    self.buyHistory.append(ticker)
    # return [ticker,"Buy",quantity,price,price * quantity,0]
  def sell(self, ticker: str, quantity: int, price: float):
    self.sellHistory.append(ticker)
    # return [ticker,"Sell",quantity,price,price * quantity,0]
  def reset(self):
    self.sellHistory = []
    self.buyHistory = []

# symbols_mannager = SymbolsMannager(broker="veta")
byma_translator = BymaTickerTranslator("veta")

@pytest.fixture
def setup_TestMepStrategy(): # TODO: Type this.
  broker = TestBroker()
  mep_strategy = MepStrategy(
     broker=broker, 
     tariff=0.01, 
     minimum_earnings=0.01, 
     money_volume=100,
     mep_dict=MepKeyDictionary())
  portfolio = Portfolio()
  usd_price = BymaPrice(99,100, "AL30D")
  ars_price = BymaPrice(990,1000, "AL30")
  costo = 10
  retorno = 100
  unit_volume = 1000
  mep_key = 'AL30'
  sell_op = SellOperation(usd_price, ars_price, unit_volume, mep_key, costo, retorno)
  buy_op = BuyOperation(usd_price, ars_price, unit_volume, mep_key, costo, retorno)
  portfolio.order_book.updatePrice(usd_price)
  portfolio.order_book.updatePrice(ars_price)
  return broker, mep_strategy, portfolio, usd_price, ars_price, sell_op, buy_op

# mep_dict = byma_translator.
class TestMepStrategy():
  # def __init__(self):
  def test_init(self):
    broker = TestBroker()
    mep_strategy = MepStrategy(
      broker=broker, 
      tariff=0.01, 
      minimum_earnings=0.01, 
      money_volume=100,
      mep_dict=MepKeyDictionary())
    assert mep_strategy.broker == broker # type: ignore
    assert mep_strategy.tariff == 0.01
    assert mep_strategy.minimum_earnings == 0.01
    assert mep_strategy.money_volume == 100

 # TODO: ver assert
  def test_corrected_mep(self):
    tariff = 0.01
    portfolio = Portfolio()

    USD_A = BymaPrice(99,100, "AL30D")
    ARS_A = BymaPrice(990,1000, "AL30")
    
    portfolio.order_book.updatePrice(USD_A)
    portfolio.order_book.updatePrice(ARS_A)
    
    _mep = mep(portfolio, "AL30", tariff)
    assert _mep.bid == ARS_A.bid / USD_A.ask
    assert _mep.ask == ARS_A.ask / USD_A.bid
    assert _mep.mep_key == "AL30"

    _corrected_mep = corrected_mep(portfolio, "AL30", tariff)
    assert _corrected_mep.bid == _mep.bid * (1 - 0.01) ** 2
    assert _corrected_mep.ask == _mep.ask * (1 - 0.01) ** 2
    assert _corrected_mep.mep_key == "AL30"
  

  def test_sellUSD_without_usd(self, setup_TestMepStrategy):
    broker, mep_strategy, portfolio, usd_price , ars_price, sell_op, buy_op = setup_TestMepStrategy
    # Without usd, should throw a ValueError
    with pytest.raises(ValueError):
      mep_strategy._MepStrategy__sell_usd(portfolio, sell_op)
    with pytest.raises(KeyError):
      portfolio.assets_parking["AL30"]
    
 # TODO: Assertion error.   
  def test_sellUSD_with_usd(self, setup_TestMepStrategy):
    broker, mep_strategy, portfolio, usd_price , ars_price, sell_op, buy_op = setup_TestMepStrategy
    
    buy_tarif = calculateTariff(100, usd_price.ask, mep_strategy.tariff)
    sell_tarif = calculateTariff(100, ars_price.bid, mep_strategy.tariff)

    initial_usd = usd_price.ask*100 + buy_tarif
    portfolio.depositUSD(initial_usd)

    mep_strategy._MepStrategy__sell_usd(portfolio, sell_op)
    assert broker.buyHistory == ["AL30D"]
    assert broker.sellHistory == ["AL30"]
    assert portfolio.assets_position["AL30"] == 0
    # To buy, use the ask price and apply tariffs.
    assert portfolio.usd == initial_usd - (usd_price.ask*100 + buy_tarif)
    # To sell, use the bid price and apply tariffs.
    assert portfolio.ars == ars_price.bid*100 - sell_tarif
  
# TODO: Debería levantar KeyError
  def test_buyUSD_without_parking(self,setup_TestMepStrategy):
    broker, mep_strategy, portfolio, usd_price , ars_price, sell_op, buy_op = setup_TestMepStrategy

    # Without parking, should throw error
    with pytest.raises(ValueError):
      mep_strategy._MepStrategy__buy_usd(portfolio,buy_op)
    broker.reset()
    with pytest.raises(KeyError):
      portfolio.assets_position["AL30"]
    with pytest.raises(KeyError):
      portfolio.assets_parking["AL30"]

  def test_buyUSD_without_ars(self, setup_TestMepStrategy):
    broker, mep_strategy, portfolio, usd_price , ars_price, sell_op, buy_op = setup_TestMepStrategy

    portfolio.addParking("AL30", 100)
    portfolio.addAssets("AL30", 100)

    # without ARS, shoud throw error
    with pytest.raises(ValueError):
      mep_strategy._MepStrategy__buy_usd(portfolio, sell_op ) 
    assert portfolio.assets_parking["AL30"] == 100
    broker.reset()

  # TODO: Debería lanzarse efectivimante el PositionIncoherence
  def test_buyUSD_without_position(self, setup_TestMepStrategy):
    broker, mep_strategy, portfolio, usd_price , ars_price, sell_op, buy_op = setup_TestMepStrategy
    portfolio.addParking("AL30", 100)
    # tariff should be added to the buy and sell
    buy_tarif = calculateTariff(100, ars_price.ask, mep_strategy.tariff)
    # with ars and parking should be everything ok
    initial_ars = ars_price.ask*100 + buy_tarif
    portfolio.depositARS(initial_ars)
    with pytest.raises(PositionIncoherence):
      mep_strategy._MepStrategy__buy_usd(portfolio, buy_op)

# TODO: ver assert.
  def test_buyUSD_ok(self, setup_TestMepStrategy):
    broker, mep_strategy, portfolio, usd_price , ars_price, sell_op, buy_op = setup_TestMepStrategy
    portfolio.addParking("AL30", 100)
    portfolio.addAssets("AL30", 100)
    # tariff should be added to the buy and sell
    buy_tarif = calculateTariff(100, ars_price.ask, mep_strategy.tariff)
    sell_tarif = calculateTariff(100, usd_price.bid, mep_strategy.tariff)
    # with ars and parking should be everything ok
    initial_ars = ars_price.ask*100 + buy_tarif
    portfolio.depositARS(initial_ars)
    mep_strategy._MepStrategy__buy_usd(portfolio, buy_op)
    assert broker.sellHistory == ["AL30D"]
    assert broker.buyHistory == ["AL30"]
    assert portfolio.assets_parking["AL30"] == 0
    assert portfolio.assets_position["AL30"] == 100
    # To buy, use the ask price and apply tariffs.
    assert portfolio.ars == initial_ars - (ars_price.ask*100 + buy_tarif)
    # To sell, use the bid price and apply tariffs.
    assert portfolio.usd == usd_price.bid*100 - sell_tarif

# TODO: ver Asserts 
  def test_arbitrage(self, setup_TestMepStrategy):
    broker, mep_strategy, portfolio, TOSELL_USD , TOSELL_ARS, sell_op, buy_op = setup_TestMepStrategy


    TOBUY_USD = BymaPrice(99,100, "GD30D")
    TOBUY_ARS = BymaPrice(890,900, "GD30")
    
    
    portfolio.order_book.updatePrice(TOBUY_USD)
    portfolio.order_book.updatePrice(TOBUY_ARS)

    portfolio.addAssets("GD30",100)
    portfolio.addParking("GD30",100)
    # portfolio.addAssets("AL30",100)

    # tariff should be added to the buy and sell
    buy_TOSELL_tariff = calculateTariff(100, TOSELL_USD.ask, mep_strategy.tariff)
    sell_TOSELL_tariff = calculateTariff(100, TOSELL_ARS.bid, mep_strategy.tariff)

    # add USD for buy TOSELL
    initial_usd = TOSELL_USD.ask*100 + buy_TOSELL_tariff
    portfolio.depositUSD(initial_usd)
    
    # Tariff should be added to the buy and sell
    buy_TOBUY_tariff = calculateTariff(100, TOBUY_ARS.ask, mep_strategy.tariff)
    sell_TOBUY_tariff = calculateTariff(100, TOBUY_USD.bid, mep_strategy.tariff)
    
    # add ARS for buy TOBUY
    initial_ars = TOBUY_ARS.ask*100 + buy_TOBUY_tariff
    portfolio.depositARS(initial_ars)    

    # with ars and parking should be everything ok
    mep_key_to_sell = 'AL30'
    mep_key_to_buy = 'GD30'
    arbitrage_params = ArbitrageParams(to_sell=mep_key_to_sell,
                                       portfolio=portfolio,
                                       tariff=0.1,
                                       to_buy=mep_key_to_buy ,
                                       usd=100000)
    mep_strategy.arbitrage(portfolio, arbitrage_params)

    # calculate returns of selling TOSELL
    # -> use USD to buy USD based asset (TOSELL)
    # -> sell USD based asset in ARS
    # -> use ARS to buy ARS based asset (TOBUY)
    # -> sell ARS based asset in USD
    sell_TOSELL_return = TOSELL_ARS.bid*100 - sell_TOSELL_tariff
    sell_TOBUY_return = TOBUY_USD.bid*100 - sell_TOBUY_tariff

    assert broker.sellHistory == ["AL30", "GD30D"]
    assert broker.buyHistory == ["AL30D", "GD30"]
    # We buy AL30D and sell AL30, in the same ammounts, nothing should change.
    # It's not necessary to park the bounds for this operation
    assert portfolio.assets_position["AL30"] == 0
    # The portfolio should have the same amount of GD30 at the begging and at
    # the end, but without parking
    assert portfolio.assets_parking["GD30"] == 0
    assert portfolio.assets_position["GD30"] == 100
    assert portfolio.ars == sell_TOSELL_return
    assert portfolio.usd == sell_TOBUY_return

    # TO-DO TEST THIS ERRORS, AND CREATE FIXTURES
    # Without parking, should throw error
    # Without USD, should throw error
    # without ARS, shoud throw error
    
type MepList = list[MepPrice]

def is_permutation(l1:MepList, l2:MepList):
  if (len(l1) != len(l2)):
    return False
  for e in l1:
    if not e in l2:
      return False
  return True

def mep_list_to_ask_list(l1: MepList):
  ask_list: list[float] = []
  for e in l1:
    ask_list.append(e.ask)
  return ask_list

def mep_list_to_bid_list(l1: MepList):
  bid_list: list[float] = []
  for e in l1:
    bid_list.append(e.bid)
  return bid_list

class TestMepListStrategy():
  def test_init(self):
    broker = TestBroker()
    mep_list_strategy = MepListStrategy(
      broker,
      tariff = 0.1,
      minimum_earnings = 0.1,
      money_volume = 30,
      mep_dict=MepKeyDictionary()
    )
    assert isinstance(mep_list_strategy, MepListStrategy)
    assert isinstance(mep_list_strategy.broker, TestBroker)
    assert mep_list_strategy.tariff == 0.1
    assert mep_list_strategy.minimum_earnings == 0.1
    assert mep_list_strategy.money_volume == 30
  def test_create_mep_list(self):
    broker = TestBroker()
    mep_list_strategy = MepListStrategy(
      broker,
      tariff = 0.1,
      minimum_earnings = 0.1,
      money_volume = 30,
      mep_dict=MepKeyDictionary()
    )
    portfolio = Portfolio()
    mep_keys = ["AL30","AL45","AL29"]
    
    list_ars = [
      BymaPrice(1000,1100,"AL30"),
      BymaPrice(900,1200,"AL45"),
      BymaPrice(800,1300,"AL29")
    ]
    list_usd = [
      BymaPrice(100,110,"AL30D"),
      BymaPrice(90,120,"AL45D"),
      BymaPrice(80,130,"AL29D"),
    ]
    price_list = list_ars + list_usd
    portfolio.order_book.updateManyPrices(price_list)

    expected_elements: MepList = []
    for k in mep_keys:
      expected_elements.append(corrected_mep(portfolio, k, 0.1))

    list = mep_list_strategy.create_mep_list(portfolio, mep_keys)

    assert is_permutation(list, expected_elements)
    
  def test_get_candidates(self):
    broker = TestBroker()
    mep_list_strategy = MepListStrategy(
      broker,
      tariff = 0.1,
      minimum_earnings = 0.1,
      money_volume = 30,
      mep_dict=MepKeyDictionary()
    )
    portfolio = Portfolio()
    mep_keys = ["AL30","AL45","AL29"]
    
    list_ars = [
      BymaPrice(1000,1100,"AL30"),
      BymaPrice(900,1200,"AL45"),
      BymaPrice(800,1300,"AL29")
    ]
    list_usd = [
      BymaPrice(100,110,"AL30D"),
      BymaPrice(90,120,"AL45D"),
      BymaPrice(80,130,"AL29D"),
    ]
    price_list = list_ars + list_usd
    portfolio.order_book.updateManyPrices(price_list)

    mep_list = mep_list_strategy.create_mep_list(portfolio, mep_keys)
    
    to_sell, to_buy = mep_list_strategy.get_candidates(portfolio, mep_keys)
    TO_SELL = corrected_mep(portfolio, to_sell, 0.1)
    TO_BUY = corrected_mep(portfolio, to_buy, 0.1)

    ask_list = np.array(mep_list_to_ask_list(mep_list))
    bid_list = np.array(mep_list_to_bid_list(mep_list))
    
    assert TO_SELL.bid == bid_list.max()
    assert TO_BUY.ask == ask_list.min()


