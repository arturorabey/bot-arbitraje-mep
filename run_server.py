import asyncio
from src.arbitrage_bot.server import run_ws_server
# from src.arbitrage_bot.server 
import logging

format = "%(asctime)s: %(message)s"
logging.basicConfig(format=format, level=logging.INFO,
                    datefmt="%H:%M:%S")

if __name__ == "__main__":
  asyncio.run(run_ws_server())