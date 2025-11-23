"""Product management router for micro-products service"""
from typing import Annotated, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import sys
sys.path.append('..')

from database import get_db
from models import Product as ProductModel
from schemas import Product, ProductCreate, ProductUpdate

router = APIRouter(prefix="/products", tags=["products"])


@router.post("/", response_model=Product, status_code=status.HTTP_201_CREATED)
async def create_product(
    product: ProductCreate,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Create a new product"""
    # Check if product with same name exists
    result = await db.execute(select(ProductModel).filter(ProductModel.name == product.name))
    if result.scalars().first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Product with this name already exists")

    new_product = ProductModel(**product.model_dump())
    
    db.add(new_product)
    await db.commit()
    await db.refresh(new_product)
    
    return new_product


@router.get("/{product_id}", response_model=Product)
async def get_product(
    product_id: int,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Get product by ID"""
    result = await db.execute(
        select(ProductModel).filter(ProductModel.id == product_id)
    )
    product = result.scalars().first()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    return product


@router.get("/", response_model=List[Product])
async def list_products(
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: int = 0,
    limit: int = 100,
):
    """List all products"""
    result = await db.execute(
        select(ProductModel).offset(skip).limit(limit)
    )
    products = result.scalars().all()
    return products


@router.put("/{product_id}", response_model=Product)
async def update_product(
    product_id: int,
    product_update: ProductUpdate,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Update product"""
    result = await db.execute(
        select(ProductModel).filter(ProductModel.id == product_id)
    )
    product = result.scalars().first()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    # Check if name is being updated and if it already exists
    if product_update.name and product_update.name != product.name:
        result = await db.execute(select(ProductModel).filter(ProductModel.name == product_update.name))
        if result.scalars().first():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Product with this name already exists")
    
    # Update fields
    update_data = product_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(product, field, value)
    
    await db.commit()
    await db.refresh(product)
    
    return product


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: int,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Delete product"""
    result = await db.execute(
        select(ProductModel).filter(ProductModel.id == product_id)
    )
    product = result.scalars().first()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    await db.delete(product)
    await db.commit()
