import pytest
from src.arbitrage import BrokerInterface, Portfolio, Price
from src.arbitrage.TickersInfo import TickersInfo
from src.arbitrage.Strategies import MepStrategy, MepListStrategy
from src.arbitrage.TickersInfo import MEPDictionary
from src.primary.symbols import SymbolsMannager

class TestBroker(BrokerInterface):
  def __init__(self):
    self.lastBuy:str = None
    self.lastSell:str = None
    self.buyCounter = 0
    self.sellCounter = 0
  def buy(self, ticker: str, quantity: int, price:float):
    self.buyCounter += 1
    self.lastBuy = ticker
    return [ticker,"Buy",quantity,price,price * quantity,0]
  def sell(self, ticker: str, quantity: int, price: float):
    self.sellCounter += 1
    self.lastSell = ticker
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
    broker = TestBroker()
    mep_strategy = MepStrategy(broker=broker, tariff=0.01, minimum_earnings=0.01, volume=100)
    portfolio = Portfolio()

    A_USD_TICKER = symbols_mannager.getUSDCI("AL30")
    A_ARS_TICKER = symbols_mannager.getARSCI("AL30")

    USD_A = Price(99,100, A_USD_TICKER)
    ARS_A = Price(990,1000, A_ARS_TICKER)
    
    portfolio.order_book.updatePrice(A_USD_TICKER, USD_A)
    portfolio.order_book.updatePrice(A_ARS_TICKER, ARS_A)
    
    mep = mep_strategy.mep(portfolio=portfolio, ARS=A_ARS_TICKER, USD=A_USD_TICKER, symbol="A")
    assert mep.bid == ARS_A.bid / USD_A.ask
    assert mep.ask == ARS_A.ask / USD_A.bid
    assert mep.symbol == "A"

    corrected_mep = mep_strategy.corrected_mep(portfolio=portfolio, ARS=A_ARS_TICKER, USD=A_USD_TICKER, symbol="A")
    assert corrected_mep.bid == mep.bid * (1 - 0.01) ** 2
    assert corrected_mep.ask == mep.ask * (1 - 0.01) ** 2
    assert corrected_mep.symbol == "A"
  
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
    
    buy_tarif = mep_strategy.calculateTariff(100, USD_A.ask)
    sell_tarif = mep_strategy.calculateTariff(100, ARS_A.bid)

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

    A_USD_SYMBOL = symbols_mannager.getUSDCI("AL30")
    A_ARS_SYMBOL = symbols_mannager.getARSCI("AL30")

    USD_A = Price(99,100, A_USD_SYMBOL)
    ARS_A = Price(990,1000, A_ARS_SYMBOL)
    
    portfolio.order_book.updatePrice(A_USD_SYMBOL, USD_A)
    portfolio.order_book.updatePrice(A_ARS_SYMBOL, ARS_A)

    A_INFO = TickersInfo("AL30", A_USD_SYMBOL, A_ARS_SYMBOL)
    
    # mep = mep_strategy.mep(portfolio=portfolio, ARS=A_ARS_SYMBOL, USD=A_USD_SYMBOL, symbol="AL30")
    
    # Without parking, should throw error
    pytest.raises(ValueError, mep_strategy.buyUSD, portfolio, A_INFO)
    broker.reset()
    
    # shoyldn't modify assets parking and position an error in buyUSD
    with pytest.raises(KeyError):
      assert portfolio.assets_position["AL30"] == 0
      assert portfolio.assets_parking["AL30"] == 0
    
    # without ARS, shoud throw error
    portfolio.addParking("AL30", 100)
    pytest.raises(ValueError, mep_strategy.buyUSD, portfolio, A_INFO)
    with pytest.raises(KeyError):
      assert portfolio.assets_position["AL30"] == 0
      assert portfolio.assets_parking["AL30"] == 0
    broker.reset()

    # tariff should be added to the buy and sell
    buy_tarif = mep_strategy.calculateTariff(100, ARS_A.ask)
    sell_tarif = mep_strategy.calculateTariff(100, USD_A.bid)

    # with ars and parking should be everything ok
    initial_ars = ARS_A.ask*100 + buy_tarif
    portfolio.depositARS(initial_ars)
    mep_strategy.buyUSD(portfolio, A_INFO)
    assert broker.buyCounter == 1
    assert broker.sellCounter == 1
    assert broker.lastBuy == A_ARS_SYMBOL
    assert broker.lastSell == A_USD_SYMBOL
    assert portfolio.assets_parking["AL30"] == 0
    assert portfolio.assets_position["AL30"] == 0
    # To buy, use the ask price and apply tariffs.
    assert portfolio.ARS == initial_ars - (ARS_A.ask*100 + buy_tarif)
    # To sell, use the bid price and apply tariffs.
    assert portfolio.USD == USD_A.bid*100 - sell_tarif

  def test_arbitrage(self):
    broker = TestBroker()
    mep_strategy = MepStrategy(broker=broker, tariff=0.01, minimum_earnings=0.01, volume=100)
    portfolio = Portfolio()

    SELL_USD_SYMBOL = symbols_mannager.getUSDCI("AL30")
    SELL_ARS_SYMBOL = symbols_mannager.getARSCI("AL30")

    SELL_USD = Price(99,100, SELL_USD_SYMBOL)
    SELL_ARS = Price(990,1000, SELL_ARS_SYMBOL)

    BUY_USD_SYMBOL = symbols_mannager.getUSDCI("GD30")
    BUY_ARS_SYMBOL = symbols_mannager.getARSCI("GD30")

    BUY_USD = Price(99,100, BUY_USD_SYMBOL)
    BUY_ARS = Price(990,1000, BUY_ARS_SYMBOL)
    
    portfolio.order_book.updatePrice(SELL_USD_SYMBOL, SELL_USD)
    portfolio.order_book.updatePrice(SELL_ARS_SYMBOL, SELL_ARS)

    A_INFO = TickersInfo("AL30", SELL_USD_SYMBOL, SELL_ARS_SYMBOL)

    mep_strategy.arbitrage(portfolio, A_INFO)
    