from typing import Annotated, List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime

from database import get_db
from models import Number, User
from schemas import NumberResponse
from auth import get_current_user

router = APIRouter(prefix="/numbers", tags=["numbers"])

@router.get("/history", response_model=List[NumberResponse])
async def get_number_history(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Get the current user's number generation history"""
    result = await db.execute(
        select(Number)
        .filter(Number.user_id == current_user.id)
        .order_by(Number.timestamp.desc())
        .limit(5)
    )
    numbers = result.scalars().all()
    
    # Convert datetime to string for response
    return [
        NumberResponse(
            id=num.id,
            number=num.number,
            user_id=num.user_id,
            timestamp=num.timestamp.isoformat()
        )
        for num in numbers
    ]

@router.get("/distribution")
async def get_number_distribution(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Get the distribution of numbers grouped by ranges"""
    result = await db.execute(
        select(Number)
        .filter(Number.user_id == current_user.id)
    )
    numbers = result.scalars().all()
    
    # Define ranges
    ranges = [
        {"name": "0-10", "min": 0, "max": 10, "count": 0},
        {"name": "11-20", "min": 11, "max": 20, "count": 0},
        {"name": "21-30", "min": 21, "max": 30, "count": 0},
        {"name": "31-40", "min": 31, "max": 40, "count": 0},
        {"name": "41-50", "min": 41, "max": 50, "count": 0},
        {"name": "51-60", "min": 51, "max": 60, "count": 0},
        {"name": "61-70", "min": 61, "max": 70, "count": 0},
        {"name": "71-80", "min": 71, "max": 80, "count": 0},
        {"name": "81-90", "min": 81, "max": 90, "count": 0},
        {"name": "91-100", "min": 91, "max": 100, "count": 0},
    ]
    
    # Count numbers in each range
    for num in numbers:
        value = num.number
        for r in ranges:
            if r["min"] <= value <= r["max"]:
                r["count"] += 1
                break
    
    return ranges

