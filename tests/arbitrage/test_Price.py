from src.arbitrage import Price

class TestPrice():
  def test_init(self):
    p = Price(100, 101, 'ticker')
    assert p.bid == 100
    assert p.ask == 101
    assert p.ticker == 'ticker'