"""Main application for micro-demand service"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
import asyncio
import sys
sys.path.append('..')

from database import engine
from routers import demand
from redis_handler import DemandRedisHandler
from shared.redis_utils import RedisClient
from shared.database_utils import Base

redis_client = RedisClient()

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("[micro-demand] Starting up...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await redis_client.connect()
    redis_handler = DemandRedisHandler(redis_client, app)
    listener_task = asyncio.create_task(redis_handler.start_listening())
    print("[micro-demand] Service ready on port 8004")
    yield
    print("[micro-demand] Shutting down...")
    listener_task.cancel()
    await redis_client.disconnect()

app = FastAPI(title="Micro-Demand Service", version="1.0.0", lifespan=lifespan)
app.include_router(demand.router)

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "micro-demand"}

@app.get("/")
async def root():
    return {"service": "micro-demand", "version": "1.0.0"}
