"""Main application for micro-products service"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
import asyncio
import sys
sys.path.append('..')

from database import engine
from models import Product, BillOfMaterial, BillOfOperation
from routers import products, bom, bop
from redis_handler import ProductsRedisHandler
from shared.redis_utils import RedisClient
from shared.database_utils import Base


redis_client = RedisClient()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan event handler"""
    print("[micro-products] Starting up...")
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    await redis_client.connect()
    
    redis_handler = ProductsRedisHandler(redis_client, app)
    listener_task = asyncio.create_task(redis_handler.start_listening())
    
    print("[micro-products] Service ready on port 8002")
    
    yield
    
    print("[micro-products] Shutting down...")
    listener_task.cancel()
    await redis_client.disconnect()


app = FastAPI(
    title="Micro-Products Service",
    description="Product management microservice",
    version="1.0.0",
    lifespan=lifespan
)

app.include_router(products.router)
app.include_router(bom.router)
app.include_router(bop.router)


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "micro-products"}


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "micro-products",
        "version": "1.0.0",
        "endpoints": {
            "/products": "Product management endpoints",
            "/health": "Health check"
        }
    }
