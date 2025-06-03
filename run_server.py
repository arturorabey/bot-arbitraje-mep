import asyncio
from src.arbitrage_bot.server import run_ws_server
# from src.arbitrage_bot.server 
import logging

if __name__ == "__main__":
  asyncio.run(run_ws_server())