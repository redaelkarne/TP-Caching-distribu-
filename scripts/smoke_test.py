"""Simple smoke tests to validate caching behaviors.

Run after starting the app and Redis.

python scripts/smoke_test.py
"""
import asyncio
import httpx
import time

BASE = "http://127.0.0.1:8000"

async def main():
    async with httpx.AsyncClient(base_url=BASE) as client:
        # ensure products exist
        r = await client.get("/products?cache_strategy=none")
        print("Products count (no cache):", r.status_code, len(r.json()))

        # pick a product id
        pid = r.json()[0]["id"] if r.json() else 1

        # 1) Test redis_ttl caching: first request should populate cache
        start = time.perf_counter()
        r1 = await client.get(f"/products/{pid}?cache_strategy=redis_ttl")
        t1 = time.perf_counter() - start
        print("First GET (redis_ttl):", r1.status_code, f"{t1:.4f}s")

        start = time.perf_counter()
        r2 = await client.get(f"/products/{pid}?cache_strategy=redis_ttl")
        t2 = time.perf_counter() - start
        print("Second GET (should be cached):", r2.status_code, f"{t2:.4f}s")

        # 2) Test write-through: update and check DB immediately
        payload = {"price": 123.45}
        r = await client.put(f"/products/{pid}?write_strategy=write_through&cache_strategy=redis_ttl", json=payload)
        print("PUT write_through:", r.status_code, r.json())
        # bypass cache to check DB value
        rdb = await client.get(f"/products/{pid}?cache_strategy=none")
        print("DB check after write_through:", rdb.json())

        # 3) Test write-back: update and check DB eventually
        payload2 = {"price": 9.99}
        r = await client.put(f"/products/{pid}?write_strategy=write_back&cache_strategy=redis_ttl", json=payload2)
        print("PUT write_back:", r.status_code, r.json())
        # immediate DB bypass should show old value
        rdb2 = await client.get(f"/products/{pid}?cache_strategy=none")
        print("DB immediately after write_back (stale expected):", rdb2.json())
        print("Waiting 6s for flush...")
        await asyncio.sleep(6)
        rdb3 = await client.get(f"/products/{pid}?cache_strategy=none")
        print("DB after flush:", rdb3.json())

if __name__ == "__main__":
    asyncio.run(main())
