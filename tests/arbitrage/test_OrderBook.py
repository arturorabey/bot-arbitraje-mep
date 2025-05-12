import os
import sys

# Agrega la raíz del proyecto al path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))
import pytest

from src.arbitrage_bot.arbitrage.order_book import OrderBook
from src.arbitrage_bot.arbitrage.prices import BymaPrice, MepPrice


class TestOrderBook:
  def test_init(self):
    ob = OrderBook()
    assert ob.orders == {}
  def test_updatePrice(self):
    ob = OrderBook()
    new_price = BymaPrice(100,100,"A")
    ob.updatePrice(new_price)
    assert ob.orders['A'] == new_price
  def test_updateManyPrices(self):
    ob = OrderBook()
    prices: list[BymaPrice | MepPrice] = [
      BymaPrice(100,100, "A"),
      BymaPrice(100,100, "B"),
      BymaPrice(100,100, "C"),
    ]
    ob.updateManyPrices(prices) # TODO: Check type inconsistency
    assert ob.get('A') == prices[0]
    assert ob.get('B') == prices[1]
    assert ob.get('C') == prices[2]

    new_price = BymaPrice(100,200,"B")
    ob.updatePrice(new_price)
    assert ob.get("A") == prices[0]
    assert ob.get("B") == new_price
    assert ob.get("C") == prices[2]
  def test_get(self):
    ob = OrderBook()
    with pytest.raises(KeyError):
      ob.get('A')

    new_price = BymaPrice(100,100,"A")
    ob.updatePrice(new_price)
    assert ob.get('A') == new_price
