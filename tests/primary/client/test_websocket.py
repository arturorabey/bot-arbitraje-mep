import sys
import os
# Agrega la raíz del proyecto al path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))

from src.arbitrage_bot.primary.clients import WSMarketDataClient
import pytest

from src.arbitrage_bot.primary.symbols import SymbolsMannager
import logging

LOGGER = logging.getLogger(__name__)

# 
def test_parse_message():
  msg = """
  {
      "type": "Md",
      "instrumentId": {
          "marketId": "ROFX",
          "symbol": "MERV - XMEV - GD29 - CI"
      },
      "marketData": {
          "OF": [
              {
                  "price": 189,
                  "size": 21
              }
          ],
          "BI": [
              {
                  "price": 188,
                  "size": 13
              }
          ]
      }
  }
  """
  res = WSMarketDataClient._parse_message(msg) # type: ignore # May ignore this warning for this test
  assert res is not None
  assert res.byma_ticker == "GD29"
  assert res.bid == 188
  assert res.ask == 189


@pytest.mark.asyncio
async def no_test_client():
  sm = SymbolsMannager("veta")
  tickers = ["AL30","GD30","AL30D"]
  symbols = [sm.getARSCI(x) for x in tickers]
  client = WSMarketDataClient("veta")
  count = 0
  LOGGER.info(f"SYMBOS:\n{str(symbols)}")
  LOGGER.info("Started connection")
  async for price in client.run(symbols):
    assert price is not None
    LOGGER.info(f"Received Price! {price.byma_ticker} {str(price)}")
    if count == 3:
      break
    assert price != None
    assert price.byma_ticker in tickers 
    assert price.bid > 0
    assert price.ask > 0
    count += 1
  LOGGER.info("Ended connection")