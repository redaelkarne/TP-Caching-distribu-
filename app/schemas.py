from pydantic import BaseModel
import pydantic as _pydantic

# Determine pydantic major version and set ORM loading config accordingly.
_pv = tuple(int(x) for x in getattr(_pydantic, "__version__", "0").split(".") if x.isdigit())

from typing import Optional
from datetime import datetime

class ProductCreate(BaseModel):
    name: str
    description: Optional[str] = None
    price: float

class ProductRead(ProductCreate):
    id: int
    updated_at: datetime

# Configure ORM attribute loading for Pydantic compatibility
# assign attributes onto the class after definition so it works with any pydantic version
if _pv and _pv[0] >= 2:
    # Pydantic v2
    ProductRead.model_config = {"from_attributes": True}
else:
    # Pydantic v1
    ProductRead.Config = type("Config", (), {"orm_mode": True})

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
