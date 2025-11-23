from fastapi import APIRouter, HTTPException, Depends
from typing import List
import sys
import httpx
from datetime import datetime
from schemas import DemandPlan
from services.mrp_engine import MRPEngine

router = APIRouter()

@router.post("/generate", response_model=List[DemandPlan])
async def generate_plan():
    """
    Generates a production plan based on current demand, inventory, and BOMs.
    """
    try:
        engine = MRPEngine()
        # Fetch data from other services
        await engine.fetch_data()
        # Run MRP calculation
        plan = engine.run_mrp()
        return plan
    except Exception as e:
        print(f"Error generating plan: {e}")
        raise HTTPException(status_code=500, detail=str(e))
