import os
import websockets
import asyncio
# from src.arbitrage_bot.primary.clients import WSMarketDataClient
from dataclasses import dataclass
from dacite import from_dict as dacite_from_dict
import sqlite3

from datetime import datetime

from src.arbitrage_bot.primary.db_init import create_tables
from dotenv import load_dotenv
from src.arbitrage_bot.primary.clients import HTTPClient, WSOrdersClient
from .execution_reports import OrderMessage, OrderReport
import json 
import logging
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
        logging.StreamHandler(sys.stdout)         # prints on the console.
    ]
)

error_handler = logging.FileHandler(errors_logs_filename)
error_handler.setLevel(logging.ERROR) 
error_handler.setFormatter(logging.Formatter(
    '%(asctime)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s'
))

logging.getLogger().addHandler(error_handler) # adds the error handler to the logger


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

@dataclass
class StrategyExecution:
  id: int
  orders: list[PrimaryOrder]

# Maps the strategy execution id with it's instance. 
type StrategyExecutionDict = dict[int, StrategyExecution]

# Maps the order with it's correspondance strategy execution
type OrdersDictionary = dict[str, int]


class DataBase:
    """
    Clase para manejar la base de datos.
    Aquí se implementarán las operaciones CRUD necesarias.
    """
    def __init__(self, db_path="arbitrage.db", in_memory=False):
        if in_memory:
            self.conn = sqlite3.connect(":memory:")
        else:
            # Conectamos primero, aunque no exista
            self.conn = sqlite3.connect(db_path)   
        create_tables(self.conn)
        self.cursor = self.conn.cursor()
    
    def save_execution(self, execution : StrategyExecution):
        self.cursor.execute("""
            INSERT OR REPLACE INTO Execution (execution_id, datetime)
            VALUES (?, datetime('now'))
        """, ( # TODO: Check datetime
            int(execution.id),
        ))
        self.conn.commit()

    def save_order(self, order: PrimaryOrder, strategy_execution_id: int):
        """
        Guarda una orden en la base de datos.
        Sirve para guardar y actualizar por el INSERT OR REPLACE
        Args:
            order (PrimaryOrder): La orden a guardar.
            strategy_execution_id (StrategyExecutionId): El ID de la ejecución de la estrategia.
        PRECONDICIÓN: La base de datos debe estar inicializada y las tablas creadas.
        La ejecución existe.
        """
        
        # Insertar la orden
        self.cursor.execute("""
            INSERT OR REPLACE INTO Orders 
            (order_id, execution_id, ticker, datetime, action, quantity, price, cost)
            VALUES (?, ?, ?, datetime('now'), ?, ?, ?, ?)
        """, ( # TODO: Ver datetime('now')
            int(order.order_id),
            int(strategy_execution_id),
            str(order.ticker),
            str(order.action),
            int(order.quantity),
            float(order.price),
            float(order.cost)
        ))

        # Insertar el estado de la orden
        self.cursor.execute("""
            INSERT OR REPLACE INTO Orders_State (order_id, status, text)
            VALUES (?, ?, ?)
        """, (
            order.order_id,
            order.status,
            order.text
        ))
        
        self.conn.commit()


# Se suscribe mediante WS a las ordenes de una cuenta.
# SE ASUME: Cuando una orden cambia de estado, Primary envía un mensaje con esa info.
class OrderManager:
    """
    Administra las órdenes y su relación con ejecuciones de estrategias.
    Se encarga de recibir mensajes de estado de órdenes, procesarlos y tomar acciones
    como cancelar órdenes, levantar alertas y mantener el registro de las relaciones.
    """
    # TODO: Agregar un logger para registrar eventos importantes.
    # TODO: Agregar acá la base de datos sqlite.
    # TODO: Chupar datos de VETA y correr en remarkets.

    def __init__(self, broker, db_in_memory = False) -> None:
        """
        Inicializa el OrderManager con las estructuras necesarias para mapear órdenes y ejecuciones.
        """
        self.order2strategy: OrdersDictionary = {}
        self.id2execution: StrategyExecutionDict = {}
        self._message_queue = asyncio.Queue()  # Cola asíncrona para mensajes
        self.ws_client = WSOrdersClient(broker) # TODO: 
        self.http_client = HTTPClient(broker) 
        self.database = DataBase(in_memory=db_in_memory)  # Instancia de la base de datos

    async def old_connect_ws(self, ws_url: str):
        """
        Conecta al WebSocket de Primary para recibir actualizaciones de órdenes.
        Procesa cada mensaje recibido llamando a process_message.
        Si ocurre un error al procesar un mensaje, lo imprime y continúa.
        Args:
            ws_url (str): URL del WebSocket de Primary.
        A considerar: Manejar reconexiones en caso de caída del WebSocket:
        Reconección automática con un raise ? y log.
        El tema de la autenticacion 
        """
        async with websockets.connect(ws_url) as websocket:
            print("Conectado al WebSocket de órdenes.") 
            # Lanza el consumidor en segundo plano
            consumer_task = asyncio.create_task(self._consume_messages())
            try:
                while True:
                    mensaje = await websocket.recv()
                    await self._message_queue.put(mensaje)
            except Exception as e:
                print(f"Error en WebSocket: {e}")
            finally:
                consumer_task.cancel()
    
    async def connect_ws(self):
        """
        Conecta al WebSocket de Primary usando WSOrdersClient.
        Lanza el consumer en segundo plano y encola cada mensaje recibido.
        """
        # Lanzamos el consumidor en segundo plano
        consumer_task = asyncio.create_task(self._consume_messages())
        try:
            async for message in self.ws_client.run():
                await self._message_queue.put(message)
        except Exception as e:
            print(f"Error en WebSocket: {e}")
        finally:
            consumer_task.cancel()

    async def _consume_messages(self):
        """
        Toma mensajes de la cola y los procesa en orden de llegada.
        """
        while True:
            # Si la cola esta vacia, espera hasta que haya un mensaje
            mensaje = await self._message_queue.get()
            try:
                await self.process_message(mensaje)
            except Exception as e:
                print(f"Error procesando mensaje: {e}")
            finally:
                self._message_queue.task_done()

    def register_order_as_orphan(self, order: PrimaryOrder, strategy_execution_id):
        """
        Registra órdenes huérfanas (órdenes que quedaron sin ejecución asociada).
        Actualiza el status en Orders_State a "ORPHAN - {old_status}".
        Si no hay status previo, lo registra como "ORPHAN - UNKNOWN".
        PENDING -> ORPHAN - PENDING
        """
        old_status = order.status
        if old_status == "FILLED":
            order.status = f"ORPHAN - {old_status}" # TODO: Check
        else:
            order.status = f"ERROR - {old_status}"
        self.database.save_order(order, strategy_execution_id)

    def alert(self, executionId: int | None = None):
        """
        Lógica para levantar una alerta.
        """
        print("ALERT")
        # TODO: Logica de la alerta misma.

    async def cancel_order(self, order: PrimaryOrder, actual_execution_id):
        """
        Cancela una orden en Primary y persiste la cancelación en la base de datos.

        Args:
            order (PrimaryOrder): La orden a cancelar.
        """
        # --- Aquí iría la lógica HTTP real para cancelar la orden ---
        # Ejemplo (simulado):
        # res = await self.http_client.cancel_order(order.order_id)
        # if res.failed: raise SomeError
        error_http_response = """
            {
              "status":"ERROR",
              "description":"Order user1144733478:api doesn't exist",
              "message":null
            }
            """
        ok_http_response = """
            {
              "status":"OK",
              "order":{
                "clientId":"user14473450286174Cnl5",
                "proprietary":"PBCP"
              }
            }
        """
        # Solo alertamos si la orden ya estaba en estado distinto a "PENDING_NEW" o "NEW"
        print(f'cancelando {order}')
        res = json.loads(self.http_client.cancel_order(order))
        # Actualizamos la orden en memoria
        strategy_execution_id = self.order2strategy[order.order_id]
        if res["status"] == "OK":
            order.status = "CANCELLED"
            order.text = "Cancelled via OrderManager" # TODO: check
            # Persistimos la orden en la base de datos
            self.database.save_order(order, strategy_execution_id)
        if res["status"] == "ERROR":
            self.alert()
            self.register_order_as_orphan(order, strategy_execution_id)


    async def cancel_all_orders(self, orders_to_cancel, actual_strategy_execution_id, caller = None):
        await asyncio.gather(*(self.cancel_order(order, actual_strategy_execution_id) 
                               for order in orders_to_cancel 
                               if order != caller))

    async def process_message(self, mensaje: str):
        """
        Procesa un mensaje recibido desde el WebSocket, actualiza el estado de las órdenes
        y toma las acciones necesarias según el estado recibido.
        Args:
            mensaje (str): Mensaje JSON recibido desde el WebSocket.
        """
        data = dacite_from_dict(data_class=OrderMessage, data=json.loads(mensaje))
        order_report = data.orderReport
        # Me hago de las ordenes relacionadas
        actual_strategy_execution_id = self.order2strategy[order_report.orderId]
        actual_strategy_execution = self.id2execution[actual_strategy_execution_id]
        execution_orders = actual_strategy_execution.orders
         
        actual_order: PrimaryOrder | None = None
        for order in execution_orders:
            if order.order_id == order_report.orderId:
                # Actualizo el estado de la orden en memoria y en la base de datos
                self.update_order_from_report(order, order_report, actual_strategy_execution_id)
                actual_order = order
                break
        if actual_order is None:
            # Si no se encuentra la orden, podemos loguear y salir
            raise ValueError(f"Orden {order_report.orderId} no encontrada en la ejecución {actual_strategy_execution_id}")

        if actual_order.status == "CANCELLED": # type: ignore
            await self.cancel_all_orders(execution_orders, actual_strategy_execution_id, caller = actual_order)
        else:
            self.action_on_other_orders(actual_order.status) # type: ignore

    def update_order_from_report(self, order: PrimaryOrder, report: OrderReport,
                                 strategy_execution_id: int) -> None:
        """
        Actualiza un PrimaryOrder en base a la información de un OrderReport.
        Modifica el objeto existente (mutación) y persiste los cambios en la base de datos.

        Args:
            order (PrimaryOrder): La orden a actualizar.
            report (OrderReport): El report recibido del mercado/OMS.
            db (DataBase): Instancia de la base de datos para persistir cambios.
            strategy_execution_id (StrategyExecutionId): ID de la ejecución de la estrategia.
        """
        # --- Actualización en memoria ---
        order.order_id = str(report.orderId)
        order.client_order_id = report.clOrdId
        order.status = report.status
        order.action = report.side
        order.quantity = report.orderQty
        order.price = report.price
        order.cost = report.orderQty * report.price
        order.ticker = str(report.instrumentId)
        order.text = report.text

        # --- Persistir en base de datos ---
        self.database.save_order(order, strategy_execution_id)

    def add_execution(self, execution : StrategyExecution):
        self.id2execution[execution.id] = execution
        self.database.save_execution(execution)


    def add_order(self, order: PrimaryOrder, strategy_execution_id: int):
        """ 
        Relaciona una orden con la ejecución de una estrategia.
        Args:
            order (PrimaryOrder): La orden a relacionar.
            strategy_execution_id (StrategyExecutionId): El ID de la ejecución de la estrategia.
        """ 
        # TODO: No puede psara que desde websocket llege una orden con 
        # un orderId que no está en order2strategy
        self.database.save_order(order, strategy_execution_id)
        strategy : StrategyExecution = self.id2execution[strategy_execution_id]
        strategy.orders.append(order)
        self.order2strategy[order.order_id] = strategy_execution_id
        
    def action_on_other_orders(self, status: str): # TODO: Agreagr logica para guardas los estados nuevos en la base de datos
        """
        Ejecuta la acción correspondiente según el estado recibido de una orden,
        excepto para el estado CANCELLED, que debe ser manejado aparte.
        Args:
            status (str): Estado de la orden recibido.
        Raises:
            ValueError: Si se recibe un estado CANCELLED o uno desconocido.
        
        De mínima, un log.
        """
        if status == "PENDING_NEW":
            pass
        elif status == "NEW":
            # self.action_new()
            pass
        elif status == "REJECTED":
            # self.action_executed()
            pass
        elif status == "CANCELLED":
            # ESTO NO TIENE QUE PASAR -> Preventiva
            # Si pasa quizás hay una condición de carrera o un error en la lógica.
            raise ValueError("No se debe recibir un mensaje de orden CANCELLED en esta función.")
        elif status == "FILLED":
            # self.action_filled()
            pass
        else:
            raise ValueError(f"Unknown order status: {status}, no action taken.")
