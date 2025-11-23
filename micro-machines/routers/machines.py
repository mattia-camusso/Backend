"""Machine management router"""
from typing import Annotated, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import sys
sys.path.append('..')

from database import get_db
from models import Machine as MachineModel
from schemas import Machine, MachineCreate, MachineUpdate

router = APIRouter(prefix="/machines", tags=["machines"])

@router.post("/", response_model=Machine, status_code=status.HTTP_201_CREATED)
async def create_machine(machine: MachineCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    # Check if machine with same name exists
    result = await db.execute(select(MachineModel).filter(MachineModel.name == machine.name))
    if result.scalars().first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Machine with this name already exists")

    new_machine = MachineModel(**machine.model_dump())
    db.add(new_machine)
    await db.commit()
    await db.refresh(new_machine)
    return new_machine

@router.get("/{machine_id}", response_model=Machine)
async def get_machine(machine_id: int, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(MachineModel).filter(MachineModel.id == machine_id))
    machine = result.scalars().first()
    if not machine:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Machine not found")
    return machine

@router.get("/", response_model=List[Machine])
async def list_machines(db: Annotated[AsyncSession, Depends(get_db)], skip: int = 0, limit: int = 100):
    result = await db.execute(select(MachineModel).offset(skip).limit(limit))
    return result.scalars().all()

@router.put("/{machine_id}", response_model=Machine)
async def update_machine(machine_id: int, machine_update: MachineUpdate, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(MachineModel).filter(MachineModel.id == machine_id))
    machine = result.scalars().first()
    if not machine:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Machine not found")
    
    # Check if name is being updated and if it already exists
    if machine_update.name and machine_update.name != machine.name:
        result = await db.execute(select(MachineModel).filter(MachineModel.name == machine_update.name))
        if result.scalars().first():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Machine with this name already exists")

    update_data = machine_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(machine, field, value)
    await db.commit()
    await db.refresh(machine)
    return machine

@router.delete("/{machine_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_machine(machine_id: int, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(MachineModel).filter(MachineModel.id == machine_id))
    machine = result.scalars().first()
    if not machine:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Machine not found")
    await db.delete(machine)
    await db.commit()
