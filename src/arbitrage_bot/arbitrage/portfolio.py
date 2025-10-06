from src.arbitrage_bot.broker import MoneyAvailable, Positions
from src.arbitrage_bot.arbitrage.order_book import OrderBook
from src.arbitrage_bot.translator import BymaTicker, MepKey


class PositionIncoherence(Exception):
  """Errors related to assets position"""

class Portfolio:
  def __init__(self):
    # TODO: Esto debería ser sólo BymaTicker
    self.assets_position: dict[BymaTicker | MepKey, int] = {}
    self.assets_parking: dict[BymaTicker | MepKey, int] = {}
    self.order_book = OrderBook()
    self.usd = 0
    self.ars = 0
    # self.BondArbitrage = []
  def depositARS(self, amount: float):
    self.ars += amount

  def depositUSD(self, amount: float):
    self.usd += amount

  def removeARS(self, amount: float):
    if self.ars < amount:
      raise ValueError(f"Can't remove {amount} ARS, because there are not enough ARS")
    self.ars -= amount

  def removeUSD(self, amount: float):
    if self.usd < amount:
      raise ValueError(f"Can't remove {amount} USD, because there are not enough USD")
    self.usd -= amount

  def hasParking(self, ticker: MepKey, amount: int):
    # Allways return true, there is no more parking anymore
    # if len(self.assets_parking) == 0:
    #   return False
    # if not (ticker in self.assets_parking):
    #   return False
    # if not (ticker in self.assets_position):
    #   raise PositionIncoherence("There is parking for this asset, but no position")
    # if self.assets_parking[ticker] > self.assets_position[ticker]:
    #   raise PositionIncoherence("There is more assets in parking that in position")
    # if amount > self.assets_parking[ticker]:
    #   return False
    return True
    
  # TODO: Negate the if and avoid "return None"
  def addAssets(self, ticker: BymaTicker, volume: int):
    if not (ticker in self.assets_position):
      self.assets_position[ticker] = volume
      return None
    self.assets_position[ticker] += volume  
    

  # TODO: Negate the if and avoid "return None"
  def addParking(self, ticker: BymaTicker, volume: int):
    if not (ticker in self.assets_parking):
      self.assets_parking[ticker] = volume
      return None
    self.assets_parking[ticker] += volume

  # TODO: Negate the if and avoid "return None"
  def removeParking(self, ticker: BymaTicker, volume: int):
    if not (ticker in self.assets_parking):
      raise KeyError(f"Can't remove {volume} bonds from {ticker}, because it's not in the portfolio")
    if self.assets_parking[ticker] <= volume:
      self.assets_parking[ticker] = 0
      return None
    self.assets_parking[ticker] -= volume

  # TODO: Negate the if and avoid "return None" 
  def removeAssets(self, ticker: BymaTicker, volume: int):
    if not (ticker in self.assets_position):
      raise KeyError(f"Can't remove {volume} bonds from {ticker}, because it's not in the portfolio")
    if self.assets_position[ticker] <= volume:
      self.assets_position[ticker] = 0
      return None
    self.assets_position[ticker] -= volume
  
  def update_positions(self, positions: Positions):
    self.assets_position = positions
  
  def update_portfolio(self, money_available: MoneyAvailable, positions: Positions):
    self.ars = money_available['ars']
    self.usd = money_available['usd_d']
    return