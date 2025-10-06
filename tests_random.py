from src.arbitrage_bot.server import Broker
from src.arbitrage_bot.primary.symbols import SymbolsMannager
from src.arbitrage_bot.primary.order_mannager import StrategyExecution

sym = SymbolsMannager("veta")

broker = Broker("veta", "CUENTA_VETA")
money_available = broker.get_money_available()

print("ars  : ", money_available["ars"])
print("usd d: ", money_available["usd_d"])

res = broker.http_client.positions("CUENTA_VETA")

positions = {}
for pos in res["positions"]:
  ref = (pos["instrument"]["symbolReference"])
  positions[ref] = int(pos["buySize"])

print(positions)