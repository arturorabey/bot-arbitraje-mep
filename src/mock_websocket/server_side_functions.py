import asyncio
import json


async def broadcast(message, connections, sender = None) :
    if connections:
        try:
            await asyncio.gather(*(client.send(json.dumps(message)) for client in connections if sender != client))
        except Exception as e:
            print(e)
        
async def print_connections(connections):
    while True:
        print('Connections:', [f"ID: {id(ws)}, Address: {ws.remote_address}" for ws in connections])
        await asyncio.sleep(3)