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
  def removeARS(self, amount: int):
    if self.ARS < amount:
      raise ValueError(f"Can't remove {amount} ARS, because there are not enough ARS")
    self.ARS -= amount
  def removeUSD(self, amount: int):
    if self.USD < amount:
      raise ValueError(f"Can't remove {amount} USD, because there are not enough USD")
    self.USD -= amount
  def hasParking(self, bondName: str, amount: int):
    if len(self.assets_parking) == 0:
      return False
    if not (bondName in self.assets_parking):
      return False
    if amount > self.assets_parking[bondName]:
      return False
    return True
  def addAssets(self, ticker:str, volume: int):
    if not (ticker in self.assets_position):
      self.assets_position[ticker] = volume
      return

    self.assets_position[ticker] += volume
  def addParking(self, ticker:str, volume: int):
    if not (ticker in self.assets_parking):
      self.assets_parking[ticker] = volume
      return

    self.assets_parking[ticker] += volume
  def removeParking(self, ticker:str, volume: int):
    if not (ticker in self.assets_parking):
      raise KeyError(f"Can't remove {volume} bonds from {ticker}, because it's not in the portfolio")
    if self.assets_parking[ticker] <= volume:
      self.assets_parking[ticker] = 0
      return
    self.assets_parking[ticker] -= volume
  def removeAssets(self, ticker:str, volume: int):
    if not (ticker in self.assets_position):
      raise KeyError(f"Can't remove {volume} bonds from {ticker}, because it's not in the portfolio")
    if self.assets_position[ticker] <= volume:
      self.assets_position[ticker] = 0
      return
    self.assets_position[ticker] -= volume