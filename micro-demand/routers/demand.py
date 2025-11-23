"""Demand management router"""
from typing import Annotated, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import sys
sys.path.append('..')

from database import get_db
from models import Demand as DemandModel
from schemas import Demand, DemandCreate, DemandUpdate

router = APIRouter(prefix="/demand", tags=["demand"])

@router.post("/", response_model=Demand, status_code=status.HTTP_201_CREATED)
async def create_demand(demand: DemandCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    new_demand = DemandModel(**demand.model_dump())
    db.add(new_demand)
    await db.commit()
    await db.refresh(new_demand)
    return new_demand

@router.get("/{demand_id}", response_model=Demand)
async def get_demand(demand_id: int, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(DemandModel).filter(DemandModel.id == demand_id))
    demand = result.scalars().first()
    if not demand:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demand not found")
    return demand

@router.get("/", response_model=List[Demand])
async def list_demands(db: Annotated[AsyncSession, Depends(get_db)], skip: int = 0, limit: int = 100):
    result = await db.execute(select(DemandModel).offset(skip).limit(limit))
    return result.scalars().all()

@router.put("/{demand_id}", response_model=Demand)
async def update_demand(demand_id: int, demand_update: DemandUpdate, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(DemandModel).filter(DemandModel.id == demand_id))
    demand = result.scalars().first()
    if not demand:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demand not found")
    update_data = demand_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(demand, field, value)
    await db.commit()
    await db.refresh(demand)
    return demand

@router.delete("/{demand_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_demand(demand_id: int, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(DemandModel).filter(DemandModel.id == demand_id))
    demand = result.scalars().first()
    if not demand:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demand not found")
    await db.delete(demand)
    await db.commit()
