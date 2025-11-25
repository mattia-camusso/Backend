from fastapi import APIRouter, HTTPException, Depends
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
import sys
import httpx
from datetime import datetime, timedelta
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

@router.get("/machine-usage")
async def get_machine_usage(db: AsyncSession = Depends(get_db)):
    """
    Calculates machine usage based on the current plan.
    Returns a list of daily usage stats per machine.
    """
    try:
        persistence = PlanPersistenceService()
        saved_plan = await persistence.get_current_plan(db)
        
        if not saved_plan:
            return []
            
        # Fetch machines to get capacity/working hours
        async with httpx.AsyncClient() as client:
            r_mach = await client.get("http://localhost:8003/machines/")
            if r_mach.status_code != 200:
                raise HTTPException(status_code=500, detail="Failed to fetch machines")
            machines = {m['id']: m for m in r_mach.json()}
            
        # Calculate usage
        # Structure: { date_str: { machine_id: { usage_hours: float, capacity_hours: float, machine_name: str } } }
        usage_map = {}
        
        # We need to look at production orders
        # Note: SavedProductionOrder doesn't have a direct "daily breakdown" stored, 
        # but we have start_date, end_date, and duration.
        # For simplicity in this version, we will assume the load is spread evenly or just count it on the days it touches.
        # A better approach for the graph:
        # Iterate through each day from plan start to end.
        # For each day, sum up hours of active orders for each machine.
        
        # 1. Get all orders
        orders = saved_plan.production_orders
        
        if not orders:
            return []
            
        # 2. Determine date range
        start_dates = [o.start_date for o in orders]
        end_dates = [o.end_date for o in orders]
        if not start_dates:
            return []
            
        min_date = min(start_dates).date()
        max_date = max(end_dates).date()
        
        # 3. Iterate days
        current_date = min_date
        usage_data = []
        
        while current_date <= max_date:
            date_str = current_date.strftime("%Y-%m-%d")
            
            # Initialize for all machines (so we have 0s where no usage)
            for m_id, machine in machines.items():
                usage_data.append({
                    "date": date_str,
                    "machine_id": m_id,
                    "machine_name": machine['name'],
                    "machine_class": machine.get('machine_class', 'Uncategorized'),
                    "usage_hours": 0.0,
                    "capacity_hours": machine.get('working_hours', 10.0),
                    "utilization_percent": 0.0
                })
            
            # Add usage from orders
            for order in orders:
                if not order.required_machine_id:
                    continue
                    
                # Check if order is active on this day
                # Simple logic: If order overlaps with this day.
                # Refinement: How many hours of this order fall on this day?
            current_date += timedelta(days=1)

        # Aggregate usage by (machine_id, date)
        # We need to simulate the SAME greedy allocation the MRP uses
        for order in saved_plan.production_orders:
            if order.required_machine_id is None:
                continue
                
            # Calculate total hours for this order
            total_hours = (order.end_date - order.start_date).total_seconds() / 3600
            
            # Get machine working hours (default 10)
            machine_capacity = 10.0
            for m in machines.values():
                if m['id'] == order.required_machine_id:
                    machine_capacity = m.get('working_hours', 10.0)
                    break
            
            # GREEDY ALLOCATION: Fill available capacity day by day
            remaining_hours = total_hours
            current_date = order.start_date.date()
            end_date = order.end_date.date()
            
            # Track daily allocation for this specific order (not strictly needed for final output, but good for debugging)
            daily_allocations = {}
            
            while remaining_hours > 0.001 and current_date <= end_date:
                date_str = current_date.strftime("%Y-%m-%d")
                
                # Find existing usage for this machine/date
                existing_usage = 0.0
                for entry in usage_data:
                    if entry['date'] == date_str and entry['machine_id'] == order.required_machine_id:
                        existing_usage = entry['usage_hours']
                        break
                
                # Calculate available capacity
                available = machine_capacity - existing_usage
                
                if available > 0.001:
                    # Allocate as much as possible
                    hours_to_allocate = min(remaining_hours, available)
                    daily_allocations[date_str] = hours_to_allocate
                    remaining_hours -= hours_to_allocate
                    
                    # Update the usage entry
                    for entry in usage_data:
                        if entry['date'] == date_str and entry['machine_id'] == order.required_machine_id:
                            entry['usage_hours'] += hours_to_allocate
                            break
                
                current_date += timedelta(days=1)
            
        # Calculate percentages
        for entry in usage_data:
            if entry['capacity_hours'] > 0:
                entry['utilization_percent'] = round((entry['usage_hours'] / entry['capacity_hours']) * 100, 1)
            else:
                entry['utilization_percent'] = 0
                
        return usage_data
        
    except Exception as e:
        print(f"Error calculating machine usage: {e}")
        raise HTTPException(status_code=500, detail=str(e))
