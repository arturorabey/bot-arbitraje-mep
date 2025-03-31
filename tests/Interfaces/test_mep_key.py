import sys
import os
# Agrega la raíz del proyecto al path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))
import pytest
from src.Interfaces.MepKeyDictionary import MepKeyDictionary, MepKeyInfo

class TestMepKeyTranslator:
  def test_init(self):
    mep = MepKeyInfo('ARS', 'USD')
    assert mep.ars_ticker == 'ARS'
    assert mep.usd_ticker == 'USD'
  
class TestMEPDictionary:
  def test_init(self):
    mepd = MepKeyDictionary()
    assert mepd.tickers == []
  def test_add(self):
    mepd = MepKeyDictionary()
    mepd.add('ticker', 'ARS', 'USD')
    assert mepd.getARS('ticker') == 'ARS'
    assert mepd.getUSD('ticker') == 'USD'
  def test_getARS(self):
    mepd = MepKeyDictionary()
    with pytest.raises(KeyError):
      mepd.getARS('ticker')
  def test_generateSymbolsList(self):
    mepd = MepKeyDictionary()
    mepd.add('ticker', 'ARS', 'USD')
    assert mepd.generateSymbolsList() == ['ARS', 'USD']
  
  def test_isInside(self):
    mepd = MepKeyDictionary()
    mepd.add('ticker', 'ARS', 'USD')
    assert mepd.isInside('ticker') == True