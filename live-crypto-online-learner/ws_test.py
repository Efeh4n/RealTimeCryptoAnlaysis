import asyncio, json, websockets

async def main():
    uri = "wss://stream.binance.com:9443/ws/btcusdt@kline_5s"
    print("Connecting to", uri)
    async with websockets.connect(uri, ping_interval=20) as ws:
        for i in range(5):
            data = json.loads(await ws.recv())
            e = data.get("e")
            if e == "kline":
                k = data["k"]
                print(i+1, e, k["i"], "closed=", k["x"], "close=", k["c"])
            else:
                print(i+1, e)

asyncio.run(main())
