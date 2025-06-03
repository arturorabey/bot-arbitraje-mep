from abc import abstractmethod
import asyncio
from pathlib import Path
import queue
import logging
import pandas as pd
import pytest

from typing import AsyncGenerator, Generator, TypedDict
from dataclasses import asdict
from datetime import datetime

type OrdersList = list[OrderRow]
class OrderRow(TypedDict):
  ticker: str
  action: str
  quantity: int
  price: float
  cost: float

type BymaTicker = str
type PrimarySymbol = str

class OrderStorage():
  current_run = f"./logs/orders_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.csv"
  current_run_cols = ["ticker", "datetime", "bid", "ask"]
  ticker: list[BymaTicker] = []
  _datetime: list[datetime] = []
  action: list[str] = []
  quantity: list[float] = []
  price: list[float] = []
  cost: list[float] = []

  def save_new_order(self, order: OrderRow):
    self.ticker.append(order["ticker"])
    self._datetime.append(datetime.now())
    self.action.append(order["action"])
    self.quantity.append(order["quantity"])
    self.price.append(order["price"])
    self.cost.append(order["cost"])
    
    df = pd.DataFrame({
      "ticker":self.ticker,
      "action": self.action,
      "quantity": self.quantity,
      "price": self.price,
      "cost": self.cost
    })
    df.to_csv(self.current_run)


BASE_DIR = Path(__file__).resolve().parent.parent.parent  # Directorio del script actual
class BymaTickerTranslator(): 
  """
  Translate BymaTicker into PrimarySymbol
  """
  def __init__(self, broker:  str):
    
    self.file_path = BASE_DIR / 'src' / 'arbitrage_bot' / 'data' / 'instruments' / f'{broker}_instruments.pkl' # TODO; Not a good practice to manage in this way the paths. Check if the change is done correctlye
    instruments: pd.DataFrame = pd.read_pickle(self.file_path)
    split_index = instruments.index.str.split(' - ', expand=True)

    # transform the MultiIndex "split_index" into a DataFrame
    symbols = split_index.to_frame(index=False)
    symbols.columns = ['market', 'exchange', 'ticker', "type"]
    self.symbols = symbols

  def get_CI_symbol(self, ticker: BymaTicker) -> PrimarySymbol: #TODDO: Check types. Corrected ticker : BymaTickerTranslator to ticker: BymaTicker
      # Filter the rows with ticker = "AL30" and type = "CI"
      filtered_rows = self.symbols[(self.symbols['ticker'] == ticker) & (self.symbols['type'] == 'CI')]
      res = ""
      # Check the number of rows
      if len(filtered_rows) > 1:
        raise ValueError(f"More than one row found for ticker = '{ticker}' and type = 'CI'")
      elif len(filtered_rows) == 1:
        res : str = ' - '.join(filtered_rows.iloc[0]) # type: ignore # TODO: Check type
      else:
        raise ValueError(f"No rows found for ticker = '{ticker}' and type = 'CI'")
      return res

  def getARSCI(self, ticker:str) -> PrimarySymbol: # TODO: deprecate Symbols
    return self.get_CI_symbol(ticker)

  def getUSDCI(self, ticker:str) -> PrimarySymbol:
    return self.get_CI_symbol(f"{ticker}D")


class BrokerInterface():
  byma_traslator: BymaTickerTranslator
  @abstractmethod
  def __init__(self):
    pass
  @abstractmethod
  def buy(self, ticker: BymaTicker, quantity: int, price: float):
    pass
  @abstractmethod
  def sell(self, ticker: BymaTicker, quantity: int, price: float):
    pass



class FakeBroker(BrokerInterface):
  def __init__(self):
    self.orders_list: OrdersList = []
    # The use of queue.Queue is because the "run" method in a "Strategy" class
    # is executed in a separate thread, via "loop.run_executor" in
    # "price_handler".
    self._order_queue: queue.Queue[OrdersList] = queue.Queue()
    self.stream = True
    self.orders_storage = OrderStorage()

  def set_orders_storage(self,storage):
    self.orders_storage = storage

  def buy(self, ticker: str, quantity: int, price:float):
    values: OrderRow = {
      "ticker": ticker,
      "action": "Buy",
      "quantity": quantity,
      "price": price,
      "cost": price * quantity
      }
    
    logging.info("On Buy: %s", values)
    self.orders_list.append(values)
    try:
      self._order_queue.put(self.orders_list.copy())
    # Notice that this shouldn't throw an exception, because we are using a blocking queue.
    except queue.Full as e:
      logging.error("Order queue is full, unable to broadcast new order.")

      # self._order_queue.put(self.orders_list.copy())  # Retry adding the current order

    try:
      self.orders_storage.save_new_order(values)
    except Exception as e:
      logging.error(f"Error saving new order\n{e}", exc_info=sys.exc_info())

  def sell(self, ticker: str, quantity: int, price: float):
    values: OrderRow = {
      "ticker":ticker,
      "action": "Sell",
      "quantity": quantity,
      "price": price,
      "cost": price * quantity
      }
    logging.info("On Sell: %s", values)
    self.orders_list.append(values)
    # Notice that this shouldn't throw an exception, because we are using a blocking queue.
    try:
      self._order_queue.put(self.orders_list.copy())
    # Notice that this shouldn't throw an exception, because we are using a blocking queue.
    except queue.Full as e: 
      logging.error("Order queue is full, unable to broadcast new order.")
      # TODO-migue: add logic 
      # self._order_queue.put(self.orders_list.copy())  # Retry adding the current order TODO-migue : Add logic to delete the queue and read queue.Full in documentationA

    try:
      self.orders_storage.save_new_order(values)
    except Exception as e:
      logging.error(f"Error saving new order\n{e}", exc_info=sys.exc_info())

  async def order_stream(self) -> AsyncGenerator[OrdersList, None]:
    """
    An async generator that yields the updated orders list after each buy or sell action.
    
    Yields:
        A copy of the current orders list
    """
    loop = asyncio.get_event_loop()
    while self.stream:
      is_empty = await loop.run_in_executor(None, self._order_queue.empty)
      if not is_empty:
        # Get the orders list from the queue
        try:
          orders =  await loop.run_in_executor(None, self._order_queue.get_nowait) 
          yield orders
        except queue.Empty:
          logging.error("Order queue is empty, unable to retrieve orders.")
          continue

  def stop(self):
    self.stream = False
    logging.info("Orders stream stopped")




## ACÁ ARRANCAN LOS TESTS


class FakeStorage: # In order to test the save() in an easy way
    def __init__(self):
        self.saved = []

    def save_new_order(self, order):
        self.saved.append(order)

@pytest.fixture
def broker():
    b = FakeBroker()
    dummy = FakeStorage()
    b.set_orders_storage(FakeStorage())
    return b


@pytest.mark.parametrize("action,label", [
    ("buy", "Buy"),
    ("sell", "Sell"),
])
def test_actions_generates_order_row(broker, caplog, action, label): # caplog is a pytest's fixture
    method = getattr(broker, action)
    caplog.set_level(logging.INFO)
    method("A", 5, 200.0)

    assert len(broker.orders_list) == 1
    order = broker.orders_list[0]
    assert order["ticker"] == "A"
    assert order["action"] == label
    assert order["quantity"] == 5
    assert order["price"] == 200.0
    assert order["cost"] == 1000.0


@pytest.mark.parametrize("action,label", [
    ("buy", "Buy"),
    ("sell", "Sell"),
])
def test_actions_copy_in_queue(broker, caplog, action, label): # caplog is a pytest's fixture
    method = getattr(broker, action)
    caplog.set_level(logging.INFO)
    method("A", 5, 200.0)
    queued = broker._order_queue.get_nowait()
    assert queued == broker.orders_list


@pytest.mark.parametrize("action,label", [
    ("buy", "Buy"),
    ("sell", "Sell"),
])
def test_action_storages(broker, caplog,action,label): # caplog is a pytest's fixture
    method = getattr(broker, action)
    caplog.set_level(logging.INFO)
    method("A", 5, 200.0)
    order = broker.orders_list[0]
    assert broker.orders_storage.saved == [order]

@pytest.mark.parametrize("action,label", [
    ("buy", "Buy"),
    ("sell", "Sell"),
])
def test_actions_logs(broker, caplog, action, label): # caplog is a pytest's fixture
    method = getattr(broker, action)
    caplog.set_level(logging.INFO)
    method("A", 5, 200.0)
    assert label in caplog.text
    assert "A" in caplog.text


@pytest.mark.parametrize("action,label", [
    ("buy", "Buy"),
    ("sell", "Sell"),
])
def test_two_sequential_action(broker, caplog, action, label):
    caplog.set_level(logging.INFO)

    method = getattr(broker, action)
    
    # first buy or sell
    method("A", 2, 600.0)
    queue1 = broker._order_queue.get_nowait()
    assert len(broker.orders_list) == 1
    assert queue1 == broker.orders_list
    assert broker.orders_storage.saved[-1]["ticker"] == "A"
    assert label in caplog.text 

    # second buy
    method("B", 2, 600.0)
    queue2 = broker._order_queue.get_nowait()
    assert len(broker.orders_list) == 2
    assert queue2 == broker.orders_list
    assert broker.orders_storage.saved[-1]["ticker"] == "B"
    assert label in caplog.text



@pytest.mark.parametrize("action,label", [
    ("buy", "Buy"),
    ("sell", "Sell"),
])
def test_labels_ok(broker, action, label):
    method = getattr(broker, action)
    method("A", 2, 600.0)
    o = broker.orders_list[-1]
    assert o["action"] == label
    assert o["ticker"] == "A"

def test_queue_full_is_handled_correctly(monkeypatch, broker, caplog): # monkeypatch and caplog are pytest's fixtures. Esto puede pasar? Borrar y armar una nueva?
    caplog.set_level(logging.ERROR)

    def fake_put(arg):
        raise queue.Full()
    
    monkeypatch.setattr(broker._order_queue, "put", fake_put) # Here i force the error
    broker.sell("A", 1, 1000.0) # sell calls put()
    assert "Order queue is full" in caplog.text
    # orders_list stills has the order. Is this correct? If correct, now there is a difference between orders_list and the queue
    assert len(broker.orders_list) == 1

@pytest.mark.asyncio
async def test_yields(broker):
    broker.buy("A", 3, 400.0)   #
    broker.sell("B", 1, 3100.0) # 
    async_gen = broker.order_stream()
    first_order = await anext(async_gen)
    assert first_order == [broker.orders_list[0]]
    second_order = await anext(async_gen)
    assert second_order == broker.orders_list
    broker.stop()
    with pytest.raises(StopAsyncIteration):
        await anext(async_gen)


def test_stops_without_orders(broker):
    broker.stop()
    
    async def collect():
        async for _ in broker.order_stream():
            pytest.skip("error")
    
    asyncio.get_event_loop().run_until_complete(collect())

@pytest.mark.asyncio
async def test_stops_with_more_orders(broker):
    broker.buy("A", 3, 400.0)  
    broker.buy("B", 1, 3100.0) 
    broker.buy("C", 2, 1234.0) 
    
    async_gen = broker.order_stream()
    
    first_order = await anext(async_gen)  
    assert first_order == [broker.orders_list[0]]
    second_order = await anext(async_gen)
    assert second_order == broker.orders_list[0:2]

    
    broker.stop()
    with pytest.raises(StopAsyncIteration):
        await anext(async_gen)
   

# Test a hacer: Cola vacía, le pido next, no se tiene q romper, agrego otra orden, y tiene que seguir andando todo bien. 

# Queue [o1, o1o2, o1o2o3]
# agen -> o1
# agen -> o1o2
# agen -> o1o2o3
# agen -> ok
# agen -> ok
# agen -> o1o2o3o4

