from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
import asyncio
import os

from .db import init_db, get_all_products, get_product_by_id, create_product, update_product
from .models import Product
from .schemas import ProductCreate, ProductRead, ProductUpdate
from .cache import CacheManager

app = FastAPI(title="Mini E-commerce Products API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# instantiate cache manager using environment configuration for Redis/Redis Cluster
_redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
_cluster_nodes_env = os.getenv("REDIS_CLUSTER_NODES")  # comma-separated host:port list
_cluster_nodes = None
if _cluster_nodes_env:
    _cluster_nodes = [n.strip() for n in _cluster_nodes_env.split(",") if n.strip()]

cache = CacheManager(redis_url=_redis_url, cluster_nodes=_cluster_nodes)


def product_to_dict(p: Product) -> dict:
    """Convert a SQLModel Product to a plain dict suitable for responses."""
    return {
        "id": p.id,
        "name": p.name,
        "description": p.description,
        "price": p.price,
        "updated_at": p.updated_at,
    }


@app.on_event("startup")
async def startup():
    init_db()
    # start write-back flush loop; flush callback will be defined below
    await cache.start_background_flush(flush_callback=flush_to_db)


async def flush_to_db(product_id: int, data: dict):
    # called by cache write-back flush; persist single product to DB
    # Note: this is synchronous DB call but small; could be run in threadpool if needed.
    existing = get_product_by_id(product_id)
    if existing:
        update_product(product_id, name=data.get("name"), description=data.get("description"), price=data.get("price"))
    else:
        p = Product(name=data.get("name"), description=data.get("description"), price=data.get("price"))
        create_product(p)


@app.get("/products", response_model=List[ProductRead])
async def list_products(cache_strategy: Optional[str] = Query("redis_ttl", description="none|redis_basic|redis_ttl|inmemory_lru")):
    # Try cache first
    cached = await cache.get_products(strategy=cache_strategy)
    if cached is not None:
        return cached
    # load from DB
    products = get_all_products()
    data = [product_to_dict(p) for p in products]
    await cache.set_products(data, strategy=cache_strategy)
    return data


@app.get("/products/{product_id}", response_model=ProductRead)
async def get_product(product_id: int, cache_strategy: Optional[str] = Query("redis_ttl", description="none|redis_basic|redis_ttl|inmemory_lru")):
    cached = await cache.get_product(product_id, strategy=cache_strategy)
    if cached is not None:
        return cached
    p = get_product_by_id(product_id)
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")
    data = product_to_dict(p)
    await cache.set_product(product_id, data, strategy=cache_strategy)
    return data


@app.post("/products", response_model=ProductRead)
async def create_product_endpoint(payload: ProductCreate):
    p = Product(name=payload.name, description=payload.description, price=payload.price)
    created = create_product(p)
    data = product_to_dict(created)
    # update caches
    await cache.invalidate_product(created.id)
    return data


@app.put("/products/{product_id}", response_model=ProductRead)
async def update_product_endpoint(product_id: int, payload: ProductUpdate, write_strategy: Optional[str] = Query("write_through", description="write_through|write_back"), cache_strategy: Optional[str] = Query("redis_ttl")):
    # write_through: persist to DB and update cache
    # write_back: update cache and mark dirty; DB will be flushed in background
    p = get_product_by_id(product_id)
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")
    updated_fields = {k: v for k, v in payload.dict().items() if v is not None}
    if write_strategy == "write_through":
        updated = update_product(product_id, **updated_fields)
        data = product_to_dict(updated)
        await cache.set_product(product_id, data, strategy=cache_strategy, write_back=False)
        return data
    else:
        # write_back: do not write to DB now, update cache and mark dirty
        # build data representation
        new_data = {
            "id": product_id,
            "name": updated_fields.get("name", p.name),
            "description": updated_fields.get("description", p.description),
            "price": updated_fields.get("price", p.price),
        }
        await cache.set_product(product_id, new_data, strategy=cache_strategy, write_back=True)
        return new_data
