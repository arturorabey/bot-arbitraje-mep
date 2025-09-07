from abc import ABC, abstractmethod
from dataclasses import dataclass

from src.arbitrage_bot.id_types import BymaTicker, MepKey


@dataclass
class Price(ABC):
    bid: float
    ask: float

    def __str__(self):
        return f"Bid: {self.bid:.2f} | Ask: {self.ask:.2f}"

    @abstractmethod
    def get_id(self) -> (BymaTicker | MepKey):
        pass


@dataclass
class BymaPrice(Price):
    byma_ticker: BymaTicker

    def get_id(self) -> BymaTicker:
        return self.byma_ticker

@dataclass
class MepPrice(Price):
  mep_key: MepKey

  def get_id(self) -> MepKey:
     return self.mep_key
