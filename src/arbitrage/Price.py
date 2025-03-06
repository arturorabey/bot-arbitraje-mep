class Price:
  def __init__(self, bid: float, ask: float, ticker: str =None):
    self.bid = bid
    self.ask = ask
    self.ticker = ticker
  def __str__(self):
    return f"Bid: {self.bid:.2f} | Ask: {self.ask:.2f}"