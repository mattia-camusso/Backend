from fastapi import APIRouter, HTTPException, Depends
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
import sys
import httpx
from datetime import datetime
from schemas import DemandPlan
from services.mrp_engine import MRPEngine
from services.plan_persistence import PlanPersistenceService
sys.path.append('..')
from database import get_db

router = APIRouter()

@router.get("/current", response_model=List[DemandPlan])
async def get_current_plan(db: AsyncSession = Depends(get_db)):
    """
    Retrieves the current saved plan without regenerating
    """
    try:
        persistence = PlanPersistenceService()
        saved_plan = await persistence.get_current_plan(db)
        
        if not saved_plan:
            return []
        
        # Convert saved plan to DemandPlan format
        demand_plans = await persistence.get_plan_as_demand_plans(db, saved_plan)
        return demand_plans
    except Exception as e:
        print(f"Error retrieving current plan: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/generate", response_model=List[DemandPlan])
async def generate_plan(db: AsyncSession = Depends(get_db)):
    """
    Generates a production plan based on current demand, inventory, and BOMs.
    Saves the plan to the database.
    """
    try:
        engine = MRPEngine()
        # Fetch data from other services
        await engine.fetch_data()
        # Run MRP calculation
        plan = engine.run_mrp()
        
        # Save the plan to database
        persistence = PlanPersistenceService()
        await persistence.save_plan(db, plan)
        
        return plan
    except Exception as e:
        print(f"Error generating plan: {e}")
        raise HTTPException(status_code=500, detail=str(e))
