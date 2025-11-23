from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import planner
import asyncio
import sys
sys.path.append('..')
from shared.database_utils import create_database_engine, Base
from shared.redis_utils import RedisClient
from redis_handler import PlannerRedisHandler

redis_client = RedisClient()
engine = create_database_engine()

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("[micro-planner] Starting up...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    await redis_client.connect()
    
    redis_handler = PlannerRedisHandler(redis_client, app)
    listener_task = asyncio.create_task(redis_handler.start_listening())
    
    print("[micro-planner] Service ready on port 8005")
    
    yield
    
    print("[micro-planner] Shutting down...")
    listener_task.cancel()
    await redis_client.disconnect()

app = FastAPI(title="Micro-Planner", lifespan=lifespan)

app.include_router(planner.router, prefix="/planner", tags=["planner"])

@app.get("/health")
def health_check():
    return {"status": "healthy"}
