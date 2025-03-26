import pytest
from src.Interfaces.BymaTickerTranslator import BymaTickerTranslator
from src.arbitrage.Portfolio import Portfolio
from src.arbitrage.Price import BymaPrice 
from src.arbitrage.BrokerInterface import BrokerInterface
from src.arbitrage.Strategies import MepStrategy, MepListStrategy, calculateTariff, mep, corrected_mep
from src.Interfaces.MepKeyDictionary import MepKeyDictionary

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

# mep_dict = byma_translator.
class TestMepStrategy:
  # def __init__(self):
  def test_init(self):
    broker = TestBroker()
    mep_strategy = MepStrategy(
      broker=broker, 
      tariff=0.01, 
      minimum_earnings=0.01, 
      volume=100,
      mep_dict=MepKeyDictionary())
    assert mep_strategy.broker == broker # type: ignore
    assert mep_strategy.tariff == 0.01
    assert mep_strategy.minimum_earnings == 0.01
    assert mep_strategy.volume == 100
  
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
  
  def test_sellUSD_without_usd(self):
    broker = TestBroker()
    mep_strategy = MepStrategy(
      broker=broker, 
      tariff=0.01, 
      minimum_earnings=0.01, 
      volume=100,
      mep_dict=MepKeyDictionary())
    portfolio = Portfolio()

    USD_PRICE = BymaPrice(99,100, "AL30D")
    ARS_PRICE = BymaPrice(990,1000, "AL30")
    
    portfolio.order_book.updatePrice(USD_PRICE)
    portfolio.order_book.updatePrice(ARS_PRICE)

    # Without usd, should throw a ValueError
    with pytest.raises(ValueError):
      mep_strategy.sellUSD(portfolio, "AL30")
    with pytest.raises(KeyError):
      portfolio.assets_position["AL30"]
    with pytest.raises(KeyError):
      portfolio.assets_parking["AL30"]
    
  def test_sellUSD_with_usd(self):
    broker = TestBroker()
    mep_strategy = MepStrategy(
      broker=broker, 
      tariff=0.01, 
      minimum_earnings=0.01, 
      volume=100,
      mep_dict=MepKeyDictionary())
    portfolio = Portfolio()

    USD_PRICE = BymaPrice(99,100, "AL30D")
    ARS_PRICE = BymaPrice(990,1000, "AL30")

    portfolio.order_book.updatePrice(USD_PRICE)
    portfolio.order_book.updatePrice(ARS_PRICE)
    
    buy_tarif = calculateTariff(100, USD_PRICE.ask, mep_strategy.tariff)
    sell_tarif = calculateTariff(100, ARS_PRICE.bid, mep_strategy.tariff)

    initial_usd = USD_PRICE.ask*100 + buy_tarif
    portfolio.depositUSD(initial_usd)

    mep_strategy.sellUSD(portfolio, "AL30")
    assert broker.buyHistory == ["AL30D"]
    assert broker.sellHistory == ["AL30"]
    assert portfolio.assets_position["AL30"] == 0
    # To buy, use the ask price and apply tariffs.
    assert portfolio.usd == initial_usd - (USD_PRICE.ask*100 + buy_tarif)
    # To sell, use the bid price and apply tariffs.
    assert portfolio.ars == ARS_PRICE.bid*100 - sell_tarif
  
  def test_buyUSD_without_parking(self):
    broker = TestBroker()
    mep_strategy = MepStrategy(
      broker=broker, 
      tariff=0.01, 
      minimum_earnings=0.01, 
      volume=100,
      mep_dict=MepKeyDictionary())
    portfolio = Portfolio()

    USD = BymaPrice(99,100, "AL30D")
    ARS = BymaPrice(990,1000, "AL30")
    
    portfolio.order_book.updatePrice(USD)
    portfolio.order_book.updatePrice(ARS)

    # Without parking, should throw error
    with pytest.raises(ValueError):
      mep_strategy.buyUSD(portfolio,"AL30")
    broker.reset()
    with pytest.raises(KeyError):
      portfolio.assets_position["AL30"]
    with pytest.raises(KeyError):
      portfolio.assets_parking["AL30"]

  def test_buyUSD_without_ars(self):
    broker = TestBroker()
    mep_strategy = MepStrategy(
      broker=broker, 
      tariff=0.01, 
      minimum_earnings=0.01, 
      volume=100,
      mep_dict=MepKeyDictionary())
    portfolio = Portfolio()

    USD = BymaPrice(99,100, "AL30D")
    ARS = BymaPrice(990,1000, "AL30")
    
    portfolio.order_book.updatePrice(USD)
    portfolio.order_book.updatePrice(ARS)

    portfolio.addParking("AL30", 100)

    # without ARS, shoud throw error
    with pytest.raises(ValueError):
      mep_strategy.buyUSD(portfolio, "AL30") 
    with pytest.raises(KeyError):
      portfolio.assets_position["AL30"]
    assert portfolio.assets_parking["AL30"] == 100
    broker.reset()

  def test_buyUSD_without_postion(self):
    broker = TestBroker()
    mep_strategy = MepStrategy(
      broker=broker, 
      tariff=0.01, 
      minimum_earnings=0.01, 
      volume=100,
      mep_dict=MepKeyDictionary())
    portfolio = Portfolio()

    USD = BymaPrice(99,100, "AL30D")
    ARS = BymaPrice(990,1000, "AL30")
    
    portfolio.order_book.updatePrice(USD)
    portfolio.order_book.updatePrice(ARS)

    portfolio.addParking("AL30", 100)

    # tariff should be added to the buy and sell
    buy_tarif = calculateTariff(100, ARS.ask, mep_strategy.tariff)

    # with ars and parking should be everything ok
    initial_ars = ARS.ask*100 + buy_tarif
    portfolio.depositARS(initial_ars)
    with pytest.raises(ValueError):
      mep_strategy.buyUSD(portfolio, "AL30")
    with pytest.raises(KeyError):
      portfolio.assets_position["AL30"]

  def test_buyUSD_ok(self):
    broker = TestBroker()
    mep_strategy = MepStrategy(
      broker=broker, 
      tariff=0.01, 
      minimum_earnings=0.01, 
      volume=100,
      mep_dict=MepKeyDictionary())
    portfolio = Portfolio()

    USD = BymaPrice(99,100, "AL30D")
    ARS = BymaPrice(990,1000, "AL30")
    
    portfolio.order_book.updatePrice(USD)
    portfolio.order_book.updatePrice(ARS)

    portfolio.addParking("AL30", 100)
    portfolio.addAssets("AL30", 100)

    # tariff should be added to the buy and sell
    buy_tarif = calculateTariff(100, ARS.ask, mep_strategy.tariff)
    sell_tarif = calculateTariff(100, USD.bid, mep_strategy.tariff)

    # with ars and parking should be everything ok
    initial_ars = ARS.ask*100 + buy_tarif
    portfolio.depositARS(initial_ars)
    mep_strategy.buyUSD(portfolio, "AL30")
    assert broker.sellHistory == ["AL30D"]
    assert broker.buyHistory == ["AL30"]
    assert portfolio.assets_parking["AL30"] == 0
    assert portfolio.assets_position["AL30"] == 100
    # To buy, use the ask price and apply tariffs.
    assert portfolio.ars == initial_ars - (ARS.ask*100 + buy_tarif)
    # To sell, use the bid price and apply tariffs.
    assert portfolio.ars == USD.bid*100 - sell_tarif

  def test_arbitrage(self):
    broker = TestBroker()
    mep_strategy = MepStrategy(
      broker=broker, 
      tariff=0.01, 
      minimum_earnings=0.01, 
      volume=100,
      mep_dict=MepKeyDictionary())
    portfolio = Portfolio()

    TOSELL_USD = BymaPrice(99,100, "AL30D")
    TOSELL_ARS = BymaPrice(990,1000, "AL30")

    TOBUY_USD = BymaPrice(99,100, "GD30D")
    TOBUY_ARS = BymaPrice(890,900, "GD30")
    
    portfolio.order_book.updatePrice(TOSELL_USD)
    portfolio.order_book.updatePrice(TOSELL_ARS)
    portfolio.order_book.updatePrice(TOBUY_USD)
    portfolio.order_book.updatePrice(TOBUY_ARS)

    # Without parking, should throw error
    pytest.raises(ValueError, mep_strategy.arbitrage, portfolio, "AL30", "GD30")
    assert broker.sellHistory == []
    assert broker.buyHistory == []
    pytest.raises(KeyError, lambda: portfolio.assets_position["AL30"])
    pytest.raises(KeyError, lambda: portfolio.assets_position["GD30"])
    broker.reset()

    portfolio.addParking("GD30", 100)
    # Without USD, should throw error
    pytest.raises(ValueError, mep_strategy.arbitrage, portfolio, "AL30", "GD30")
    assert broker.sellHistory == []
    assert broker.buyHistory == []
    pytest.raises(KeyError, lambda: portfolio.assets_position["AL30"])
    pytest.raises(KeyError, lambda: portfolio.assets_position["GD30"])
    broker.reset()

    # tariff should be added to the buy and sell
    buy_TOSELL_tariff = calculateTariff(100, TOSELL_USD.ask, mep_strategy.tariff)
    sell_TOSELL_tariff = calculateTariff(100, TOSELL_ARS.bid, mep_strategy.tariff)

    # add USD for buy TOSELL
    initial_usd = TOSELL_USD.ask*100 + buy_TOSELL_tariff
    portfolio.depositUSD(initial_usd)

    # without ARS, shoud throw error
    pytest.raises(ValueError, mep_strategy.arbitrage, portfolio, "AL30", "GD30")
    assert broker.sellHistory == []
    assert broker.buyHistory == []
    pytest.raises(KeyError, lambda: portfolio.assets_position["AL30"])
    pytest.raises(KeyError, lambda: portfolio.assets_position["GD30"])
    broker.reset()
    
    # Tariff should be added to the buy and sell
    buy_TOBUY_tariff = calculateTariff(100, TOBUY_ARS.ask, mep_strategy.tariff)
    sell_TOBUY_tariff = calculateTariff(100, TOBUY_USD.bid, mep_strategy.tariff)
    
    # add ARS for buy TOBUY
    initial_ars = TOBUY_ARS.ask*100 + buy_TOBUY_tariff
    portfolio.depositARS(initial_ars)    

    # with ars and parking should be everything ok
    mep_strategy.arbitrage(portfolio, "AL30", "GD30")

    # calculate returns of selling TOSELL
    # -> use USD to buy USD based asset (TOSELL)
    # -> sell USD based asset in ARS
    # -> use ARS to buy ARS based asset (TOBUY)
    # -> sell ARS based asset in USD
    sell_TOSELL_return = TOSELL_ARS.bid*100 - sell_TOSELL_tariff
    sell_TOBUY_return = TOBUY_USD.bid*100 - sell_TOBUY_tariff

    assert broker.sellHistory == ["AL30", "GD30D"]
    assert broker.buyHistory == ["AL30D", "GD30"]
    assert portfolio.assets_position["AL30"] == 0
    assert portfolio.assets_parking["GD30"] == 0
    assert portfolio.assets_position["GD30"] == 0
    assert portfolio.ars == sell_TOSELL_return
    assert portfolio.ars == sell_TOBUY_return
    
class TestMepListStrategy():
  def test_init(self):
    broker = TestBroker()
    mep_list_strategy = MepListStrategy(
      broker,
      tariff = 0.1,
      minimum_earnings = 0.1,
      volume = 30,
      mep_dict=MepKeyDictionary()
    )
    assert isinstance(mep_list_strategy, MepListStrategy)
    assert isinstance(mep_list_strategy.broker, TestBroker)
    assert mep_list_strategy.tariff == 0.1
    assert mep_list_strategy.minimum_earnings == 0.1
    assert mep_list_strategy.volume == 30