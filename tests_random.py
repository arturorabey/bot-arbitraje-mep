import asyncio
from dataclasses import dataclass

from enum import Enum
from typing import Any, Coroutine
from src.arbitrage_bot.server import Broker
from src.arbitrage_bot.primary.symbols import SymbolsMannager
from src.arbitrage_bot.primary.order_mannager import StrategyExecution
from src.arbitrage_bot.primary.clients import WSOrdersClient
# from typing import 
# from collections.abs import Coroutine

#== Test Async Comunication with Event
# class AsyncBroadcast():
#   def __init__(self):
#     pass

#== Test orders client websocket
# client = WSOrdersClient("veta")

# async def main():
#   print("Start Listenning")
#   async for status in client.run():
#     print("\t Status!")
#     print(status)

# asyncio.run(main())

#== Get Positiones
# sym = SymbolsMannager("veta")

# broker = Broker("veta", "CUENTA_VETA")
# money_available = broker.get_money_available()

# print("ars  : ", money_available["ars"])
# print("usd d: ", money_available["usd_d"])

# res = broker.http_client.positions("CUENTA_VETA")

# positions = {}
# for pos in res["positions"]:
#   ref = (pos["instrument"]["symbolReference"])
#   positions[ref] = int(pos["buySize"])

# print(positions)
