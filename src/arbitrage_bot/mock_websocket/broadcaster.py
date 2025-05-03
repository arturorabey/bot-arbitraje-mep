import argparse
import asyncio
import csv
import datetime
from functools import partial
import json
import ssl

import websockets
from server_side_functions import broadcast, print_connections
from websocket_client import connect

parser = argparse.ArgumentParser()
parser.add_argument('--server_url', type=str, default='localhost')
parser.add_argument('--server_port', type=int, default=8765)
parser.add_argument('--to_connect_url', type=str, default='localhost')
parser.add_argument('--to_connect_port', type=int, default=8767)

args = parser.parse_args()

ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ssl_context.load_cert_chain(certfile='cert.pem', keyfile='key.pem')

connections = []

async def handle_connection(ws, path = None):
    print(f"Client {ws} connected")
    try:
        connections.append(ws)
        async for msg in ws:
            pass
    except websockets.exceptions.ConnectionClosed:
        print('Client desconnected')
    finally:
        if ws in connections:
            connections.remove(ws) 



async def main():
    asyncio.create_task(print_connections(connections))
    asyncio.create_task(connect(uri = f'wss://{args.to_connect_url}:{args.to_connect_port}', action=partial(broadcast, connections = connections)))
    async with websockets.serve(
        handle_connection,
        args.server_url, args.server_port,
        ssl = ssl_context):
        print(f"Safe WebSocket listening in wss://{args.server_url}:{args.server_port}")
        await asyncio.Future()
      

if __name__ == "__main__":
    asyncio.run(main())