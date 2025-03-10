import pytest
from src.arbitrage import BrokerInterface, Portfolio, Price
from src.arbitrage.TickersInfo import TickersInfo
from src.arbitrage.Strategies import MepStrategy, MepListStrategy, calculateTariff, mep, corrected_mep
from src.arbitrage.TickersInfo import MEPDictionary
from src.primary.symbols import SymbolsMannager

class TestBroker(BrokerInterface):
  def __init__(self):
    self.lastBuy:str = None
    self.lastSell:str = None
    self.sellHistory: list[str] = []
    self.buyHistory: list[str] = []
    self.buyCounter = 0
    self.sellCounter = 0
  def buy(self, ticker: str, quantity: int, price:float):
    self.buyCounter += 1
    self.lastBuy = ticker
    self.buyHistory.append(ticker)
    return [ticker,"Buy",quantity,price,price * quantity,0]
  def sell(self, ticker: str, quantity: int, price: float):
    self.sellCounter += 1
    self.lastSell = ticker
    self.sellHistory.append(ticker)
    return [ticker,"Sell",quantity,price,price * quantity,0]
  def reset(self):
    self.lastBuy = None
    self.lastSell = None
    self.buyCounter = 0
    self.sellCounter = 0

symbols_mannager = SymbolsMannager(broker="veta")
mep_dict = symbols_mannager.createCIMepDict(["AL30", "GD30", "KO"])
class TestMepStrategy:
  # def __init__(self):
  def test_init(self):
    broker = TestBroker()
    mep_strategy = MepStrategy(broker=broker, tariff=0.01, minimum_earnings=0.01, volume=100)
    assert mep_strategy.broker == broker
    assert mep_strategy.tariff == 0.01
    assert mep_strategy.minimum_earnings == 0.01
    assert mep_strategy.volume == 100
    assert type(mep_strategy.mep_dict) == type(MEPDictionary())
  
  def test_corrected_mep(self):
    tariff = 0.01
    portfolio = Portfolio()

    A_USD_TICKER = symbols_mannager.getUSDCI("AL30")
    A_ARS_TICKER = symbols_mannager.getARSCI("AL30")

    USD_A = Price(99,100, A_USD_TICKER)
    ARS_A = Price(990,1000, A_ARS_TICKER)
    
    portfolio.order_book.updatePrice(A_USD_TICKER, USD_A)
    portfolio.order_book.updatePrice(A_ARS_TICKER, ARS_A)
    
    _mep = mep(portfolio=portfolio, ARS=A_ARS_TICKER, USD=A_USD_TICKER, symbol="A", tariff=tariff)
    assert _mep.bid == ARS_A.bid / USD_A.ask
    assert _mep.ask == ARS_A.ask / USD_A.bid
    assert _mep.symbol == "A"

    _corrected_mep = corrected_mep(portfolio=portfolio, ARS=A_ARS_TICKER, USD=A_USD_TICKER, symbol="A", tariff=tariff)
    assert _corrected_mep.bid == _mep.bid * (1 - 0.01) ** 2
    assert _corrected_mep.ask == _mep.ask * (1 - 0.01) ** 2
    assert _corrected_mep.symbol == "A"
  
  def test_sellUSD(self):
    broker = TestBroker()
    mep_strategy = MepStrategy(broker=broker, tariff=0.01, minimum_earnings=0.01, volume=100)
    portfolio = Portfolio()

    A_USD_SYMBOL = symbols_mannager.getUSDCI("AL30")
    A_ARS_SYMBOL = symbols_mannager.getARSCI("AL30")

    USD_A = Price(99,100, A_USD_SYMBOL)
    ARS_A = Price(990,1000, A_ARS_SYMBOL)
    
    portfolio.order_book.updatePrice(A_USD_SYMBOL, USD_A)
    portfolio.order_book.updatePrice(A_ARS_SYMBOL, ARS_A)

    A_INFO = TickersInfo("AL30", A_USD_SYMBOL, A_ARS_SYMBOL)

    # Without usd, should throw a ValueError
    pytest.raises(ValueError, mep_strategy.sellUSD, portfolio, A_INFO)
    with pytest.raises(KeyError):
      assert portfolio.assets_position["AL30"] == 0
      assert portfolio.assets_parking["AL30"] == 0
    
    buy_tarif = calculateTariff(100, USD_A.ask, mep_strategy.tariff)
    sell_tarif = calculateTariff(100, ARS_A.bid, mep_strategy.tariff)

    initial_usd = USD_A.ask*100 + buy_tarif
    portfolio.depositUSD(initial_usd)
    mep_strategy.sellUSD(portfolio, A_INFO)
    assert broker.buyCounter == 1
    assert broker.sellCounter == 1
    assert broker.lastBuy == A_USD_SYMBOL
    assert broker.lastSell == A_ARS_SYMBOL
    assert portfolio.assets_position["AL30"] == 0
    # To buy, use the ask price and apply tariffs.
    assert portfolio.USD == initial_usd - (USD_A.ask*100 + buy_tarif)
    # To sell, use the bid price and apply tariffs.
    assert portfolio.ARS == ARS_A.bid*100 - sell_tarif
  
  def test_buyUSD(self):
    broker = TestBroker()
    mep_strategy = MepStrategy(broker=broker, tariff=0.01, minimum_earnings=0.01, volume=100)
    portfolio = Portfolio()

    USD_SYMBOL = symbols_mannager.getUSDCI("AL30")
    ARS_SYMBOL = symbols_mannager.getARSCI("AL30")

    USD = Price(99,100, USD_SYMBOL)
    ARS = Price(990,1000, ARS_SYMBOL)
    
    portfolio.order_book.updatePrice(USD_SYMBOL, USD)
    portfolio.order_book.updatePrice(ARS_SYMBOL, ARS)

    INFO = TickersInfo("AL30", USD_SYMBOL, ARS_SYMBOL)
    
    # mep = mep_strategy.mep(portfolio=portfolio, ARS=A_ARS_SYMBOL, USD=A_USD_SYMBOL, symbol="AL30")
    
    # Without parking, should throw error
    pytest.raises(ValueError, mep_strategy.buyUSD, portfolio, INFO)
    broker.reset()
    
    # shoyldn't modify assets parking and position an error in buyUSD
    with pytest.raises(KeyError):
      assert portfolio.assets_position["AL30"] == 0
      assert portfolio.assets_parking["AL30"] == 0
    
    # without ARS, shoud throw error
    portfolio.addParking("AL30", 100)
    pytest.raises(ValueError, mep_strategy.buyUSD, portfolio, INFO)
    with pytest.raises(KeyError):
      assert portfolio.assets_position["AL30"] == 0
      assert portfolio.assets_parking["AL30"] == 0
    broker.reset()

    # tariff should be added to the buy and sell
    buy_tarif = calculateTariff(100, ARS.ask, mep_strategy.tariff)
    sell_tarif = calculateTariff(100, USD.bid, mep_strategy.tariff)

    # with ars and parking should be everything ok
    initial_ars = ARS.ask*100 + buy_tarif
    portfolio.depositARS(initial_ars)
    mep_strategy.buyUSD(portfolio, INFO)
    assert broker.buyCounter == 1
    assert broker.sellCounter == 1
    assert broker.lastBuy == ARS_SYMBOL
    assert broker.lastSell == USD_SYMBOL
    assert portfolio.assets_parking["AL30"] == 0
    assert portfolio.assets_position["AL30"] == 0
    # To buy, use the ask price and apply tariffs.
    assert portfolio.ARS == initial_ars - (ARS.ask*100 + buy_tarif)
    # To sell, use the bid price and apply tariffs.
    assert portfolio.USD == USD.bid*100 - sell_tarif

  def test_arbitrage(self):
    broker = TestBroker()
    mep_strategy = MepStrategy(broker=broker, tariff=0.01, minimum_earnings=0.01, volume=100)
    portfolio = Portfolio()

    TOSELL_USD_SYMBOL = symbols_mannager.getUSDCI("AL30")
    TOSELL_ARS_SYMBOL = symbols_mannager.getARSCI("AL30")

    TOSELL_USD = Price(99,100, TOSELL_USD_SYMBOL)
    TOSELL_ARS = Price(990,1000, TOSELL_ARS_SYMBOL)

    TOBUY_USD_SYMBOL = symbols_mannager.getUSDCI("GD30")
    TOBUY_ARS_SYMBOL = symbols_mannager.getARSCI("GD30")

    TOBUY_USD = Price(99,100, TOBUY_USD_SYMBOL)
    TOBUY_ARS = Price(890,900, TOBUY_ARS_SYMBOL)
    
    portfolio.order_book.updatePrice(TOSELL_USD_SYMBOL, TOSELL_USD)
    portfolio.order_book.updatePrice(TOSELL_ARS_SYMBOL, TOSELL_ARS)
    portfolio.order_book.updatePrice(TOBUY_USD_SYMBOL, TOBUY_USD)
    portfolio.order_book.updatePrice(TOBUY_ARS_SYMBOL, TOBUY_ARS)

    TOSELL_INFO = TickersInfo("AL30", TOSELL_USD_SYMBOL, TOSELL_ARS_SYMBOL)
    TOBUY_INFO = TickersInfo("GD30", TOBUY_USD_SYMBOL, TOBUY_ARS_SYMBOL)

    # Without parking, should throw error
    pytest.raises(ValueError, mep_strategy.arbitrage, portfolio, TOSELL_INFO, TOBUY_INFO)
    assert broker.buyCounter == 0
    assert broker.sellCounter == 0
    pytest.raises(KeyError, lambda: portfolio.assets_position["AL30"])
    pytest.raises(KeyError, lambda: portfolio.assets_position["GD30"])
    broker.reset()

    portfolio.addParking("GD30", 100)
    # Without USD, should throw error
    pytest.raises(ValueError, mep_strategy.arbitrage, portfolio, TOSELL_INFO, TOBUY_INFO)
    assert broker.buyCounter == 0
    assert broker.sellCounter == 0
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
    pytest.raises(ValueError, mep_strategy.arbitrage, portfolio, TOSELL_INFO, TOBUY_INFO)
    assert broker.buyCounter == 0
    assert broker.sellCounter == 0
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
    mep_strategy.arbitrage(portfolio, TOSELL_INFO, TOBUY_INFO)

    # calculate returns of selling TOSELL
    # -> use USD to buy USD based asset (TOSELL)
    # -> sell USD based asset in ARS
    # -> use ARS to buy ARS based asset (TOBUY)
    # -> sell ARS based asset in USD
    sell_TOSELL_return = TOSELL_ARS.bid*100 - sell_TOSELL_tariff
    sell_TOBUY_return = TOBUY_USD.bid*100 - sell_TOBUY_tariff

    assert broker.sellHistory == [TOSELL_ARS_SYMBOL, TOBUY_USD_SYMBOL]
    assert broker.buyHistory == [TOSELL_USD_SYMBOL, TOBUY_ARS_SYMBOL]
    assert portfolio.assets_position["AL30"] == 0
    assert portfolio.assets_parking["GD30"] == 0
    assert portfolio.assets_position["GD30"] == 0
    assert portfolio.ARS == sell_TOSELL_return
    assert portfolio.USD == sell_TOBUY_return
    
class TestMepListStrategy():
  def test_init(self):
    broker = TestBroker()
    mep_list_strategy = MepListStrategy(
      broker,
      tariff = 0.1,
      minimum_earnings = 0.1,
      volume = 30
    )
    assert isinstance(mep_list_strategy, MepListStrategy)
    assert isinstance(mep_list_strategy.broker, TestBroker)
    assert mep_list_strategy.tariff == 0.1
    assert mep_list_strategy.minimum_earnings == 0.1
    assert mep_list_strategy.volume == 30