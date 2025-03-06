import pytest
from src.arbitrage.OrderBook import OrderBook

class TestOrderBook:
  def test_init(self):
    ob = OrderBook()
    assert ob.orders == {}
  def test_updatePrice(self):
    ob = OrderBook()
    ob.updatePrice('ticker', 1)
    assert ob.orders['ticker'] == 1
  def test_updateManyPrices(self):
    ob = OrderBook()

    ob.updateManyPrices(['ticker1', 'ticker2'], [1,2])
    assert ob.get('ticker1') == 1
    assert ob.get('ticker2') == 2

    ob.updatePrice('ticker1', 3)
    assert ob.get('ticker1') == 3
    assert ob.get('ticker2') == 2
  def test_get(self):
    ob = OrderBook()
    with pytest.raises(KeyError):
      assert ob.get('ticker') == 1

    ob.updatePrice('ticker', 1)
    assert ob.get('ticker') == 1     
