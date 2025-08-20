import pytest
import json
from unittest.mock import MagicMock, AsyncMock
from src.arbitrage_bot.primary.order_mannager import OrderManager, PrimaryOrder, StrategyExecution, StrategyExecutionId
from src.arbitrage_bot.primary.execution_reports import OrderMessage
from websockets.exceptions import ConnectionClosedOK
import asyncio


# TODO: MANAGER, BASE DE DATOS, ORDENES HTTPS DE BUY SELL Y CANCELL.



def make_primary_order(order_id, status="PENDING", executed=False):
    # Simula una PrimaryOrder con los campos mínimos necesarios
    order = PrimaryOrder(
        order_id=order_id,
        client_order_id=f"cl_{order_id}",
        status=status,
        text="",
        ticker="DLR/DIC23",
        action="BUY",
        quantity=10,
        price=189,
        cost=1890
    )
    # Agrega un atributo extra para simular si fue ejecutada ante la ambiguedad
    order._executed = executed
    return order

def make_cancelled_message(order_id):
    return json.dumps({
        "type": "or",
        "orderReport": {
            "orderId": order_id,
            "clOrdId": f"cl_{order_id}",
            "proprietary": "PBCP",
            "execId": "execid",
            "accountId": {"id": "30"},
            "instrumentId": {"marketId": "ROFX", "symbol": "DLR/DIC23"},
            "price": 189,
            "orderQty": 10,
            "ordType": "LIMIT",
            "side": "BUY",
            "timeInForce": "DAY",
            "transactTime": "20230204-11:41:54",
            "avgPx": 0,
            "lastPx": 0,
            "lastQty": 0,
            "cumQty": 0,
            "leavesQty": 10,
            "status": "CANCELLED",
            "text": "Reemplazada"
        }
    })

def make_status_message(order_id, status, text=""):
    return json.dumps({
        "type": "or",
        "orderReport": {
            "orderId": order_id,
            "clOrdId": f"cl_{order_id}",
            "proprietary": "PBCP",
            "execId": "execid",
            "accountId": {"id": "30"},
            "instrumentId": {"marketId": "ROFX", "symbol": "DLR/DIC23"},
            "price": 189,
            "orderQty": 10,
            "ordType": "LIMIT",
            "side": "BUY",
            "timeInForce": "DAY",
            "transactTime": "20230204-11:41:54",
            "avgPx": 0,
            "lastPx": 0,
            "lastQty": 0,
            "cumQty": 0,
            "leavesQty": 10,
            "status": status,
            "text": text
        }
    })

@pytest.mark.asyncio
async def test_cancel_order_sets_status_cancelled():
    om = OrderManager('veta')
    order = make_primary_order("id_101")
    assert order.status == "PENDING"
    om.cancel_order(order)
    assert order.status == "CANCELLED"

@pytest.mark.asyncio
async def test_cancel_all_orders_on_cancelled_report():
    om = OrderManager('veta')
    om.order_executed = MagicMock(return_value=False)
    orders = [make_primary_order(f"id_{i}") for i in range(3)]
    exec_id = 1
    strategy_exec = StrategyExecution(id=exec_id, orders=orders)
    om.id2execution[exec_id] = strategy_exec
    for order in orders:
        om.order2strategy[order.order_id] = exec_id
    msg = make_cancelled_message(orders[0].order_id)
    await om._message_queue.put(msg)
    consumer = asyncio.create_task(om._consume_messages())
    await asyncio.sleep(0.1)
    consumer.cancel()
    for order in orders:
        assert order.status == "CANCELLED"

@pytest.mark.asyncio
async def test_alert_on_cancelled_if_any_executed():
    om = OrderManager('veta')
    om.cancel_order = MagicMock()
    om.alert = MagicMock()
    orders = [
        make_primary_order("id_1", executed=True),
        make_primary_order("id_2", executed=False)
    ]
    exec_id = 2
    strategy_exec = StrategyExecution(id=exec_id, orders=orders)
    om.id2execution[exec_id] = strategy_exec
    for order in orders:
        om.order2strategy[order.order_id] = exec_id
    def fake_order_executed(order):
        return getattr(order, "_executed", False)
    om.order_executed = fake_order_executed
    msg = make_cancelled_message("id_2")
    await om._message_queue.put(msg)
    consumer = asyncio.create_task(om._consume_messages())
    await asyncio.sleep(0.1)
    consumer.cancel()
    om.alert.assert_called_once()

@pytest.mark.asyncio
async def test_process_message_with_non_cancelled_calls_action():
    om = OrderManager('veta')
    order = make_primary_order("id_102")
    exec_id = 88
    om.id2execution[exec_id] = StrategyExecution(id=exec_id, orders=[order])
    om.order2strategy[order.order_id] = exec_id
    msg = json.dumps({
        "type": "or",
        "orderReport": {
            "orderId": order.order_id,
            "clOrdId": order.client_order_id,
            "proprietary": "PBCP",
            "execId": "execid",
            "accountId": {"id": "30"},
            "instrumentId": {"marketId": "ROFX", "symbol": "DLR/DIC23"},
            "price": 189,
            "orderQty": 10,
            "ordType": "LIMIT",
            "side": "BUY",
            "timeInForce": "DAY",
            "transactTime": "20230204-11:41:54",
            "avgPx": 0,
            "lastPx": 0,
            "lastQty": 0,
            "cumQty": 0,
            "leavesQty": 10,
            "status": "NEW",
            "text": "Aceptada"
        }
    })
    om.action_on_other_orders = MagicMock()
    await om._message_queue.put(msg)
    consumer = asyncio.create_task(om._consume_messages())
    await asyncio.sleep(0.1)
    consumer.cancel()
    om.action_on_other_orders.assert_called_once()

@pytest.mark.asyncio
async def test_register_orphans_is_called_by_alert():
    om = OrderManager('veta')
    om.register_orphans = MagicMock()
    om.alert()
    om.register_orphans.assert_called_once()

@pytest.mark.asyncio
async def test_process_message_cancel_all_if_none_executed():
    om = OrderManager('veta')
    orders = [make_primary_order("id_301"), make_primary_order("id_302")]
    exec_id = 56
    om.id2execution[exec_id] = StrategyExecution(id=exec_id, orders=orders)
    for order in orders:
        om.order2strategy[order.order_id] = exec_id
    def fake_cancel_order(order):
        order.status = "CANCELLED"
    om.cancel_order = MagicMock(side_effect=fake_cancel_order)
    om.order_executed = MagicMock(return_value=False)
    msg = make_cancelled_message("id_301")
    await om._message_queue.put(msg)
    consumer = asyncio.create_task(om._consume_messages())
    await asyncio.sleep(0.1)
    consumer.cancel()
    for order in orders:
        assert order.status == "CANCELLED"

@pytest.mark.asyncio
async def test_status_changes_to_new():
    om = OrderManager('veta')
    order = make_primary_order("id_1", status="PENDING")
    exec_id = 1
    om.id2execution[exec_id] = StrategyExecution(id=exec_id, orders=[order])
    om.order2strategy[order.order_id] = exec_id
    msg = make_status_message(order.order_id, "NEW", "Aceptada")
    await om._message_queue.put(msg)
    consumer = asyncio.create_task(om._consume_messages())
    await asyncio.sleep(0.1)
    consumer.cancel()
    assert order.status == "NEW"
    assert order.text == "Aceptada"

@pytest.mark.asyncio
async def test_status_changes_to_filled():
    om = OrderManager('veta')
    order = make_primary_order("id_2", status="NEW")
    exec_id = 2
    om.id2execution[exec_id] = StrategyExecution(id=exec_id, orders=[order])
    om.order2strategy[order.order_id] = exec_id
    msg = make_status_message(order.order_id, "FILLED", "Completada")
    await om._message_queue.put(msg)
    consumer = asyncio.create_task(om._consume_messages())
    await asyncio.sleep(0.1)
    consumer.cancel()
    assert order.status == "FILLED"
    assert order.text == "Completada"

@pytest.mark.asyncio
async def test_status_changes_to_rejected():
    om = OrderManager('veta')
    order = make_primary_order("id_3", status="PENDING")
    exec_id = 3
    om.id2execution[exec_id] = StrategyExecution(id=exec_id, orders=[order])
    om.order2strategy[order.order_id] = exec_id
    msg = make_status_message(order.order_id, "REJECTED", "No hay saldo")
    await om._message_queue.put(msg)
    consumer = asyncio.create_task(om._consume_messages())
    await asyncio.sleep(0.1)
    consumer.cancel()
    assert order.status == "REJECTED"
    assert order.text == "No hay saldo"

@pytest.mark.asyncio
async def test_status_changes_multiple_orders():
    om = OrderManager('veta')
    orders = [make_primary_order(f"id_{i}", status="PENDING") for i in range(5)]
    exec_id = 4
    om.id2execution[exec_id] = StrategyExecution(id=exec_id, orders=orders)
    for order in orders:
        om.order2strategy[order.order_id] = exec_id
    # Cambia el estado de todas a NEW
    for order in orders:
        msg = make_status_message(order.order_id, "NEW", "Aceptada")
        await om._message_queue.put(msg)
    consumer = asyncio.create_task(om._consume_messages())
    await asyncio.sleep(0.2)
    consumer.cancel()
    for order in orders:
        assert order.status == "NEW"
        assert order.text == "Aceptada"

def test_strategy_execution_dataclass_fields():
    exec_id = 123
    orders = [make_primary_order("id_401")]
    se = StrategyExecution(id=exec_id, orders=orders)
    assert se.id == exec_id
    assert se.orders == orders

@pytest.mark.asyncio
async def test_connect_ws_calls_consumer(monkeypatch):
    class FakeWebSocket:
        def __init__(self):
            self._messages = iter(["msg1", "msg2"])
        async def recv(self):
            try:
                return next(self._messages)
            except StopIteration:
                raise Exception("Test end")
        async def __aenter__(self):
            return self
        async def __aexit__(self, exc_type, exc, tb):
            return False
    
    om = OrderManager('veta')
    om._consume_messages = AsyncMock()
    monkeypatch.setattr("websockets.connect", lambda *args, **kwargs: FakeWebSocket())
    await om.connect_ws("ws://fakeurl")
    om._consume_messages.assert_called_once()

@pytest.mark.asyncio
async def test_all_messages_are_processed_even_if_fast():
    om = OrderManager('veta')
    om.process_message = MagicMock()
    # Encolamos 10 mensajes rápidamente
    for i in range(10):
        await om._message_queue.put(f"msg_{i}")
    consumer = asyncio.create_task(om._consume_messages())
    await asyncio.sleep(0.2)
    consumer.cancel()
    # Se procesaron todos los mensajes
    assert om.process_message.call_count == 10
    # Se procesaron en orden
    for idx, call in enumerate(om.process_message.call_args_list):
        assert call.args[0] == f"msg_{idx}"

@pytest.mark.asyncio
async def test_queue_continues_after_exception():
    om = OrderManager('veta')
    # Simula que el segundo mensaje lanza excepción
    def fake_process_message(msg):
        if msg == "bad_msg":
            raise ValueError("Error!")
    om.process_message = MagicMock(side_effect=fake_process_message)
    await om._message_queue.put("msg_1")
    await om._message_queue.put("bad_msg")
    await om._message_queue.put("msg_3")
    consumer = asyncio.create_task(om._consume_messages())
    await asyncio.sleep(0.2)
    consumer.cancel()
    # Se intentaron procesar los 3 mensajes
    assert om.process_message.call_count == 3

@pytest.mark.asyncio
async def test_queue_waits_for_new_messages():
    om = OrderManager('veta')
    om.process_message = MagicMock()
    consumer = asyncio.create_task(om._consume_messages())
    # No hay mensajes al principio
    await asyncio.sleep(0.05)
    assert om.process_message.call_count == 0
    # Ahora agregamos uno
    await om._message_queue.put("msg_1")
    await asyncio.sleep(0.05)
    assert om.process_message.call_count == 1
    consumer.cancel()
