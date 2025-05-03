from src.arbitrage_bot.interfaces import BymaTicker, MepKey
from dataclasses import dataclass

@dataclass
class BymaPrice:
  bid: float
  ask: float
  byma_ticker: BymaTicker

  def __str__(self):
    return f"Bid: {self.bid:.2f} | Ask: {self.ask:.2f}"

@dataclass
class MepPrice:
  bid: float
  ask: float
  mep_key: MepKey

def get_price_id(price: BymaPrice | MepPrice):
  if isinstance(price, BymaPrice):
    return price.byma_ticker
  
  return price.mep_key