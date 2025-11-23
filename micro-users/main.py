"""Main application for micro-users service"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
import asyncio
import sys
sys.path.append('..')

from database import engine
from models import User
from routers import users
from redis_handler import UsersRedisHandler
from shared.redis_utils import RedisClient
from shared.database_utils import Base


# Redis client
redis_client = RedisClient()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan event handler"""
    # Startup
    print("[micro-users] Starting up...")
    
    # Create database tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Connect to Redis
    await redis_client.connect()
    
    # Start Redis listener in background
    redis_handler = UsersRedisHandler(redis_client, app)
    listener_task = asyncio.create_task(redis_handler.start_listening())
    
    print("[micro-users] Service ready on port 8001")
    
    yield
    
    # Shutdown
    print("[micro-users] Shutting down...")
    listener_task.cancel()
    await redis_client.disconnect()


app = FastAPI(
    title="Micro-Users Service",
    description="User management microservice",
    version="1.0.0",
    lifespan=lifespan
)

# Include routers
app.include_router(users.router)


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "micro-users"}


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "micro-users",
        "version": "1.0.0",
        "endpoints": {
            "/users": "User management endpoints",
            "/health": "Health check"
        }
    }
