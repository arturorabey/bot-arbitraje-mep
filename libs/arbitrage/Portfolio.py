from .OrderBook import OrderBook

class Portfolio:
  def __init__(self):
    self.assets_position = {}
    self.assets_parking = {}
    self.order_book = OrderBook()
    self.USD = 0
    self.ARS = 0
    # self.BondArbitrage = []
  def depositARS(self, amount: int):
    self.ARS += amount
  def depositUSD(self, amount: int):
    self.USD += amount
  def hasParking(self, bondName: str, amount: int):
    if len(self.assets_parking) == 0:
      return False
    if self.assets_parking[bondName] < amount:
      return False
    return True
  def addAssets(self, ticker:str, volume: int):
    if not (ticker in self.assets_position):
      self.assets_position[ticker] = volume

    self.assets_position[ticker] += volume
  def addParking(self, ticker:str, volume: int):
    if not (ticker in self.assets_parking):
      self.assets_parking[ticker] = volume

    self.assets_parking[ticker] += volume
  def removeParking(self, ticker:str, volume: int):
    if not (ticker in self.assets_parking):
      raise ValueError(f"Can't remove {volume} bonds from {ticker}, because it's not in the portfolio")
    self.assets_parking[ticker] -= volume
  def removeAssets(self, ticker:str, volume: int):
    if not (ticker in self.assets_position):
      raise ValueError(f"Can't remove {volume} bonds from {ticker}, because it's not in the portfolio")
    self.assets_position[ticker] -= volume