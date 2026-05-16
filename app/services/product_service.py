from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.redis import cache_delete_pattern, cache_get, cache_set
from app.models.models import PriceRecord, Product
from app.schemas.schemas import (
    PriceRecordCreate,
    PriceStats,
    ProductCreate,
    ProductUpdate,
)


class ProductService:
    def __init__(self, db: AsyncSession):
        self.db = db

    # ── Cache helpers ──────────────────────────────────────────────────────

    @staticmethod
    def _product_cache_key(product_id: int) -> str:
        return f"product:{product_id}:latest_price"

    @staticmethod
    def _stats_cache_key(product_id: int) -> str:
        return f"product:{product_id}:stats"

    # ── Products ───────────────────────────────────────────────────────────

    async def get_user_products(self, user_id: int) -> List[Product]:
        result = await self.db.execute(
            select(Product)
            .where(Product.user_id == user_id)
            .order_by(Product.created_at.desc())
        )
        products = result.scalars().all()

        # Enrich with cached latest prices (no DB hit)
        for product in products:
            cached = await cache_get(self._product_cache_key(product.id))
            if cached is not None:
                product.latest_price = cached  # type: ignore[attr-defined]
        return list(products)

    async def get_product(self, product_id: int, user_id: int) -> Optional[Product]:
        result = await self.db.execute(
            select(Product).where(
                Product.id == product_id,
                Product.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def create_product(self, user_id: int, data: ProductCreate) -> Product:
        product = Product(user_id=user_id, **data.model_dump())
        self.db.add(product)
        await self.db.flush()
        await self.db.refresh(product)
        return product

    async def update_product(
        self, product_id: int, user_id: int, data: ProductUpdate
    ) -> Optional[Product]:
        product = await self.get_product(product_id, user_id)
        if not product:
            return None
        for field, value in data.model_dump(exclude_none=True).items():
            setattr(product, field, value)
        await self.db.flush()
        await self.db.refresh(product)
        return product

    async def delete_product(self, product_id: int, user_id: int) -> bool:
        product = await self.get_product(product_id, user_id)
        if not product:
            return False
        await self.db.delete(product)
        await cache_delete_pattern(f"product:{product_id}:*")
        return True

    # ── Price Records ──────────────────────────────────────────────────────

    async def add_price_record(
        self, product_id: int, user_id: int, data: PriceRecordCreate
    ) -> Optional[PriceRecord]:
        """Add a price snapshot and update Redis cache."""
        product = await self.get_product(product_id, user_id)
        if not product:
            return None

        record = PriceRecord(product_id=product_id, **data.model_dump())
        self.db.add(record)
        await self.db.flush()
        await self.db.refresh(record)

        # Update caches
        await cache_set(self._product_cache_key(product_id), data.price)
        await cache_delete_pattern(self._stats_cache_key(product_id))

        return record

    async def get_price_history(
        self, product_id: int, user_id: int, limit: int = 100
    ) -> List[PriceRecord]:
        """Return price history — served from DB (too large for Redis)."""
        product = await self.get_product(product_id, user_id)
        if not product:
            return []

        result = await self.db.execute(
            select(PriceRecord)
            .where(PriceRecord.product_id == product_id)
            .order_by(PriceRecord.recorded_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_price_stats(self, product_id: int, user_id: int) -> Optional[PriceStats]:
        """
        Aggregate stats with Redis caching.
        Cache hit → instant response. Cache miss → DB aggregation + store.
        """
        product = await self.get_product(product_id, user_id)
        if not product:
            return None

        cache_key = self._stats_cache_key(product_id)
        cached = await cache_get(cache_key)
        if cached:
            return PriceStats(**cached)

        # DB aggregation
        agg = await self.db.execute(
            select(
                func.min(PriceRecord.price).label("min_price"),
                func.max(PriceRecord.price).label("max_price"),
                func.avg(PriceRecord.price).label("avg_price"),
                func.count(PriceRecord.id).label("total"),
            ).where(PriceRecord.product_id == product_id)
        )
        row = agg.one()

        latest_result = await self.db.execute(
            select(PriceRecord.price)
            .where(PriceRecord.product_id == product_id)
            .order_by(PriceRecord.recorded_at.desc())
            .limit(1)
        )
        latest_price = latest_result.scalar_one_or_none()

        drop_percent = None
        if row.max_price and latest_price and row.max_price > 0:
            drop_percent = round((row.max_price - latest_price) / row.max_price * 100, 2)

        stats = PriceStats(
            product_id=product_id,
            product_name=product.name,
            min_price=row.min_price,
            max_price=row.max_price,
            avg_price=round(row.avg_price, 2) if row.avg_price else None,
            latest_price=latest_price,
            total_records=row.total,
            price_drop_percent=drop_percent,
        )

        # Cache the aggregated result
        await cache_set(cache_key, stats.model_dump())
        return stats
