import pytest
import json
from unittest.mock import MagicMock, AsyncMock
from src.arbitrage_bot.primary.order_mannager import OrderManager, PrimaryOrder, StrategyExecution, StrategyExecutionId
from src.arbitrage_bot.primary.execution_reports import OrderMessage
from websockets.exceptions import ConnectionClosedOK

class FakeWebSocket:
    def __init__(self):
        self._messages = iter(["msg1", "msg2"])
    async def recv(self):
        try:
            return next(self._messages)
        except StopIteration:
            raise ConnectionClosedOK(code=1000, reason="Test end")
    async def __aenter__(self):
        return self
    async def __aexit__(self, exc_type, exc, tb):
        return False

class WebSocketClosed(Exception):
    pass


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

def test_cancel_order_sets_status_cancelled():
    om = OrderManager()
    order = make_primary_order("id_101")
    assert order.status == "PENDING"
    om.cancel_order(order)
    assert order.status == "CANCELLED"

def test_cancel_all_orders_on_cancelled_report(monkeypatch):
    """
    Si una orden viene cancelada y ninguna fue ejecutada, se deben cancelar todas.
    """
    om = OrderManager()
    # Mock order_executed para que siempre devuelva False
    om.order_executed = MagicMock(return_value=False)

    # Setup: 3 órdenes en la misma ejecución de estrategia
    orders = [make_primary_order(f"id_{i}") for i in range(3)]
    exec_id = 1
    strategy_exec = StrategyExecution(id=exec_id, orders=orders)
    om.id2execution[exec_id] = strategy_exec
    for order in orders:
        om.order2strategy[order.order_id] = exec_id

    # Llega un mensaje de cancelación para la primera orden
    msg = make_cancelled_message(orders[0].order_id)
    om.process_message(msg)

    # Se deben cancelar las 3 órdenes
    for order in orders:
        assert order.status == "CANCELLED"

def test_alert_on_cancelled_if_any_executed(monkeypatch):
    """
    Si una orden viene cancelada y alguna fue ejecutada, se debe levantar la alerta.
    """
    om = OrderManager()
    om.cancel_order = MagicMock()
    om.alert = MagicMock()

    # Setup: 2 órdenes, una ejecutada
    orders = [
        make_primary_order("id_1", executed=True),
        make_primary_order("id_2", executed=False)
    ]
    exec_id = 2
    strategy_exec = StrategyExecution(id=exec_id, orders=orders)
    om.id2execution[exec_id] = strategy_exec
    for order in orders:
        om.order2strategy[order.order_id] = exec_id

    # Mock order_executed para que devuelva True si la orden tiene _executed=True
    def fake_order_executed(order):
        return getattr(order, "_executed", False)
    om.order_executed = fake_order_executed

    # Llega un mensaje de cancelación para la orden no ejecutada
    msg = make_cancelled_message("id_2")
    om.process_message(msg)

    # Se debe haber llamado a alert
    om.alert.assert_called_once()


def test_process_message_with_non_cancelled_calls_action():
    om = OrderManager()
    order = make_primary_order("id_102")
    exec_id = 88
    om.id2execution[exec_id] = StrategyExecution(id=exec_id, orders=[order])
    om.order2strategy[order.order_id] = exec_id

    # Mensaje con status diferente a CANCELLED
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
    om.process_message(msg)
    om.action_on_other_orders.assert_called_once()

def test_register_orphans_is_called_by_alert(monkeypatch):
    om = OrderManager()
    om.register_orphans = MagicMock()
    om.alert()
    om.register_orphans.assert_called_once()


def test_process_message_cancel_all_if_none_executed(monkeypatch):
    om = OrderManager()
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
    om.process_message(msg)
    for order in orders:
        assert order.status == "CANCELLED"

def test_strategy_execution_dataclass_fields():
    exec_id = 123
    orders = [make_primary_order("id_401")]
    se = StrategyExecution(id=exec_id, orders=orders)
    assert se.id == exec_id
    assert se.orders == orders

@pytest.mark.asyncio
async def test_connect_ws_calls_process_message(monkeypatch):
    om = OrderManager()
    om.process_message = MagicMock()

    # Fake websocket que devuelve dos mensajes y luego lanza StopAsyncIteration
    class FakeWebSocket:
        def __init__(self):
            self._messages = iter(["msg1", "msg2"])
        async def recv(self):
            try:
                return next(self._messages)
            except StopIteration:
                raise WebSocketClosed()
        async def __aenter__(self):
            return self
        async def __aexit__(self, exc_type, exc, tb):
            return False
    
    monkeypatch.setattr("websockets.connect", lambda *args, **kwargs: FakeWebSocket())

    # Ejecuta connect_ws y espera que termine por StopIteration
    with pytest.raises(StopIteration):
        await om.connect_ws("ws://fakeurl")

    assert om.process_message.call_count == 2
