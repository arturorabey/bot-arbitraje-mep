# from src.arbitrage_bot.orders_manager import Order 
from src.arbitrage_bot.broker import Broker

broker = Broker("veta", "4407")

def validation_factory():
  def validation():
    broker.get_money_available()
  
  return validation

if __name__ == "__main__":
  val = validation_factory()
  val()