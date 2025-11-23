"""Main application for micro-machines service"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
import asyncio
import sys
sys.path.append('..')

from database import engine
from routers import machines
from redis_handler import MachinesRedisHandler
from shared.redis_utils import RedisClient
from shared.database_utils import Base

redis_client = RedisClient()

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("[micro-machines] Starting up...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await redis_client.connect()
    redis_handler = MachinesRedisHandler(redis_client, app)
    listener_task = asyncio.create_task(redis_handler.start_listening())
    print("[micro-machines] Service ready on port 8003")
    yield
    print("[micro-machines] Shutting down...")
    listener_task.cancel()
    await redis_client.disconnect()

app = FastAPI(title="Micro-Machines Service", version="1.0.0", lifespan=lifespan)
app.include_router(machines.router)

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "micro-machines"}

@app.get("/")
async def root():
    return {"service": "micro-machines", "version": "1.0.0"}
