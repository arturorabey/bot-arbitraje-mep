import asyncio


# class OrdersListener():
#   def __init__(self):
#     self._message_queue = asyncio.Queue()  
#     self.ws_client = WSOrdersClient(broker) 
#     self.http_client = HTTPClient(broker) 
#     self.database = DataBase(in_memory=db_in_memory)  
#     self.proprietary = 'proprietary'

#   async def connect_ws(self):
#     consumer_task = asyncio.create_task(self._consume_messages())
#     try:
#         async for message in self.ws_client.run():
#             await self._message_queue.put(message)
#     except Exception as e:
#         logging.error(f"Error en WebSocket: {e}", exc_info=True)
#     finally:
#         consumer_task.cancel()

#   async def _consume_messages(self):
#       while True:
#           mensaje = await self._message_queue.get()
#           try:
#               logging.debug(f"Procesando mensaje recibido: {mensaje}")
#               await self.process_message(mensaje)
#           except Exception as e:
#               logging.error(f"Error procesando mensaje: {e}", exc_info=True)
#           finally:
#               self._message_queue.task_done()