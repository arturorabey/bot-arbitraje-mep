import websockets
import asyncio
import queue
# from src.arbitrage_bot.primary.clients import WSMarketDataClient
from dataclasses import dataclass
from enum import Enum
from dacite import from_dict as dacite_from_dict

from src.arbitrage_bot.primary.clients import HTTPClient, WSOrdersClient
from .execution_reports import OrderMessage, OrderReport
import json 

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

# Maps the strategy execution id with it's instance. 
type StrategyExecutionDict = dict[StrategyExecutionId, StrategyExecution]

# Maps the order with it's correspondance strategy execution
type OrdersDictionary = dict[PrimaryOrderId, StrategyExecutionId]


class DataBase:
    """
    Clase para manejar la base de datos.
    Aquí se implementarán las operaciones CRUD necesarias.
    """
    def __init__(self):
        self.data = []
    
    def save_order(self, order: PrimaryOrder, strategy_execution_id: StrategyExecutionId):
        """
        Guarda una orden en la base de datos.
        Args:
            order (PrimaryOrder): La orden a guardar.
            strategy_execution_id (StrategyExecutionId): El ID de la ejecución de la estrategia.
        """
        self.data.append({
            "order": order,
            "strategy_execution_id": strategy_execution_id
        })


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

    def __init__(self, broker) -> None:
        """
        Inicializa el OrderManager con las estructuras necesarias para mapear órdenes y ejecuciones.
        """
        self.order2strategy: OrdersDictionary = {}
        self.id2execution: StrategyExecutionDict = {}
        self._message_queue = asyncio.Queue()  # Cola asíncrona para mensajes
        self.ws_client = WSOrdersClient(broker) # TODO: 
        self.http_client = HTTPClient(broker) 
        self.database = DataBase()  # Instancia de la base de datos

    async def connect_ws(self, ws_url: str):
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
    
    async def todo_connect_ws(self, ws_url: str):
        self.ws_client.run()

    async def _consume_messages(self):
        """
        Toma mensajes de la cola y los procesa en orden de llegada.
        """
        while True:
            # Si la cola esta vacia, espera hasta que haya un mensaje
            mensaje = await self._message_queue.get()
            try:
                self.process_message(mensaje)
            except Exception as e:
                print(f"Error procesando mensaje: {e}")
            finally:
                self._message_queue.task_done()

    def order_executed(self, order: PrimaryOrder) -> bool:
        """
        Determina si una orden fue ejecutada.
        Por defecto devuelve False, debe ser implementado según la lógica de negocio.
        Args:
            order (PrimaryOrder): La orden a verificar.
        Returns:
            bool: True si fue ejecutada, False si no.
        """

        return order.status in ["FILLED"]

    def register_orphans(self):
        """
        Registra órdenes huérfanas (órdenes que quedaron sin ejecución asociada).
        Implementar según la lógica de negocio.
        Pone el status de la orden como "HUERFANA" en la base de datos sql.
        Dependencia: implementar la base de datos.
        """
        pass

    def cancelable(order: PrimaryOrder) -> bool: # TODO: test
        """
        Determina si una orden es cancelable.
        Args:
            order (PrimaryOrder): La orden a verificar.
        Returns:
            bool: True si es cancelable, False si no.
        """
        return order.status in ["PENDING_NEW", "NEW"]

    def kill_execution(self, executionId: StrategyExecutionId): #TODO: test
        """
        Mata una ejecución de estrategia, cancelando todas sus órdenes.
        Args:
            executionId (StrategyExecutionId): ID de la ejecución a matar.
        Raises:
        """
        if executionId in self.id2execution:
            execution = self.id2execution[executionId]
            for order in execution.orders:
                if cancelable(order):
                    self.cancel_order(order)
            del self.id2execution[executionId]

    def alert(self, executionId: StrategyExecutionId = None):
        """
        Lógica para levantar una alerta.
        """
        print("ALERT")
        # TODO: Logica de la alerta misma.
        # -> log.Error
        # -> raise ExcetionAlgo
        # -> Cualquier cosa que 
        self.register_orphans()
        self.kill_execution(executionId)

    def cancel_order(self, order: PrimaryOrder):
        """
        Cancela una orden en Primary. 
        Aquí debería implementarse la lógica HTTP real para cancelar la orden.
        Args:
            order (PrimaryOrder): La orden a cancelar.
        Esta función tiene que ser asíncrona? 
        E iterarse con un gather para cancelar varias órdenes a la vez?
        """
        # TOOD: Implentar mensaje HTTP a Primary para cancelar la orden.
        self.http_client.cancel_order(order.order_id)

        
        order.status = "CANCELLED" # Chequear si esto ya repercute en order2strategy

    def action_on_other_orders(self, status: str):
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

    def process_message(self, mensaje: str):
        """
        Procesa un mensaje recibido desde el WebSocket, actualiza el estado de las órdenes
        y toma las acciones necesarias según el estado recibido.
        Args:
            mensaje (str): Mensaje JSON recibido desde el WebSocket.
        """
        data = dacite_from_dict(data_class=OrderMessage, data=json.loads(mensaje))
        order_report = data.orderReport

        new_order_status = PrimaryOrderStatus(
            order_id=order_report.orderId,
            client_order_id=order_report.clOrdId,
            status=order_report.status,
            text=order_report.text
        )

        # Me hago de las ordenes relacionadas
        actual_strategy_execution_id = self.order2strategy[new_order_status.order_id]
        actual_strategy_execution = self.id2execution[actual_strategy_execution_id]
        execution_orders = actual_strategy_execution.orders

        for order in execution_orders:
            if order.order_id == new_order_status.order_id:
                # Actualizo el estado de la orden
                order.status = new_order_status.status
                order.text = new_order_status.text
                # TODO: Algo más puede cambiar? quantity, price, etc??
                break

        if new_order_status.status == "CANCELLED":
            # Veo si levantar la alerta
            for order in execution_orders:
                if self.order_executed(order) and order.order_id != new_order_status.order_id: 
                    self.alert()
                    break

            # Que pasa si alguna orden cambia de new a filled acá en el medio?
            # Qué pasa si quiero cancelar una orden que ya fue ejecutada?
            # En el mejor de los casos, Primary devuelve un mensaje de eror y la identidaicación
            # No queda de este lado. Eso eliminaría el for de arriba.
            # Si primary no te avisa, quedan los dos fors.

            # Acá estamos seguros que no hubo alerta -> Todas son new o pending_new 
            # Hay que cancelar el resto.
            for order in execution_orders:
                self.cancel_order(order)
        else:
            self.action_on_other_orders(new_order_status.status)

    def add_order(self, order: PrimaryOrder, strategy_execution_id: StrategyExecutionId):
        """ 
        Relaciona una orden con la ejecución de una estrategia.
        Args:
            order (PrimaryOrder): La orden a relacionar.
            strategy_execution_id (StrategyExecutionId): El ID de la ejecución de la estrategia.
        """ 
        # TODO: No puede psara que desde websocket llege una orden con 
        # un orderId que no está en order2strategy
        self.save_to_db(order, strategy_execution_id)
        self.order2strategy[order.order_id] = strategy_execution_id

    def save_to_db(self, order: PrimaryOrder, strategy_execution_id: StrategyExecutionId):
        """
        Guarda la orden en la base de datos.
        Args:
            order (PrimaryOrder): La orden a guardar.
            strategy_execution_id (StrategyExecutionId): El ID de la ejecución de la estrategia.
        """
        self.database.save_order(order, strategy_execution_id)