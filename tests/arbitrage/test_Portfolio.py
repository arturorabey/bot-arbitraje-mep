import pytest
from src.arbitrage import OrderBook
from src.arbitrage.Portfolio import Portfolio

class TestPortfolio:
  def test_init(self):
    p = Portfolio()
    assert p.assets_position == {}
    assert p.assets_parking == {}
    assert type(p.order_book ) == type(OrderBook())
    assert p.ARS == 0
    assert p.USD == 0
  def test_depositARS(self):
    p = Portfolio()
    p.depositARS(100)
    assert p.ARS == 100
  def test_depositUSD(self):
    p = Portfolio()
    p.depositUSD(100)
    assert p.USD == 100
  def test_addAssets(self):
    p = Portfolio()
    p.addAssets('ticker', 100)
    assert p.assets_position['ticker'] == 100
    p.addAssets('ticker', 100)
    assert p.assets_position['ticker'] == 200
    assert (p.assets_position['ticker'] == 201) == False
  def test_hasParking(self):
    p = Portfolio()
    assert p.hasParking('ticker', 100) == False
    p.addParking('ticker', 100)
    assert p.hasParking('ticker', 100) == True
    assert p.hasParking('ticker', 101) == False
  def test_removeAssets(self):
    p = Portfolio()
    p.addAssets('ticker', 100)
    p.removeAssets('ticker', 100)
    assert p.assets_position['ticker'] == 0
    p.removeAssets('ticker', 1000)
    assert p.assets_position['ticker'] == 0

    pytest.raises(KeyError, p.removeAssets, 'ticker1', 100)
  
  def test_removeParking(self):
    p = Portfolio()
    p.addParking('ticker', 100)
    p.removeParking('ticker', 100)
    assert p.assets_parking['ticker'] == 0
    p.removeParking('ticker', 1000)
    assert p.assets_parking['ticker'] == 0

    pytest.raises(KeyError, p.removeParking, 'ticker1', 100)