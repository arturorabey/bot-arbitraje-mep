from src.arbitrage.BrokerInterface import BrokerInterface

class TestBrokerInterface:
  def test_buy(self):
    broker = BrokerInterface()
    try:
      broker.buy("AAPL", 1, 100)
    except TypeError as e:
      assert str(e) == "This is an interface, please use an implementation"
  
  def test_sell(self):
    broker = BrokerInterface()
    try:
      broker.sell("AAPL", 1, 100)
    except TypeError as e:
      assert str(e) == "This is an interface, please use an implementation"