"""Router for Bill of Operations"""
from typing import Annotated, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import json

import sys
sys.path.append('..')
from database import get_db
from models import BillOfOperation as BOPModel, Product as ProductModel
from schemas import BOP, BOPCreate, BOPUpdate, BOPWithMachine
from shared.redis_utils import RedisClient, serialize_request

router = APIRouter(prefix="/bop", tags=["bop"])
redis_client = RedisClient()


@router.get("/products/{product_id}/bop", response_model=List[BOPWithMachine])
async def get_product_bop(
    product_id: int,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Get all BOP entries for a product with machine details"""
    # Check if product exists
    result = await db.execute(
        select(ProductModel).filter(ProductModel.id == product_id)
    )
    product = result.scalars().first()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    # Get BOP entries
    result = await db.execute(
        select(BOPModel).filter(BOPModel.product_id == product_id)
    )
    bop_entries = result.scalars().all()
    
    # Enrich with machine details from micro-machines service
    enriched_entries = []
    for bop in bop_entries:
        bop_dict = {
            "id": bop.id,
            "product_id": bop.product_id,
            "machine_id": bop.machine_id,
            "operation_time": bop.operation_time,
            "machine": None
        }
        
        # Fetch machine details via Redis
        try:
            # Ensure connection is open (though publish_request uses self.client which must be connected)
            if not redis_client.client:
                await redis_client.connect()
                
            request_data = serialize_request(
                method="GET",
                path=f"/machines/{bop.machine_id}",
                headers={},
                body=None
            )
            
            # Use the helper method which handles request_id and subscription
            response = await redis_client.publish_request(
                channel="micro-machines",
                request_data=request_data,
                timeout=5
            )
            
            if response and response.get('status_code') == 200:
                bop_dict["machine"] = response.get('body')
                
        except Exception as e:
            print(f"Failed to fetch machine {bop.machine_id}: {e}")
        
        enriched_entries.append(bop_dict)
    
    return enriched_entries


@router.post("/products/{product_id}/bop", response_model=BOP, status_code=status.HTTP_201_CREATED)
async def create_bop_entry(
    product_id: int,
    bop: BOPCreate,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Add a machine operation to a product's BOP"""
    # Check product exists and is manufactured
    result = await db.execute(
        select(ProductModel).filter(ProductModel.id == product_id)
    )
    product = result.scalars().first()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    if product.type != "manufactured":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only manufactured products can have a BOP"
        )
    
    # Check if entry already exists
    result = await db.execute(
        select(BOPModel).filter(
            BOPModel.product_id == product_id,
            BOPModel.machine_id == bop.machine_id
        )
    )
    existing = result.scalars().first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This machine is already in the BOP. Use PUT to update operation time."
        )
    
    # Create BOP entry
    new_bop = BOPModel(
        product_id=product_id,
        machine_id=bop.machine_id,
        operation_time=bop.operation_time
    )
    
    db.add(new_bop)
    await db.commit()
    await db.refresh(new_bop)
    
    return new_bop


@router.put("/{bop_id}", response_model=BOP)
async def update_bop_entry(
    bop_id: int,
    bop_update: BOPUpdate,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Update a BOP entry's operation time"""
    result = await db.execute(
        select(BOPModel).filter(BOPModel.id == bop_id)
    )
    bop_entry = result.scalars().first()
    
    if not bop_entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="BOP entry not found"
        )
    
    bop_entry.operation_time = bop_update.operation_time
    
    await db.commit()
    await db.refresh(bop_entry)
    
    return bop_entry


@router.delete("/{bop_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_bop_entry(
    bop_id: int,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Remove a machine operation from a product's BOP"""
    result = await db.execute(
        select(BOPModel).filter(BOPModel.id == bop_id)
    )
    bop_entry = result.scalars().first()
    
    if not bop_entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="BOP entry not found"
        )
    
    await db.delete(bop_entry)
    await db.commit()
    
    return None
