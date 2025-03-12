import pytest
from src.Interfaces.MepKeyDictionary import MepKeyTranslator, MepKeyInfo

class TestMepKeyTranslator:
  def test_init(self):
    mep = MepKeyInfo('ARS', 'USD')
    assert mep.ars_ticker == 'ARS'
    assert mep.usd_ticker == 'USD'
  
class TestMEPDictionary:
  def test_init(self):
    mepd = MepKeyTranslator()
    assert mepd.tickers == []
  def test_add(self):
    mepd = MepKeyTranslator()
    mepd.add('ticker', 'ARS', 'USD')
    assert mepd.getARS('ticker') == 'ARS'
    assert mepd.getUSD('ticker') == 'USD'
  def test_getARS(self):
    mepd = MepKeyTranslator()
    with pytest.raises(KeyError):
      mepd.getARS('ticker')
  def test_generateSymbolsList(self):
    mepd = MepKeyTranslator()
    mepd.add('ticker', 'ARS', 'USD')
    assert mepd.generateSymbolsList() == ['ARS', 'USD']
  
  def test_isInside(self):
    mepd = MepKeyTranslator()
    mepd.add('ticker', 'ARS', 'USD')
    assert mepd.isInside('ticker') == True