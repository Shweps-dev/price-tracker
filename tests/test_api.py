"""
Integration tests for Price Tracker API.
Run with: pytest tests/ -v
Requires running PostgreSQL and Redis (use docker-compose up db redis first).
"""
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

from app.main import app


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac


@pytest.mark.asyncio
async def test_health(client: AsyncClient):
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_register_and_login(client: AsyncClient):
    # Register
    r = await client.post("/api/v1/auth/register", json={
        "email": "test@example.com",
        "username": "testuser",
        "password": "securepass123",
    })
    assert r.status_code == 201
    assert r.json()["email"] == "test@example.com"

    # Login
    r = await client.post("/api/v1/auth/login", data={
        "username": "test@example.com",
        "password": "securepass123",
    })
    assert r.status_code == 200
    assert "access_token" in r.json()


@pytest.mark.asyncio
async def test_product_crud(client: AsyncClient):
    # Register + login
    await client.post("/api/v1/auth/register", json={
        "email": "user2@example.com",
        "username": "user2",
        "password": "securepass123",
    })
    login = await client.post("/api/v1/auth/login", data={
        "username": "user2@example.com",
        "password": "securepass123",
    })
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create product
    r = await client.post("/api/v1/products/", json={
        "name": "Test Laptop",
        "url": "https://example.com/laptop",
        "target_price": 999.99,
    }, headers=headers)
    assert r.status_code == 201
    product_id = r.json()["id"]

    # Add price records
    for price in [1200.0, 1100.0, 999.0]:
        r = await client.post(f"/api/v1/products/{product_id}/prices", json={
            "price": price, "currency": "USD"
        }, headers=headers)
        assert r.status_code == 201

    # Get stats (DB query)
    r = await client.get(f"/api/v1/products/{product_id}/stats", headers=headers)
    assert r.status_code == 200
    stats = r.json()
    assert stats["min_price"] == 999.0
    assert stats["max_price"] == 1200.0
    assert stats["total_records"] == 3

    # Get stats again (Redis cache hit)
    r2 = await client.get(f"/api/v1/products/{product_id}/stats", headers=headers)
    assert r2.status_code == 200
    assert r2.json() == stats  # Same data from cache

    # Delete
    r = await client.delete(f"/api/v1/products/{product_id}", headers=headers)
    assert r.status_code == 204
