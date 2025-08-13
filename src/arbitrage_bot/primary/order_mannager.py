import websockets
import queue
from src.arbitrage_bot.primary.clients import WSMarketDataClient
from dataclasses import dataclass
from enum import Enum

type PrimaryOrderId = str
type PrimaryClientOrderId = str

@dataclass 
class PrimaryOrderStatus:
  order_id: PrimaryOrderId
  client_order_id: PrimaryClientOrderId
  status: str
  text: str
  

@dataclass
class PrimaryOrder(PrimaryOrderStatus):
  ticker: str
  action: str
  quantity: int
  price: float
  cost: float

type StrategyExecutionId = int
@dataclass
class StrategyExecution:
  id: StrategyExecutionId
  orders: list[PrimaryOrder]
  def cancel_all(self):
    raise TypeError("WIP")

# Maps the strategy execution id with it's instance.
type StrategyExecutionDict=dict[StrategyExecutionId, StrategyExecution]

# Maps the order with it's correspondance strategy execution
type OrdersDictionary = dict[PrimaryOrderId, StrategyExecutionId]

class OrderMannager:
  __order_qeue = queue.Queue()
  # __orders_ws_client = 