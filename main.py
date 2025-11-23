from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
import random
from contextlib import asynccontextmanager
from typing import Annotated
from sqlalchemy.ext.asyncio import AsyncSession

from database import engine, Base, get_db
import database
from routers import auth, users, numbers
import models
import auth as auth_module

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables on startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield

app = FastAPI(title="Random Number Generator API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(numbers.router)


@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Random Number Generator API",
        "endpoints": {
            "/random": "Get a random number",
            "/random/{min}/{max}": "Get a random number in range"
        }
    }


@app.get("/random")
async def get_random_number(
    current_user: Annotated[models.User, Depends(auth_module.get_current_user)],
    db: Annotated[AsyncSession, Depends(database.get_db)]
):
    """Generate a random number between 0 and 100 and save to database"""
    random_num = random.randint(0, 100)
    
    # Save to database
    db_number = models.Number(number=random_num, user_id=current_user.id)
    db.add(db_number)
    await db.commit()
    await db.refresh(db_number)
    
    return {
        "random_number": random_num
    }


@app.get("/random/{min}/{max}")
async def get_random_number_in_range(min: int, max: int):
    """Generate a random number within a specified range"""
    if min >= max:
        return {
            "error": "Minimum value must be less than maximum value"
        }
    
    return {
        "random_number": random.randint(min, max),
        "range": {"min": min, "max": max}
    }
