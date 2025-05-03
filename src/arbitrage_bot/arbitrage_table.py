import tkinter as tk
import tkinter.ttk as ttk


def arbitrageTable(root: tk.Tk | tk.Toplevel):

  # ------------------------------ Arbitrage Table ----------------------------- #
  columns = ("Ticker","Bid","Ask")
  arbitrage_table = ttk.Treeview(root, columns=columns, show="headings")
  arbitrage_table.grid(row=0, column=0, )
  for c in columns:
    arbitrage_table.heading(c, text=c)
    arbitrage_table.column(c, minwidth=0, stretch=tk.NO)

  # ------------------------------- Order Table ------------------------------ #

def orderTable(root: tk.Tk):
  # Define columns
  columns = ("Ticker", "Action", "Quantity", "Price", "Total", "Position")

  # Create the treeview
  order_table = ttk.Treeview(root, columns=columns, show="headings")
  for name in columns:
    order_table.heading(name, text=name)
    # order_table.column(name)

  order_table.grid(row=0, column=1)
  

if __name__ == "__main__":
  root = tk.Tk()
  arbitrageWindow = tk.Toplevel(root)
  arbitrageWindow.title("Arbitrage Window")
  arbitrageTable(arbitrageWindow)
  arbitrageWindow.transient()

  orderTable(root)

  root.mainloop()