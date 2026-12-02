import asyncio
import websockets

async def test():
    try:
        async with websockets.connect("ws://localhost:5000") as ws:
            print("Connected to local agent successfully!")
            await asyncio.sleep(5)

    except Exception as e:
        print("Connection error:", e)

asyncio.run(test())