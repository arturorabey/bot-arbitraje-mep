import tkinter as tk
import tkinter.ttk as ttk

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
# Sample data
sample_data = [
  ("AAPL", "Buy", 10, 150.00, 1500.00, "Open"),
  ("GOOGL", "Sell", 5, 2800.00, 14000.00, "Closed"),
  ("MSFT", "Hold", 20, 300.00, 6000.00, "Open"),
  ("TSLA", "Buy", 3, 700.00, 2100.00, "Open"),
  ("AMZN", "Sell", 2, 3500.00, 7000.00, "Closed")
]

# Insert sample data into the table
for row in sample_data:
  order_table.insert("", tk.END, values=row)

root.mainloop()