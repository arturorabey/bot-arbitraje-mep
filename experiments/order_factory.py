# from src.arbitrage_bot.orders_manager import Order 
from src.arbitrage_bot.broker import Broker, MoneyAvailable

broker = Broker("veta", "CUENTA_VETA")

def validation_factory():
  def validation() -> MoneyAvailable:
    return broker.get_money_available() # type: ignore
  
  return validation

if __name__ == "__main__":
  val = validation_factory()
  print(val()["ars"])