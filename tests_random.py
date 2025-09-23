from src.arbitrage_bot.server import Broker
from src.arbitrage_bot.primary.symbols import SymbolsMannager
from src.arbitrage_bot.primary.order_mannager import StrategyExecution

sym = SymbolsMannager("veta")

broker = Broker("veta", "CUENTA_VETA")

sym = sym.getCI("AL30D")

print(sym)
res = broker.http_client.last_price(sym, "ROFX")
BID = float(res["marketData"]["BI"][0]["price"])
print(BID)
execution = StrategyExecution(id="1",orders=[])
broker.order_manager.add_execution(execution)
res = broker.buy(sym,1,price=BID, execution_id=execution.id)

# print(res)