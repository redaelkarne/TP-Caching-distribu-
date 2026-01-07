"""Simple benchmark tool to compare strategies.

Usage example:
    python scripts/bench.py --strategy redis_ttl --concurrency 50 --requests 500
"""
import argparse
import asyncio
import time
import statistics

import httpx

async def worker(client, url, results):
    start = time.perf_counter()
    r = await client.get(url)
    elapsed = time.perf_counter() - start
    results.append((r.status_code, elapsed, r.text[:50]))

async def run_bench(base_url, endpoint, concurrency, total_requests):
    results = []
    sem = asyncio.Semaphore(concurrency)

    async with httpx.AsyncClient(base_url=base_url, timeout=30.0) as client:
        async def task(i):
            async with sem:
                await worker(client, endpoint, results)

        await asyncio.gather(*[task(i) for i in range(total_requests)])

    times = [r[1] for r in results if r[0] == 200]
    print(f"Requests: {len(results)}, OK: {sum(1 for r in results if r[0]==200)}")
    if times:
        print(f"Min: {min(times):.4f}s, Avg: {statistics.mean(times):.4f}s, P95: {statistics.quantiles(times, n=100)[94]:.4f}s")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--strategy", default="redis_ttl")
    parser.add_argument("--concurrency", type=int, default=20)
    parser.add_argument("--requests", type=int, default=200)
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    parser.add_argument("--endpoint", default="/products?cache_strategy={}")
    args = parser.parse_args()
    endpoint = args.endpoint.format(args.strategy)
    asyncio.run(run_bench(args.base, endpoint, args.concurrency, args.requests))

if __name__ == "__main__":
    main()
