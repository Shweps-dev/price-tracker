from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field, HttpUrl


# ─── Auth ────────────────────────────────────────────────────────────────────

class UserRegister(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=8)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    username: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ─── Products ────────────────────────────────────────────────────────────────

class ProductCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    url: str = Field(..., description="URL of the product page to track")
    target_price: Optional[float] = Field(None, gt=0, description="Alert when price drops below this")


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    target_price: Optional[float] = Field(None, gt=0)
    is_active: Optional[bool] = None


class ProductOut(BaseModel):
    id: int
    name: str
    url: str
    target_price: Optional[float]
    is_active: bool
    created_at: datetime
    latest_price: Optional[float] = None

    model_config = {"from_attributes": True}


# ─── Price Records ───────────────────────────────────────────────────────────

class PriceRecordCreate(BaseModel):
    price: float = Field(..., gt=0)
    currency: str = Field(default="USD", max_length=10)


class PriceRecordOut(BaseModel):
    id: int
    product_id: int
    price: float
    currency: str
    recorded_at: datetime

    model_config = {"from_attributes": True}


class PriceStats(BaseModel):
    product_id: int
    product_name: str
    min_price: Optional[float]
    max_price: Optional[float]
    avg_price: Optional[float]
    latest_price: Optional[float]
    total_records: int
    price_drop_percent: Optional[float] = Field(
        None, description="% drop from max to latest price"
    )
