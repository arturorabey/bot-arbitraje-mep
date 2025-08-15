import websockets
import asyncio
import queue
# from src.arbitrage_bot.primary.clients import WSMarketDataClient
from dataclasses import dataclass
from enum import Enum
from dacite import from_dict as dacite_from_dict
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

# Maps the strategy execution id with it's instance. No sirve para nada
type StrategyExecutionDict = dict[StrategyExecutionId, StrategyExecution]

# Maps the order with it's correspondance strategy execution
type OrdersDictionary = dict[PrimaryOrderId, StrategyExecutionId]

# Se suscribe mediante WS a las ordenes de una cuenta.
# SE ASUME: Cuando una orden cambia de estado, Primary envía un mensaje con esa info.
class OrderManager:
    """
    Administra las órdenes y su relación con ejecuciones de estrategias.
    Se encarga de recibir mensajes de estado de órdenes, procesarlos y tomar acciones
    como cancelar órdenes, levantar alertas y mantener el registro de las relaciones.
    """

    def __init__(self) -> None:
        """
        Inicializa el OrderManager con las estructuras necesarias para mapear órdenes y ejecuciones.
        """
        __order_qeue = queue.Queue()  # Acá van cayendo los mensajes de Primary
        self.order2strategy: OrdersDictionary = {}
        self.id2execution: StrategyExecutionDict = {}
        # self.connect_ws() 

    async def connect_ws(self, ws_url: str):
        """
        Conecta al WebSocket de Primary para recibir actualizaciones de órdenes.
        Procesa cada mensaje recibido llamando a process_message.
        Si ocurre un error al procesar un mensaje, lo imprime y continúa.
        Args:
            ws_url (str): URL del WebSocket de Primary.
        """
        async with websockets.connect(ws_url) as websocket:
            print("Conectado al WebSocket de órdenes.") 
            while True:
                mensaje = await websocket.recv()
                try:
                    self.process_message(mensaje)
                except Exception as e:
                    print(f"Error procesando mensaje: {e}")

    def order_executed(self, order: PrimaryOrder) -> bool:
        """
        Determina si una orden fue ejecutada.
        Por defecto devuelve False, debe ser implementado según la lógica de negocio.
        Args:
            order (PrimaryOrder): La orden a verificar.
        Returns:
            bool: True si fue ejecutada, False si no.
        """
        return False

    def register_orphans(self):
        """
        Registra órdenes huérfanas (órdenes que quedaron sin ejecución asociada).
        Implementar según la lógica de negocio.
        """
        pass

    def alert(self):
        """
        Lógica para levantar una alerta cuando ocurre una condición crítica,
        como la cancelación de una orden ejecutada.
        """
        print("ALERT")
        self.register_orphans()

    def cancel_order(self, order: PrimaryOrder):
        """
        Cancela una orden en Primary. 
        Aquí debería implementarse la lógica HTTP real para cancelar la orden.
        Args:
            order (PrimaryOrder): La orden a cancelar.
        """
        order.status = "CANCELLED"

    def action_on_other_orders(self, status: str):
        """
        Ejecuta la acción correspondiente según el estado recibido de una orden,
        excepto para el estado CANCELLED, que debe ser manejado aparte.
        Args:
            status (str): Estado de la orden recibido.
        Raises:
            ValueError: Si se recibe un estado CANCELLED o uno desconocido.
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
            # ESTO NO TIENE QUE PASAR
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

        if new_order_status.status == "CANCELLED":
            # Me hago de las ordenes relacionadas
            actual_strategy_execution_id = self.order2strategy[new_order_status.order_id]
            actual_strategy_execution = self.id2execution[actual_strategy_execution_id]
            execution_orders = actual_strategy_execution.orders

            # Veo si levantar la alerta de cancelación
            for order in execution_orders:
                if self.order_executed(order):
                    self.alert()
                    break

            # Acá estamos seguros que no hubo alerta. Hay que cancelar el resto.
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
        self.order2strategy[order.order_id] = strategy_execution_id

