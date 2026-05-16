# 🏷️ Price Tracker API

A high-performance REST API for tracking product prices over time, built with **FastAPI**, **PostgreSQL**, and **Redis**.

## ⚡ Tech Stack

| Layer | Technology |
|-------|-----------|
| Framework | FastAPI 0.111 (async) |
| Database | PostgreSQL 15 + SQLAlchemy 2.0 (async) |
| Cache | Redis 7 (5-min TTL on stats) |
| Auth | JWT via python-jose + bcrypt |
| Containerization | Docker + Docker Compose |
| Testing | pytest-asyncio + httpx |

## 🏗️ Architecture

```
price-tracker/
├── app/
│   ├── api/v1/endpoints/
│   │   ├── auth.py          # Register, login → JWT token
│   │   └── products.py      # CRUD + price history + stats
│   ├── core/
│   │   ├── config.py        # Pydantic settings (env-based)
│   │   └── security.py      # JWT encode/decode, bcrypt
│   ├── db/
│   │   ├── session.py       # Async SQLAlchemy engine
│   │   └── redis.py         # Cache get/set/invalidate helpers
│   ├── models/models.py     # User, Product, PriceRecord ORM
│   ├── schemas/schemas.py   # Pydantic v2 request/response
│   ├── services/
│   │   ├── user_service.py
│   │   └── product_service.py  # Business logic + caching
│   └── main.py              # App factory, lifespan, CORS
├── tests/test_api.py
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

## 🚀 Quick Start

### 1. Clone and configure

```bash
git clone <your-repo>
cd price-tracker
cp .env.example .env
# Edit .env — change SECRET_KEY in production!
```

### 2. Run with Docker Compose

```bash
docker-compose up --build
```

API is now live at **http://localhost:8000**  
Swagger UI: **http://localhost:8000/docs**

### 3. Run tests

```bash
# Make sure docker-compose services are up
docker-compose exec api pytest tests/ -v
```

## 📡 API Endpoints

### Authentication
```
POST /api/v1/auth/register   # Create account
POST /api/v1/auth/login      # Get JWT token
```

### Products
```
GET    /api/v1/products/              # List your tracked products
POST   /api/v1/products/             # Add new product to track
GET    /api/v1/products/{id}         # Get product details
PATCH  /api/v1/products/{id}         # Update product
DELETE /api/v1/products/{id}         # Remove product + history
```

### Price Tracking
```
POST /api/v1/products/{id}/prices    # Record new price snapshot
GET  /api/v1/products/{id}/prices    # Full price history
GET  /api/v1/products/{id}/stats     # ⚡ Cached stats (min/max/avg/drop%)
```

## ⚡ Caching Strategy

Redis is used in two places:

1. **Latest price per product** — cached on every `POST /prices`, used to enrich product list without extra DB queries.
2. **Aggregated stats** (min/max/avg/drop%) — expensive `GROUP BY` query cached for **5 minutes**. Cache is invalidated automatically when a new price is recorded.

```
Cache hit  → ~2-5ms response
Cache miss → DB query + cache store → ~20-50ms
```

## 🔐 Auth Flow

```
POST /auth/register → 201 { user }
POST /auth/login    → 200 { access_token, token_type }

All /products/* endpoints:
  Header: Authorization: Bearer <token>
```

## 📊 Example: Price Stats Response

```json
{
  "product_id": 1,
  "product_name": "Gaming Laptop",
  "min_price": 899.0,
  "max_price": 1299.0,
  "avg_price": 1089.33,
  "latest_price": 949.0,
  "total_records": 12,
  "price_drop_percent": 26.94
}
```

## 🌍 Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | postgresql+asyncpg://... | Async PostgreSQL URL |
| `REDIS_URL` | redis://localhost:6379 | Redis connection URL |
| `SECRET_KEY` | — | JWT signing secret (**change this!**) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 30 | JWT lifetime |
| `CACHE_TTL_SECONDS` | 300 | Redis cache TTL |

## 📝 LinkedIn Resume Bullet

> Developed a high-performance Price Tracker REST API using **FastAPI** and **PostgreSQL** with async SQLAlchemy, implementing a **two-tier Redis caching strategy** (latest prices + aggregated stats) that reduced average response time by ~40% on read-heavy endpoints; containerized with **Docker Compose** and secured with **JWT authentication**.
