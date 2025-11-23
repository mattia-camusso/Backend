"""Router for Bill of Operations"""
from typing import Annotated, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
import json

import sys
sys.path.append('..')
from database import get_db
from models import BillOfOperation as BOPModel, Product as ProductModel
from schemas import BOP, BOPCreate, BOPUpdate, BOPWithMachines
from shared.redis_utils import RedisClient, serialize_request

router = APIRouter(prefix="/bop", tags=["bop"])
redis_client = RedisClient()


@router.get("/products/{product_id}/bop", response_model=List[BOPWithMachines])
async def get_product_bop(
    product_id: int,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Get all BOP entries for a product with available machines by class"""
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
    
    # Get BOP entries ordered by operation_order
    result = await db.execute(
        select(BOPModel)
        .filter(BOPModel.product_id == product_id)
        .order_by(BOPModel.operation_order.asc())
    )
    bop_entries = result.scalars().all()
    
    # Enrich with available machines for each machine class
    enriched_entries = []
    for bop in bop_entries:
        bop_dict = {
            "id": bop.id,
            "product_id": bop.product_id,
            "machine_class": bop.machine_class,
            "operation_time": bop.operation_time,
            "operation_order": bop.operation_order,
            "available_machines": []
        }
        
        # Fetch all machines of this class via Redis
        try:
            if not redis_client.client:
                await redis_client.connect()
                
            request_data = serialize_request(
                method="GET",
                path="/machines/",
                headers={},
                body=None
            )
            
            response = await redis_client.publish_request(
                channel="micro-machines",
                request_data=request_data,
                timeout=5
            )
            
            if response and response.get('status_code') == 200:
                all_machines = response.get('body', [])
                # Filter machines by class
                bop_dict["available_machines"] = [
                    m for m in all_machines 
                    if m.get('machine_class') == bop.machine_class
                ]
                
        except Exception as e:
            print(f"Failed to fetch machines for class {bop.machine_class}: {e}")
        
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
    
    # Validate that machines of this class exist
    try:
        if not redis_client.client:
            await redis_client.connect()
            
        request_data = serialize_request(
            method="GET",
            path="/machines/",
            headers={},
            body=None
        )
        
        response = await redis_client.publish_request(
            channel="micro-machines",
            request_data=request_data,
            timeout=5
        )
        
        if response and response.get('status_code') == 200:
            all_machines = response.get('body', [])
            machines_of_class = [m for m in all_machines if m.get('machine_class') == bop.machine_class]
            if not machines_of_class:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"No machines found for class '{bop.machine_class}'"
                )
    except HTTPException:
        raise
    except Exception as e:
        print(f"Warning: Could not validate machine class: {e}")
        # Continue anyway - validation is not critical
    
    # Auto-assign operation_order if not provided
    if bop.operation_order is None:
        # Get the max operation_order for this product
        result = await db.execute(
            select(func.max(BOPModel.operation_order))
            .filter(BOPModel.product_id == product_id)
        )
        max_order = result.scalar()
        operation_order = (max_order + 1) if max_order is not None else 1
    else:
        operation_order = bop.operation_order
    
    # Create BOP entry
    new_bop = BOPModel(
        product_id=product_id,
        machine_class=bop.machine_class,
        operation_time=bop.operation_time,
        operation_order=operation_order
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
    
    # Update fields if provided
    if bop_update.machine_class is not None:
        bop_entry.machine_class = bop_update.machine_class
    if bop_update.operation_time is not None:
        bop_entry.operation_time = bop_update.operation_time
    if bop_update.operation_order is not None:
        bop_entry.operation_order = bop_update.operation_order
    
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


class ReorderItem(BaseModel):
    """Schema for reordering a single BOP entry"""
    bop_id: int
    operation_order: int


@router.post("/products/{product_id}/bop/reorder", status_code=status.HTTP_200_OK)
async def reorder_bop_entries(
    product_id: int,
    reorder_items: List[ReorderItem],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Bulk update operation orders for a product's BOP"""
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
    
    # Update each BOP entry's order
    for item in reorder_items:
        result = await db.execute(
            select(BOPModel).filter(BOPModel.id == item.bop_id)
        )
        bop_entry = result.scalars().first()
        
        if not bop_entry:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"BOP entry {item.bop_id} not found"
            )
        
        if bop_entry.product_id != product_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"BOP entry {item.bop_id} does not belong to product {product_id}"
            )
        
        bop_entry.operation_order = item.operation_order
    
    await db.commit()
    
    return {"message": "Operation orders updated successfully"}
