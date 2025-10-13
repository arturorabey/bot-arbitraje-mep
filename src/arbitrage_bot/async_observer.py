import asyncio
from typing import Optional

class NewDataObserver[T]:
  def __init__(self):
    self.event = asyncio.Event()
    self.last_data: Optional[T] = None
    self.run_generator = True
  def notify(self, data:T):
    if (self.run_generator == False):
      return
    self.last_data = data
    self.event.set()

  async def data_generator(self):
    while self.run_generator:
      await self.event.wait()
      if self.last_data != None and self.event.is_set():
        yield self.last_data
      self.event.clear()
  
  async def wait(self):
    #TODO: this is overly complex, I could do it simpler.
    while self.run_generator:
      await self.event.wait()
      if self.last_data != None and self.event.is_set():
        return self.last_data
      self.event.clear()
  
  def stop_generator(self):
    self.run_generator = False
  
  def start_generator(self):
    self.run_generator = True