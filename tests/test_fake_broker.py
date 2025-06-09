import asyncio
import logging
import os
import queue
import sys
from pathlib import Path

import pytest

src_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', ''))
sys.path.insert(0, src_path)
from src.arbitrage_bot.server import *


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

# This fails because I eliminated the full logic.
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

@pytest.mark.asyncio
async def test_handles_empty_queue(broker, caplog):
    caplog.set_level(logging.INFO)
    broker.buy("A", 3, 400.0)  
    broker.buy("B", 1, 3100.0) 
    
    agen = broker.order_stream()
    
    first_order = await anext(agen)  
    assert first_order == [broker.orders_list[0]]
    second_order = await anext(agen)
    assert second_order == broker.orders_list[0:2]
    empty_order = await anext(agen)
    assert empty_order == []


    broker.buy("C", 2, 1234.0) 
    third_order = await anext(agen)
    assert third_order == broker.orders_list

