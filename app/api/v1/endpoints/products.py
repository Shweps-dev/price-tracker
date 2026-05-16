from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user_id
from app.db.session import get_db
from app.schemas.schemas import (
    PriceRecordCreate,
    PriceRecordOut,
    PriceStats,
    ProductCreate,
    ProductOut,
    ProductUpdate,
)
from app.services.product_service import ProductService

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("/", response_model=List[ProductOut])
async def list_products(
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    """List all tracked products for the current user."""
    service = ProductService(db)
    return await service.get_user_products(user_id)


@router.post("/", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
async def create_product(
    data: ProductCreate,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    """Add a new product to track."""
    service = ProductService(db)
    return await service.create_product(user_id, data)


@router.get("/{product_id}", response_model=ProductOut)
async def get_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    """Get a single product by ID."""
    service = ProductService(db)
    product = await service.get_product(product_id, user_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@router.patch("/{product_id}", response_model=ProductOut)
async def update_product(
    product_id: int,
    data: ProductUpdate,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    """Update product name, target price, or active status."""
    service = ProductService(db)
    product = await service.update_product(product_id, user_id, data)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    """Delete a tracked product and all its price history."""
    service = ProductService(db)
    if not await service.delete_product(product_id, user_id):
        raise HTTPException(status_code=404, detail="Product not found")


# ── Price Records ─────────────────────────────────────────────────────────────

@router.post("/{product_id}/prices", response_model=PriceRecordOut, status_code=status.HTTP_201_CREATED)
async def add_price(
    product_id: int,
    data: PriceRecordCreate,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    """
    Record a new price snapshot for a product.
    Automatically updates the Redis cache.
    """
    service = ProductService(db)
    record = await service.add_price_record(product_id, user_id, data)
    if not record:
        raise HTTPException(status_code=404, detail="Product not found")
    return record


@router.get("/{product_id}/prices", response_model=List[PriceRecordOut])
async def get_price_history(
    product_id: int,
    limit: int = Query(default=100, le=500),
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    """Get price history for a product (most recent first)."""
    service = ProductService(db)
    records = await service.get_price_history(product_id, user_id, limit)
    if records is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return records


@router.get("/{product_id}/stats", response_model=PriceStats)
async def get_price_stats(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    """
    Get aggregated price statistics: min, max, avg, latest price, drop %.
    Results are cached in Redis for 5 minutes.
    """
    service = ProductService(db)
    stats = await service.get_price_stats(product_id, user_id)
    if not stats:
        raise HTTPException(status_code=404, detail="Product not found")
    return stats
