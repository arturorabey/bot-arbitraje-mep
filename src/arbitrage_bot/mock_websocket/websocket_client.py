import asyncio
import json
import ssl

import websockets

async def async_print(msg : str):
    print(msg) 

# TODO: En la primera conección, al servidor hay que mandarle un mensaje con la
# suscripción a los símbolos requeridos.
# Un ejemplo de esto está en WSClient.run()
async def connect(uri :str  = 'wss://localhost:8765', ssl_context = ssl._create_unverified_context(), action = async_print):# type: ignore
    print(f'Trying to connect to {uri}')
    try:
        async with websockets.connect(uri, ssl=ssl_context) as ws:
            print('Connected succesfully')
            # Esta acción no podría resolverse con un async for?
            # ver WSClient.run() cómo ejemplo
            while True:
                res = await ws.recv()
                if res:
                    try:
                        await action(json.loads(res))
                    except Exception as e:
                        print(e)
    except Exception as e:
        print(f'Unexcepcted error: {e}')
    
async def run():
    
    await connect()
if __name__ == "__main__":
    asyncio.run(run())