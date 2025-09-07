from dataclasses import dataclass
from datetime import datetime
from typing import List
import pandas as pd
from src.arbitrage_bot.arbitrage.order_book import OrderBook
from arbitrage_bot.id_types import MepKey
from src.arbitrage_bot.arbitrage.prices import BymaPrice, MepPrice
from src.arbitrage_bot.arbitrage.portfolio import Portfolio
from src.arbitrage_bot.arbitrage.strategies import MepListStrategy

@dataclass
class OrdersState():
  datetime: datetime
  order_book: OrderBook

@dataclass
class MepState():
  datetime: datetime
  mep_list: List[MepPrice]

@dataclass
class Arbitrage:
  cheapest_ask: MepPrice
  priciest_ask: MepPrice
  cheapest_bid: MepPrice
  priciest_bid: MepPrice

@dataclass
class ArbitrageState:
  datetime: datetime
  arbitrage: Arbitrage

def run_backtest(prices: pd.DataFrame, portfolio: Portfolio, mep_list_strategy: MepListStrategy, subscribe_tickers_set: set[MepKey]):
  arbitrage_states: list[ArbitrageState] = []
  orders_states: list[OrdersState] = []
  mep_states: list[MepState] = []
  for index, row in prices.iterrows():
      p = BymaPrice(
          bid=row["bid"],
          ask=row["ask"],
          byma_ticker=row["ticker"]
      )
      portfolio.order_book.updatePrice(p)
      tickers_list = portfolio.order_book.get_ticker_lists()
      tickers_set = set(tickers_list)
      tickers_to_arbitrate = list(tickers_set & subscribe_tickers_set)
      mep_list = []
      try:
          mep_list = mep_list_strategy.create_mep_list(portfolio, mep_keys=tickers_to_arbitrate)
      except KeyError:
          continue
      mep_state = MepState(datetime=row["datetime"], mep_list=mep_list)
      mep_states.append(mep_state)

      order = OrdersState(row["datetime"], OrderBook.copy(portfolio.order_book))
      orders_states.append(order)
      ordered_ask = sorted(mep_list, key=lambda mep: mep.ask)
      ordered_bid = sorted(mep_list, key=lambda mep: mep.bid)

      cheapest_bid = ordered_bid[0]
      priciest_bid = ordered_bid[-1]
      cheapest_ask = ordered_ask[0]
      priciest_ask = ordered_ask[-1]

      arbitrage = Arbitrage(
          cheapest_bid=cheapest_bid,
          priciest_bid=priciest_bid,
          cheapest_ask=cheapest_ask,
          priciest_ask=priciest_ask
      ) # type: ignore
      arbitrage_states.append(ArbitrageState(row["datetime"], arbitrage))
  return arbitrage_states, orders_states, mep_states