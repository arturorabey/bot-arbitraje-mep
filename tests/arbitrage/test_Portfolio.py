import os
import sys

# Agrega la raíz del proyecto al path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))


import pytest

from src.arbitrage_bot.arbitrage.order_book import OrderBook
from src.arbitrage_bot.arbitrage.portfolio import (Portfolio,
                                                   PositionIncoherence)


class TestPortfolio:
  def test_init(self):
    p = Portfolio()
    assert p.assets_position == {}
    assert p.assets_parking == {}
    assert isinstance(p.order_book, OrderBook)
    assert p.ars == 0
    assert p.usd == 0
  def test_depositARS(self):
    p = Portfolio()
    p.depositARS(100)
    assert p.ars == 100
  def test_depositUSD(self):
    p = Portfolio()
    p.depositUSD(100)
    assert p.usd == 100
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
    with pytest.raises(PositionIncoherence):
      p.hasParking('ticker', 100)
    p.addAssets('ticker',100)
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