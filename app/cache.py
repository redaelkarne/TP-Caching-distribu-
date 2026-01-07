import asyncio
import json
from typing import Any, Callable, Dict, Optional, List
import time

import redis.asyncio as aioredis
from redis.asyncio.cluster import RedisCluster
from cachetools import LRUCache

DEFAULT_TTL = 30  # seconds for TTL experiments

class CacheManager:
    def __init__(self, redis_url: str = "redis://localhost:6379/0", lru_size: int = 100, cluster_nodes: Optional[List[str]] = None):
        """
        Cache manager supporting either a single Redis node (via `redis_url`) or a Redis Cluster.

        - To use a cluster, pass `cluster_nodes` as a list of strings like ["127.0.0.1:7000", "127.0.0.1:7001"].
        - Otherwise `redis_url` will be used to connect to a single instance.
        """
        if cluster_nodes:
            # build startup nodes for RedisCluster
            startup_nodes = []
            for n in cluster_nodes:
                host, port = n.split(":")
                startup_nodes.append({"host": host, "port": int(port)})
            # decode_responses=True to keep behaviour similar to from_url
            self.redis = RedisCluster(startup_nodes=startup_nodes, decode_responses=True)
        else:
            self.redis = aioredis.from_url(redis_url, encoding="utf-8", decode_responses=True)
        self.lru = LRUCache(maxsize=lru_size)
        self.write_back_dirty: Dict[int, Dict] = {}
        self._write_back_lock = asyncio.Lock()
        self._write_back_task: Optional[asyncio.Task] = None

    async def start_background_flush(self, flush_callback: Callable[[int, dict], Any], interval: int = 5):
        # flush_callback(product_id, data) should persist data to DB
        if self._write_back_task:
            return

        async def _loop():
            while True:
                await asyncio.sleep(interval)
                await self.flush_dirty(flush_callback)

        self._write_back_task = asyncio.create_task(_loop())

    async def flush_dirty(self, flush_callback: Callable[[int, dict], Any]):
        async with self._write_back_lock:
            items = list(self.write_back_dirty.items())
            self.write_back_dirty.clear()
        for pid, data in items:
            try:
                await flush_callback(pid, data)
            except Exception:
                # on failure re-queue
                self.write_back_dirty[pid] = data

    # products list cache
    async def get_products(self, strategy: str = "redis_ttl"):
        key = "products:all"
        if strategy == "none":
            return None
        if strategy.startswith("inmemory"):
            v = self.lru.get(key)
            return json.loads(v) if v else None

        # redis strategies
        v = await self.redis.get(key)
        return json.loads(v) if v else None

    async def set_products(self, data, strategy: str = "redis_ttl"):
        key = "products:all"
        if strategy == "none":
            return
        blob = json.dumps(data, default=str)
        if strategy.startswith("inmemory"):
            self.lru[key] = blob
            return
        if strategy == "redis_ttl":
            await self.redis.set(key, blob, ex=DEFAULT_TTL)
        else:
            await self.redis.set(key, blob)

    # single product
    async def get_product(self, product_id: int, strategy: str = "redis_ttl"):
        key = f"product:{product_id}"
        if strategy == "none":
            return None
        if strategy.startswith("inmemory"):
            v = self.lru.get(key)
            return json.loads(v) if v else None
        v = await self.redis.get(key)
        return json.loads(v) if v else None

    async def set_product(self, product_id: int, data: dict, strategy: str = "redis_ttl", write_back: bool = False):
        key = f"product:{product_id}"
        blob = json.dumps(data, default=str)
        if strategy == "none":
            return
        if strategy.startswith("inmemory"):
            self.lru[key] = blob
            if write_back:
                self.write_back_dirty[product_id] = data
            return
        if write_back:
            # store in redis without writing to DB, mark dirty in local structure too
            await self.redis.set(key, blob)
            async with self._write_back_lock:
                self.write_back_dirty[product_id] = data
            return
        # write-through or regular set
        await self.redis.set(key, blob, ex=(DEFAULT_TTL if "ttl" in strategy else None))

    async def invalidate_product(self, product_id: int):
        key = f"product:{product_id}"
        try:
            del self.lru[key]
        except Exception:
            pass
        await self.redis.delete(key)
