import json
import requests as req
import websocket
from libs.ArbitrageStrategy import Price
from libs.primary.client import APIClient

# connect to websocket wss://api.remarkets.primary.com.ar with the following headers
# x-auth-token: ~example~
def on_message(ws: websocket.WebSocket, message):
  print("\n### message ###")
  # transform messsage string to JSON, if possible
  data = None
  try:
    data = json.loads(message)
  except json.JSONDecodeError:
    print("Received non-JSON message")

  Bid = data["marketData"]["BI"][0]["price"]
  Ask = data["marketData"]["OF"][0]["price"]

  price = Price(Bid, Ask)
  print(price)

def on_error(ws: websocket.WebSocket, error):
  print(error)

def on_close(ws: websocket.WebSocket):
  print("### closed ###")

# def on_open(ws):
#   print("### opened ###")

def send_message(ws: websocket.WebSocket):
  message = {
    "type": "smd",
    "level": 1,
    "entries": ["OF", "BI"],
    "products": [
      {"symbol": "MERV - XMEV - AL30 - 24hs", "marketId": "ROFX"},
      {"symbol": "MERV - XMEV - AL30D - 24hs", "marketId": "ROFX"}
    ],
    "depth": 2
  }
  ws.send(json.dumps(message))


if __name__ == "__main__":
  client = APIClient("veta")
  websocket.enableTrace(True)
  ws = websocket.WebSocketApp(
    url=client.ws_url,
    header={
      "X-Auth-Token": client.token
    },
    on_message=on_message,
    on_error=on_error,
    on_close=on_close,
    on_open = send_message
  )
  ws.run_forever()

  # Call the send_message function after the connection is opened