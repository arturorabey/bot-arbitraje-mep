import sys
import os
# Agrega la raíz del proyecto al path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))
from src.Interfaces.BymaTickerTranslator import BymaTickerTranslator
import pandas as pd

class TestBymaTickerTranslator():
  def test_init(self):
    translator = BymaTickerTranslator("veta")
    assert isinstance(translator.symbols, pd.DataFrame)
    assert len(translator.symbols)>0
  
  def test_get_CI_symbol(self):
    t = BymaTickerTranslator("veta")
    assert t.get_CI_symbol("GD30") == "MERV - XMEV - GD30 - CI"
  
  def test_get_ARS_ci(self):
    t = BymaTickerTranslator("veta")
    assert t.getARSCI("AL30") == "MERV - XMEV - AL30 - CI"

  def test_get_USD_ci(self):
    t = BymaTickerTranslator("veta")
    assert t.getUSDCI("AL30") == "MERV - XMEV - AL30D - CI"
    
