from src.arbitrage import BrokerInterface, Portfolio, Price
from src.arbitrage.Strategies import MepStrategy, MepListStrategy
from src.arbitrage.TickersInfo import MEPDictionary
from src.primary.symbols import SymbolsMannager

class TestBroker(BrokerInterface):
  def buy(self, ticker: str, quantity: int, price:float):
    return [ticker,"Buy",quantity,price,price * quantity,0]
  def sell(self, ticker: str, quantity: int, price: float):
    return [ticker,"Sell",quantity,price,price * quantity,0]

class TestMepStrategy:
  def __init__(self):
    symbols_mannager = SymbolsMannager(broker="veta")
    self.symbols_mannager = symbols_mannager
    self.mep_dict = symbols_mannager.createCIMepDict(["A", "B", "C"])
  def test_init(self):
    broker = TestBroker()
    mep_strategy = MepStrategy(broker=broker, tariff=0.01, minimum_earnings=0.01, volume=100)
    assert mep_strategy.broker == broker
    assert mep_strategy.tariff == 0.01
    assert mep_strategy.minimum_earnings == 0.01
    assert mep_strategy.volume == 100
    assert type(mep_strategy.mep_dict) == MEPDictionary()
  
  def test_corrected_mep(self):
    broker = TestBroker()
    mep_strategy = MepStrategy(broker=broker, tariff=0.01, minimum_earnings=0.01, volume=100)
    portfolio = Portfolio()

    A_USD_TICKER = self.symbols_mannager.getUSDCI("A")
    A_ARS_TICKER = self.symbols_mannager.getARSCI("A")

    USD_A = Price(99,100, A_USD_TICKER)
    ARS_A = Price(990,1000, A_ARS_TICKER)
    
    portfolio.order_book.updatePrice(A_USD_TICKER, USD_A)
    portfolio.order_book.updatePrice(A_ARS_TICKER, ARS_A)
    
    mep = mep_strategy.corrected_mep(portfolio=portfolio, ARS=A_ARS_TICKER, USD=A_USD_TICKER, symbol="A")
    assert mep.bid == 1000
    assert mep.ask == 1010
    assert mep.symbol == "A"