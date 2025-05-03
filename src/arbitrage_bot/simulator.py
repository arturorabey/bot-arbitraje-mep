import logging
import threading
import tkinter as tk
import tkinter.ttk as ttk

from src.arbitrage_bot.arbitrage import portfolio, prices
from src.arbitrage_bot.arbitrage.strategies import MepStrategy
from src.arbitrage_bot.interfaces import BrokerInterface
from src.arbitrage_bot.primary import functions as pri
from src.arbitrage_bot.primary import symbols
from src.arbitrage_bot.primary.clients import HTTPClient, WSClient

format = "%(asctime)s: %(message)s"
logging.basicConfig(format=format, level=logging.INFO,
                    datefmt="%H:%M:%S")

root = tk.Tk()

# body = tk.Frame(root, padding=10)
# -------------------------- Start and Stop Buttons -------------------------- #

# Create a frame to hold the buttons
button_frame = tk.Frame(root)
button_frame.pack(fill=tk.BOTH, expand=True)

# Create button "start"
start_button_colors = {
  "bg": "green",
  "text_color": "white",
  "active_bg": "white",
  "active_text_color": "green"
}

start_button = tk.Button(
  button_frame, 
  text="Start", 
  bg=start_button_colors["bg"], 
  fg=start_button_colors["text_color"], 
  activebackground=start_button_colors["active_bg"], 
  activeforeground=start_button_colors["active_text_color"])
start_button.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)

# Create button "stop"
stop_button_colors = {
  "bg": "red",
  "text_color": "white",
  "active_bg": "white",
  "active_text_color": "red"
}
stop_button = tk.Button(
  button_frame, 
  text="Stop", 
  bg=stop_button_colors["bg"], 
  fg=stop_button_colors["text_color"], 
  activebackground=stop_button_colors["active_bg"], 
  activeforeground=stop_button_colors["active_text_color"])
stop_button.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)

# --------------------------- Order registry table --------------------------- #
# A table that has 6 colums: Ticker, Action (Buy/Sell/Hold), Quantity, Price, Total and Position

# Create a frame to hold the table
table_frame = tk.Frame(root)
table_frame.pack(fill=tk.BOTH, expand=True)

# Define columns
columns = ("Ticker", "Action", "Quantity", "Price", "Total", "Position")

# Create the treeview
order_table = ttk.Treeview(table_frame, columns=columns, show="headings")

# Define headings
for col in columns:
  order_table.heading(col, text=col)

# Pack the treeview
order_table.pack(fill=tk.BOTH, expand=True)

# -------------------------------- Fake Broker ------------------------------- #
class FakeBroker(BrokerInterface):
  def __init__(self):
    pass
  def buy(self, ticker: str, quantity: int, price:float):
    values = [ticker,"Buy",quantity,price,price * quantity,0]
    logging.info("On Buy: %s", values)
    order_table.insert("", tk.END, values=values)
  def sell(self, ticker: str, quantity: int, price: float):
    values = [ticker,"Sell",quantity,price,price * quantity,0]
    logging.info("On Sell: %s", values)
    order_table.insert("", tk.END, values=values)

tickers_list = []
with open('./tickers.txt', 'r') as file:
  tickers_list = [line.strip() for line in file.readlines()]

# init prices with tickers
mep_dict = symbols.createCIMepDict(tickers_list)

arbitrage = MepStrategy(
  broker=FakeBroker(),
  tariff=0,
  minimum_earnings=0,
  volume=10,
  mep_dict=mep_dict
)
A = "AL29"
B = "GD29"
T1_ARS = mep_dict.getARS(A)
T1_USD = mep_dict.getUSD(A)

T2_ARS = mep_dict.getARS(B)
T2_USD = mep_dict.getUSD(B)

portfolio = Portfolio()
portfolio.depositARS(pow(10, 7))
portfolio.depositUSD(pow(10, 4))
portfolio.addAssets(T1_ARS, 300)
portfolio.addAssets(T1_USD, 300)
portfolio.addParking(T2_ARS, 300)
portfolio.addParking(T2_USD, 300)
# -------------------------------- init prices ------------------------------- #
http_client = HTTPClient("veta")

list = mep_dict.generateSymbolsList()
prices = pri.bulkPriceRequest(http_client, list)
portfolio.order_book.updateManyPrices(list,prices)
# -------------------- Connection between socket and table ------------------- #

def on_price(price: Price):
  logging.info("On Price: %s", price.id)
  portfolio.order_book.updatePrice(price.id, price)
  arbitrage.run(portfolio, A, B)
  arbitrage.run(portfolio, B, A)
  

logging.info("Starting socket thread")
ws_client = WSClient(
  broker="veta",
  on_price=on_price
  )
ws_client.subscribe_symbols([
  T1_ARS, T1_USD, T2_ARS, T2_USD
])

# Start socket when "start_button" is clicked
def start_socket():
  socket_thread = threading.Thread(target=ws_client.run_forever)
  socket_thread.start()

start_button.config(command=start_socket)
stop_button.config(command=ws_client.stop)

root.mainloop()
logging.info("All done")