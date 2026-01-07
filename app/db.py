from sqlmodel import SQLModel, create_engine, Session, select
from typing import List, Optional
from .models import Product
import sqlalchemy

# Use MySQL with PyMySQL driver. Update with provided credentials (user=root, password=1971)
# Database will be created if it doesn't exist.
DB_USER = "root"
DB_PASSWORD = "1971"
DB_HOST = "127.0.0.1"
DB_PORT = 3306
DB_NAME = "products_db"

_engine: Optional[sqlalchemy.engine.Engine] = None

def _server_engine():
    # engine connected to server (no specific database) to create DB if needed
    url = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/"
    return create_engine(url, echo=False)

def init_db():
    global _engine
    # ensure DB exists
    se = _server_engine()
    with se.connect() as conn:
        conn.execute(sqlalchemy.text(f"CREATE DATABASE IF NOT EXISTS {DB_NAME} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"))
        conn.commit()
    # connect to the specific database
    DATABASE_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"
    _engine = create_engine(DATABASE_URL, echo=False)
    SQLModel.metadata.create_all(_engine)

def get_session() -> Session:
    if _engine is None:
        raise RuntimeError("Engine not initialized. Call init_db() first.")
    return Session(_engine)

def get_all_products() -> List[Product]:
    with get_session() as session:
        return session.exec(select(Product)).all()

def get_product_by_id(product_id: int) -> Optional[Product]:
    with get_session() as session:
        return session.get(Product, product_id)

def create_product(product: Product) -> Product:
    with get_session() as session:
        session.add(product)
        session.commit()
        session.refresh(product)
        return product

def update_product(product_id: int, **data) -> Optional[Product]:
    with get_session() as session:
        p = session.get(Product, product_id)
        if not p:
            return None
        for k, v in data.items():
            setattr(p, k, v)
        session.add(p)
        session.commit()
        session.refresh(p)
        return p
