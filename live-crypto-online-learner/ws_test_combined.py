import asyncio, json, websockets

async def main():
    uri = "wss://stream.binance.com:9443/stream?streams=btcusdt@kline_5s/btcusdt@bookTicker"
    print("Connecting to", uri)
    async with websockets.connect(uri, ping_interval=20) as ws:
        for i in range(10):
            d = json.loads(await ws.recv())
            p = d.get("data", d)
            e = p.get("e")
            if e == "kline":
                k = p["k"]
                print(i+1, "KLINE", k["i"], "closed=", k["x"], "close=", k["c"])
            elif e == "bookTicker":
                print(i+1, "BOOK", "bid", p["b"], "ask", p["a"])
            else:
                print(i+1, "EVENT", e)

asyncio.run(main())
