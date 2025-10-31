from dataclasses import dataclass
import logging
import queue
# from typing import Callable, TypedDict
from collections.abc import Callable
from enum import Enum
from src.arbitrage_bot.async_observer import NewDataObserver
from src.arbitrage_bot.primary.clients import WSOrdersClient
from src.arbitrage_bot.id_types import BymaTicker

class Operation(Enum):
  BUY = 1
  SELL = 2

@dataclass
class OrderParameters:
  kind: Operation
  ticker: BymaTicker
  price: float
  quantity: int

@dataclass
class Order:
  parameters: OrderParameters
  validation: Callable[[], bool]
  execution: Callable[[], bool]

@dataclass
class Execution:
  id: str
  validation: Callable[[], bool]
  orders_generation: Callable[[],list[Order]]

class OrdersManager():
  def __init__(self, provider: str, orders_observer: NewDataObserver[OrderParameters]) -> None:
    pass
    self.execution_qeue = queue.Queue()
    self.ws_orders = WSOrdersClient(provider)
    self.orders_observer = orders_observer
  def add_order(self) -> None:
    pass
  async def execute_order(self, order: Order):
    pass
  async def process_execution(self, execution: Execution) -> None:
    if not execution.validation():
      return

    for order in execution.orders_queue:
      count = 0
      while not order.validation() and count <= 5:
        #TODO: create a "time observer", 
        #I want that this validation occurs per
        #second. If an order takes more than T seconds, cancel the whole
        #execution, raise an error and continue with the next execution
        await self.orders_observer.wait()
        count += 1
      if count == 5:
        logging.error(f"Order couldn't execute, so we cancell all further execution\nparameters: {order.parameters}\nexecution:{execution.id}")
        return 
      order.execution()
      
    pass