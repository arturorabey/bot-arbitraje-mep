class BrokerInterface():
  def __init__(self):
    pass
  def buy(self, ticker: str, quantity: int, price: float):
    raise TypeError("This is an interface, please use an implementation")
  def sell(self, ticker: str, quantity: int, price: float):
    raise TypeError("This is an interface, please use an implementation")