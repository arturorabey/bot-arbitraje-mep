class Portfolio:
  def __init__(self):
    self.AssetsPosition = {}
    self.AssetsParking = {}
    self.USD = 0
    self.ARS = 0
    # self.BondArbitrage = []
  def depositARS(self, amount: int):
    self.ARS += amount
  def depositUSD(self, amount: int):
    self.USD += amount
  def hasParking(self, bondName: str, amount: int):
    if len(self.BondsParking) == 0:
      return False
    if self.BondsParking[bondName] < amount:
      return False
    return True
  def addAssets(self, ticker:str, volume: int):
    if not (ticker in self.AssetsPosition):
      self.AssetsPosition[ticker] = volume

    self.AssetsPosition[ticker] += volume
  def addParking(self, ticker:str, volume: int):
    if not (ticker in self.BondsParking):
      self.BondsParking[ticker] = volume

    self.BondsParking[ticker] += volume
  def removeParking(self, ticker:str, volume: int):
    if not (ticker in self.BondsParking):
      raise ValueError(f"Can't remove {volume} bonds from {ticker}, because it's not in the portfolio")
    self.BondsParking[ticker] -= volume
  def removeAssets(self, ticker:str, volume: int):
    if not (ticker in self.BondsParking):
      raise ValueError(f"Can't remove {volume} bonds from {ticker}, because it's not in the portfolio")
    self.AssetsPosition[ticker] -= volume