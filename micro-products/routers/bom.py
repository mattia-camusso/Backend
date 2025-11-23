"""Router for Bill of Materials operations"""
from typing import Annotated, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

import sys
sys.path.append('..')
from database import get_db
from models import BillOfMaterial as BOMModel, Product as ProductModel
from schemas import BOM, BOMCreate, BOMUpdate, BOMWithProduct

router = APIRouter(prefix="/bom", tags=["bom"])


@router.get("/products/{product_id}/bom", response_model=List[BOMWithProduct])
async def get_product_bom(
    product_id: int,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Get all BOM entries for a product"""
    # First check if product exists
    result = await db.execute(
        select(ProductModel).filter(ProductModel.id == product_id)
    )
    product = result.scalars().first()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    # Get BOM entries with component product details
    result = await db.execute(
        select(BOMModel)
        .filter(BOMModel.parent_product_id == product_id)
        .options(selectinload(BOMModel.component_product))
    )
    bom_entries = result.scalars().all()
    
    return bom_entries


@router.get("/products/{product_id}/bom/tree")
async def get_product_bom_tree(
    product_id: int,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Get BOM in recursive tree structure"""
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
    
    async def build_tree(prod_id: int, accumulated_qty: float = 1.0):
        """Recursively build BOM tree"""
        # Get this product's BOM entries
        result = await db.execute(
            select(BOMModel)
            .filter(BOMModel.parent_product_id == prod_id)
            .options(selectinload(BOMModel.component_product))
        )
        bom_entries = result.scalars().all()
        
        components = []
        for entry in bom_entries:
            component = entry.component_product
            actual_quantity = entry.quantity * accumulated_qty
            
            # Check if this component has its own BOM
            has_bom_result = await db.execute(
                select(BOMModel)
                .filter(BOMModel.parent_product_id == component.id)
                .limit(1)
            )
            has_bom = has_bom_result.scalars().first() is not None
            
            # Recursively build children if component is manufactured
            children = []
            if component.type == "manufactured" and has_bom:
                children = await build_tree(component.id, actual_quantity)
            
            components.append({
                "component_id": component.id,
                "component_name": component.name,
                "quantity": entry.quantity,
                "accumulated_quantity": actual_quantity,
                "type": component.type,
                "has_bom": has_bom,
                "children": children
            })
        
        return components
    
    tree = {
        "product_id": product.id,
        "product_name": product.name,
        "components": await build_tree(product.id)
    }
    
    return tree


@router.post("/products/{product_id}/bom", response_model=BOM, status_code=status.HTTP_201_CREATED)
async def create_bom_entry(
    product_id: int,
    bom: BOMCreate,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Add a component to a product's BOM"""
    # Check parent product exists and is manufactured
    result = await db.execute(
        select(ProductModel).filter(ProductModel.id == product_id)
    )
    parent_product = result.scalars().first()
    
    if not parent_product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Parent product not found"
        )
    
    if parent_product.type != "manufactured":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only manufactured products can have a BOM"
        )
    
    # Check component product exists
    result = await db.execute(
        select(ProductModel).filter(ProductModel.id == bom.component_product_id)
    )
    component_product = result.scalars().first()
    
    if not component_product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Component product not found"
        )
    
    # Prevent self-reference
    if product_id == bom.component_product_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A product cannot be a component of itself"
        )
    
    # Check if entry already exists
    result = await db.execute(
        select(BOMModel).filter(
            BOMModel.parent_product_id == product_id,
            BOMModel.component_product_id == bom.component_product_id
        )
    )
    existing = result.scalars().first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This component is already in the BOM. Use PUT to update quantity."
        )
    
    # Create BOM entry
    new_bom = BOMModel(
        parent_product_id=product_id,
        component_product_id=bom.component_product_id,
        quantity=bom.quantity
    )
    
    db.add(new_bom)
    await db.commit()
    await db.refresh(new_bom)
    
    return new_bom


@router.put("/{bom_id}", response_model=BOM)
async def update_bom_entry(
    bom_id: int,
    bom_update: BOMUpdate,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Update a BOM entry's quantity"""
    result = await db.execute(
        select(BOMModel).filter(BOMModel.id == bom_id)
    )
    bom_entry = result.scalars().first()
    
    if not bom_entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="BOM entry not found"
        )
    
    bom_entry.quantity = bom_update.quantity
    
    await db.commit()
    await db.refresh(bom_entry)
    
    return bom_entry


@router.delete("/{bom_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_bom_entry(
    bom_id: int,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Remove a component from a product's BOM"""
    result = await db.execute(
        select(BOMModel).filter(BOMModel.id == bom_id)
    )
    bom_entry = result.scalars().first()
    
    if not bom_entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="BOM entry not found"
        )
    
    await db.delete(bom_entry)
    await db.commit()
    
    return None
