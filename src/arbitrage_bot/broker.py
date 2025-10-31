import asyncio
import logging
import queue
import sys
from datetime import datetime
from typing import AsyncGenerator, Optional, TypedDict

from src.arbitrage_bot.primary.order_mannager import OrderManager
# from src.arbitrage_bot.interfaces import BrokerInterface
from src.arbitrage_bot.primary.symbols import *
from src.arbitrage_bot.primary.clients import HTTPClient
from src.arbitrage_bot.primary.order_mannager import PrimaryOrder

class OrderRow(TypedDict):
  ticker: str
  action: str
  quantity: int
  price: float
  cost: float

type OrdersList = list[OrderRow]

type PrimaryOrderId = str
class MoneyAvailable(TypedDict):
  ars: float
  usd_d: float

type Positions = dict[BymaTicker, int]

class Broker:
  def __init__(self, provider :str, account: str):
    self.orders_list: OrdersList = []
    # The use of queue.Queue is because the "run" method in a "Strategy" class
    # is executed in a separate thread, via "loop.run_executor" in
    # "price_handler".
    self._order_queue: queue.Queue[OrdersList] = queue.Queue()
    self.stream = True
    self.order_manager = OrderManager(provider) 
    self.http_client = HTTPClient(provider)
    self.account = account  
    self.sym = SymbolsMannager(provider)

  def set_orders_storage(self,storage):
    self.orders_storage = storage

  def get_money_available(self) -> Optional[MoneyAvailable]:

    res = self.http_client.account_report(self.account)

    # print(res["status"])
    if res["status"] == "ERROR":
      logging.error(f"Error requesting money available:\n{res["description"]}\n{res["message"]}") 
      return

    reports = res["accountData"]["detailedAccountReports"]

    available_ars = 0
    available_usdd = 0
    for rep in reports:
      available_cash = reports[rep]["availableToOperate"]["cash"]["detailedCash"]
      available_ars += available_cash["ARS"]
      available_usdd += available_cash["USD D"]
    
    return MoneyAvailable(ars = available_ars, usd_d = available_usdd)

  def get_position(self) -> Positions:
    #FIXME: Mannage error in this line...
    res = self.http_client.positions("CUENTA_VETA")

    positions = {}
    for pos in res["positions"]:
      ref = (pos["instrument"]["symbolReference"])
      positions[ref] = int(pos["buySize"])
    
    return positions

  def buy(self, ticker: str, quantity: int, price:float, execution_id: int): # type: ignore # TODO: Ver market id
    values: OrderRow = {
      "ticker": ticker,
      "action": "Buy",
      "quantity": quantity,
      "price": price,
      "cost": price * quantity
      }
    logging.info("On Buy: %s", values)
    self.orders_list.append(values)
    self._order_queue.put(self.orders_list.copy())
    response = None
    primary_symbol = self.sym.getCI(ticker)
    try:
      response= self.http_client.buy(
        market_id="ROFX",
        #TODO: Replace "ticker" by "prymary_symbol"
        ticker=primary_symbol,
        price=price,
        quantity=quantity,
        account=self.account
      ) # Trabar la ejecución hasta que se reciba el id de la orden.
      # Ok esto que arme mandalo ->>>
      # <---- Ok lo recibi y lo arme´, este es tu primary_order_id
      print(response)
      order:PrimaryOrder = PrimaryOrder('0',
                                        client_order_id=response['order']['clientId'],
                                        status=response['status'],
                                        action=values["action"],
                                        quantity=values['quantity'],
                                        price=values['price'],
                                        cost=values['cost'],
                                        ticker=values['ticker'],
                                        text='Order created from Broker',
                                        datetime=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
      self.order_manager.add_order(order, execution_id) 
    except Exception as e:
      logging.error(f"Error saving new order\nResponse: {response}\n{e}", exc_info=sys.exc_info())

  def sell(self, ticker: str, quantity: int, price: float, execution_id: int): # type: ignore
    values: OrderRow = {
      "ticker":ticker,
      "action": "Sell",
      "quantity": quantity,
      "price": price,
      "cost": price * quantity
      }
    logging.info("On Sell: %s", values)
    self.orders_list.append(values)
    self._order_queue.put(self.orders_list.copy())
    primary_symbol = self.sym.getCI(ticker)
    try:
      response = self.http_client.sell(
      market_id="ROFX",
      #TODO: Replace "ticker" by "prymary_symbol"
      ticker=primary_symbol,
      price=price,
      quantity=quantity,
      account=self.account
  )
      order:PrimaryOrder = PrimaryOrder('0',
                                        client_order_id=response['order']['clientId'],
                                        status=response['status'],
                                        action=values["action"],
                                        quantity=values['quantity'],
                                        price=values['price'],
                                        cost=values['cost'],
                                        ticker=values['ticker'],
                                        text='Order created from Broker',
                                        datetime=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                                        )
      self.order_manager.add_order(order, execution_id) 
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
      # Get the orders list from the queue
      try:
        orders =  await loop.run_in_executor(None, self._order_queue.get_nowait) 
        yield orders
      except queue.Empty:
        # logging.error("Order queue is empty, unable to retrieve orders.")
        yield [] # Returns an empty order list

  def stop(self):
    self.stream = False
    logging.info("Orders stream stopped")