import os
import websockets
import asyncio
# from src.arbitrage_bot.primary.clients import WSMarketDataClient
from dataclasses import dataclass
from dacite import from_dict as dacite_from_dict
import sqlite3
from datetime import datetime
from dotenv import load_dotenv

from src.arbitrage_bot.primary.db_init import create_tables
from src.arbitrage_bot.primary.clients import HTTPClient, WSOrdersClient

from .execution_reports import OrderMessage, OrderReport

import json 
import logging
import sys   # faltaba sys para el StreamHandler
load_dotenv()

LOGS_ROOT = os.environ.get('LOGS_ROOT')
LOGS_ERRORS = os.environ.get('LOGS_ERRORS')
LOGS_PRICES = os.environ.get('LOGS_PRICES')
LOGS_ORDERS = os.environ.get('LOGS_ORDERS')
LOGS_GENERAL = os.environ.get('LOGS_GENERAL')

PATHS = [LOGS_ROOT, LOGS_ERRORS, LOGS_PRICES, LOGS_ORDERS, LOGS_GENERAL]
PATH_NAMES = ['LOGS_ROOT', 'LOGS_ERRORS', 'LOGS_PRICES', 'LOGS_ORDERS', 'LOGS_GENERAL']

for path, name in zip(PATHS, PATH_NAMES):
    if path is None:
        raise ValueError(f"Environment variable {name} is not set.")
    if not os.path.exists(path):
        os.makedirs(path, exist_ok=True)

logs_filename = f"{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.log" # general logs will be writen here.

errors_logs_filename = os.path.join(LOGS_ERRORS,logs_filename) # type: ignore
prices_logs_filename = os.path.join(LOGS_PRICES,logs_filename) # type: ignore
orders_logs_filename = os.path.join(LOGS_ORDERS,logs_filename) # type: ignore
general_logs_filename = os.path.join(LOGS_GENERAL,logs_filename) # type: ignore

logging.basicConfig(
    level=logging.INFO,  
    format='%(asctime)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s',
    handlers=[
        logging.FileHandler(general_logs_filename), # writes on the file
        logging.StreamHandler(sys.stdout)           # prints on the console.
    ]
)

error_handler = logging.FileHandler(errors_logs_filename)
error_handler.setLevel(logging.ERROR) 
error_handler.setFormatter(logging.Formatter(
    '%(asctime)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s'
))

logging.getLogger().addHandler(error_handler)


@dataclass
class PrimaryOrder():
    order_id: str
    client_order_id: str
    status: str
    action: str
    quantity: int
    price: float
    cost: float
    ticker: str
    text: str
    datetime:str

@dataclass
class StrategyExecution:
    id: str
    orders: list[PrimaryOrder]

# Maps the strategy execution id with it's instance. 
type StrategyExecutionDict = dict[str, StrategyExecution]

# Maps the order with it's correspondance strategy execution
type OrdersDictionary = dict[str, str]


class DataBase:
    """
    Clase para manejar la base de datos.
    Aquí se implementarán las operaciones CRUD necesarias.
    """
    def __init__(self, db_path="arbitrage.db", in_memory=False):
        self.in_memory = in_memory
        self.db_path = db_path
        logging.debug("Base de datos inicializada correctamente.")

    def connect_to_db(self):
        conn = None
        if self.in_memory:
            logging.info("Inicializando base de datos en memoria.")
            conn = sqlite3.connect(":memory:")
        else:
            logging.info(f"Conectando a base de datos en {self.db_path}.")
            conn = sqlite3.connect(self.db_path)   

        create_tables(conn)
        logging.debug("Base de datos inicializada correctamente.")
        return conn
    
    def save_execution(self, execution : StrategyExecution):
        logging.info(f"Guardando ejecución {execution.id} en base de datos.")
        conn = self.connect_to_db()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO Execution (execution_id, datetime)
            VALUES (?, ?) 
        """, (execution.id,execution.id)) 
        conn.commit()
        logging.info("Commit a base de datos completado")

    def save_order(self, order: PrimaryOrder, strategy_execution_id: str):
        logging.info(f"Guardando orden {order.client_order_id} (exec {strategy_execution_id}) en base de datos con estado {order.status}.")
        # Insertar la orden
        conn = self.connect_to_db()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO Orders 
            (client_order_id, order_id, execution_id, ticker, datetime, action, quantity, price, cost)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            str(order.client_order_id),
            str(order.order_id),
            str(strategy_execution_id),
            str(order.ticker),
            str(order.datetime),
            str(order.action),
            int(order.quantity),
            float(order.price),
            float(order.cost)
        ))
        # TODO: FALTA EL CLIENT_ORDER_ID
        # Insertar el estado de la orden
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO Orders_State (client_order_id, order_id, status, text)
            VALUES (?, ?, ?, ?)
        """, (
            order.client_order_id,
            order.order_id,
            order.status,
            order.text
        ))
        
        conn.commit()

# TODO: Cambiar todos los order_id por client_id
class OrderManager:
    """
    Administra las órdenes y su relación con ejecuciones de estrategias.
    """

    def __init__(self, broker, db_in_memory = False) -> None:
        self.order2strategy: OrdersDictionary = {}
        self.id2execution: StrategyExecutionDict = {}
        self._message_queue = asyncio.Queue()  
        self.ws_client = WSOrdersClient(broker) 
        self.http_client = HTTPClient(broker) 
        self.database = DataBase(in_memory=db_in_memory)  
        self.proprietary = 'proprietary'
        logging.info("OrderManager inicializado.")

    # TODO: Defninir si esto debe seguir existinedo
    async def old_connect_ws(self, ws_url: str):
        try:
            async with websockets.connect(ws_url) as websocket:
                logging.info("Conectado al WebSocket de órdenes.") 
                consumer_task = asyncio.create_task(self._consume_messages())
                while True:
                    mensaje = await websocket.recv()
                    await self._message_queue.put(mensaje)
        except Exception as e:
            logging.error(f"Error en WebSocket: {e}", exc_info=True)
        finally:
            consumer_task.cancel()
    
    async def connect_ws(self):
        consumer_task = asyncio.create_task(self._consume_messages())
        try:
            async for message in self.ws_client.run():
                await self._message_queue.put(message)
        except Exception as e:
            logging.error(f"Error en WebSocket: {e}", exc_info=True)
        finally:
            consumer_task.cancel()

    async def _consume_messages(self):
        while True:
            mensaje = await self._message_queue.get()
            try:
                logging.debug(f"Procesando mensaje recibido: {mensaje}")
                await self.process_message(mensaje)
            except Exception as e:
                logging.error(f"Error procesando mensaje: {e}", exc_info=True)
            finally:
                self._message_queue.task_done()

    def register_order_as_orphan(self, order: PrimaryOrder, strategy_execution_id : str) -> None:
        old_status = order.status
        logging.warning(f"Registrando orden huérfana {order.client_order_id}, status anterior: {old_status}")
        if old_status == "FILLED":
            order.status = f"ORPHAN - {old_status}" 
        else:
            order.status = f"ERROR - {old_status}"
        self.database.save_order(order, strategy_execution_id)

    def alert(self, executionId: str | None = None):
        logging.warning(f"⚠️ Alert in execution {executionId if executionId else 'UNKNOWN'}")

    async def cancel_order(self, order: PrimaryOrder, actual_execution_id : str):
        logging.info(f"Intentando cancelar orden {order.client_order_id} de exec {actual_execution_id}.")
        try:
            res = self.http_client.cancel_order(order.client_order_id, self.proprietary)
        except Exception as e:
            logging.error(f"Error HTTP al cancelar orden {order.order_id}: {e}", exc_info=True)
            return

        strategy_execution_id : str = self.order2strategy[order.client_order_id]
        if res["status"] == "OK":
            order.status = "CANCELLED"
            order.text = "Cancelled via OrderManager"
            self.database.save_order(order, strategy_execution_id)
            logging.info(f"Orden {order.client_order_id} cancelada correctamente.")
        elif res["status"] == "ERROR":
            logging.error(f"Error al cancelar orden {order.client_order_id}: {res}")
            self.alert(strategy_execution_id)
            self.register_order_as_orphan(order, strategy_execution_id)

    async def cancel_all_orders(self, orders_to_cancel, actual_strategy_execution_id, caller = None):
        logging.info(f"Cancelando todas las órdenes de la ejecución {actual_strategy_execution_id} (caller={caller}).")
        await asyncio.gather(*(self.cancel_order(order, actual_strategy_execution_id) 
                               for order in orders_to_cancel if order != caller))

    async def process_message(self, mensaje: str) -> None:
        data = dacite_from_dict(data_class=OrderMessage, data=json.loads(mensaje))
        order_report = data.orderReport
        logging.debug(f"Procesando OrderReport {order_report.clOrdId}, estado {order_report.status}.")
        actual_strategy_execution_id = self.order2strategy[order_report.clOrdId]
        actual_strategy_execution = self.id2execution[actual_strategy_execution_id]
        execution_orders = actual_strategy_execution.orders
         
        actual_order: PrimaryOrder | None = None
        for order in execution_orders:
            if order.client_order_id == order_report.clOrdId:
                self.update_order_from_report(order, order_report, actual_strategy_execution_id)
                actual_order = order
                break

        if actual_order is None:
            logging.error(f"Orden {order_report.clOrdId} no encontrada en la ejecución {actual_strategy_execution_id}.")
            raise ValueError(f"Orden {order_report.clOrdId} no encontrada en la ejecución {actual_strategy_execution_id}")

        if actual_order.status == "CANCELLED":
            logging.info(f"Orden {actual_order.client_order_id} cancelada, procediendo a cancelar órdenes relacionadas.")
            await self.cancel_all_orders(execution_orders, actual_strategy_execution_id, caller = actual_order)
        else:
            self.action_on_other_orders(actual_order.status)

    def update_order_from_report(self, order: PrimaryOrder, report: OrderReport,
                                 strategy_execution_id: str) -> None:
        logging.info(f"Actualizando orden {order.client_order_id} con estado {report.status}.")
        order.order_id = str(report.orderId)
        order.client_order_id = report.clOrdId
        order.status = report.status
        order.action = report.side
        order.quantity = report.orderQty
        order.price = report.price
        order.cost = report.orderQty * report.price
        order.ticker = str(report.instrumentId)
        order.text = report.text
        self.database.save_order(order, strategy_execution_id)

    def add_execution(self, execution : StrategyExecution) -> None:
        logging.info(f"Agregando ejecución {execution.id}.")
        self.id2execution[execution.id] = execution
        self.database.save_execution(execution)

    def add_order(self, order: PrimaryOrder, strategy_execution_id: str) -> None:
        logging.info(f"Agregando orden {order.client_order_id} a ejecución {strategy_execution_id}.")
        self.database.save_order(order, strategy_execution_id)
        strategy : StrategyExecution = self.id2execution[strategy_execution_id]
        strategy.orders.append(order)
        self.order2strategy[order.client_order_id] = strategy_execution_id
        
    def action_on_other_orders(self, status: str) -> None:
        logging.debug(f"Acción sobre otras órdenes con estado {status}.")
        if status == "PENDING_NEW":
            pass
        elif status == "NEW":
            pass
        elif status == "REJECTED":
            pass
        elif status == "CANCELLED":
            raise ValueError("No se debe recibir un mensaje de orden CANCELLED en esta función.")
        elif status == "FILLED":
            pass
        else:
            logging.error(f"Estado de orden desconocido: {status}")
            raise ValueError(f"Unknown order status: {status}, no action taken.")