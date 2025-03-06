import pytest
from src.arbitrage.TickersInfo import MepInfo, MEPDictionary, TickersInfo

class TestTickersInfo:
  def test_init(self):
    ti = TickersInfo('ticker', 'USD', 'ARS')
    assert ti.name == 'ticker'
    assert ti.symbol_ars == 'ARS'
    assert ti.symbol_usd == 'USD'

class TestMepInfo:
  def test_init(self):
    mep = MepInfo('ARS', 'USD')
    assert mep.ARS == 'ARS'
    assert mep.USD == 'USD'
  
class TestMEPDictionary:
  def test_init(self):
    mepd = MEPDictionary()
    assert mepd.tickers == []
  def test_add(self):
    mepd = MEPDictionary()
    mepd.add('ticker', 'ARS', 'USD')
    assert mepd.getARS('ticker') == 'ARS'
    assert mepd.getUSD('ticker') == 'USD'
  def test_getARS(self):
    mepd = MEPDictionary()
    with pytest.raises(KeyError):
      mepd.getARS('ticker')
  def test_generateSymbolsList(self):
    mepd = MEPDictionary()
    mepd.add('ticker', 'ARS', 'USD')
    assert mepd.generateSymbolsList() == ['ARS', 'USD']
  
  def test_isInside(self):
    mepd = MEPDictionary()
    mepd.add('ticker', 'ARS', 'USD')
    assert mepd.isInside('ticker') == True