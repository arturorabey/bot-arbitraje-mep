import argparse
import asyncio
import csv
import datetime
import json
import ssl

import websockets
from server_side_functions import broadcast, print_connections

parser = argparse.ArgumentParser()
parser.add_argument('--url', type=str, default='localhost')
parser.add_argument('--port', type=int, default=8767)
parser.add_argument('--csv',type=str, default='ticker_price_example.csv')
parser.add_argument('--delta', type=float, default=0.05)
args = parser.parse_args()

ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ssl_context.load_cert_chain(certfile='cert.pem', keyfile='key.pem')

data = []
connections = []
INITIAL_DATE = None

def load_data(path): # If the amount of data is large, consider using a buffer or a similar approach
    global data 
    global INITIAL_DATE
    with open(path, mode='r') as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            del row['']
            row['datetime'] = datetime.datetime.fromisoformat(row['datetime'])
            data.append(row)
    INITIAL_DATE = data[0]['datetime']
    return data

async def simulate_clock(initial_date, delta_seconds):
    global clock
    clock = initial_date
    delta = datetime.timedelta(seconds=delta_seconds)
    while True:
        clock += delta
        await asyncio.sleep(args.delta)

async def sender():
        i = 0
        while True:
            if i == len(data):
                print('No more data')
                break
            if clock >= data[i]['datetime']:
                data[i]['datetime'] = datetime.datetime.isoformat(data[i]['datetime'])
                await broadcast(json.dumps(data[i]),connections)
                i += 1
            await asyncio.sleep(args.delta)


async def handle_connection(ws, path = None):
    print(f"Client {ws} connected")
    async def receiver():
        async for message in ws:
            pass
    try:
        connections.append(ws)
        await receiver()
    except websockets.exceptions.ConnectionClosed:
        print('Client desconnected')
    finally:
        if ws in connections:
            connections.remove(ws) 

async def main():
    print('Running mock server')
    load_data(args.csv)
    asyncio.create_task(simulate_clock(INITIAL_DATE, args.delta))
    asyncio.create_task(sender())  
    asyncio.create_task(print_connections(connections))
    async with websockets.serve(
        handle_connection,
        args.url, args.port,
        ssl = ssl_context):
        print(f"Safe WebSocket listening in wss://{args.url}:{args.port}")
        await asyncio.Future()
      
if __name__ == "__main__":
    asyncio.run(main())