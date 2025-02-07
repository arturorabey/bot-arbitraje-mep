class BrokerInterface():
  def __init__(self):
    pass
  def buy(ticker: str, quantity: int, price: float):
    raise TypeError("This is an interface, please use an implementation")
  def sell(ticker: str, quantity: int, price: float):
    raise TypeError("This is an interface, please use an implementation")