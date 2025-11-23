"""Pydantic schemas for micro-products service"""
from pydantic import BaseModel, Field
from typing import Optional, List


class ProductBase(BaseModel):
    """Base product schema"""
    name: str
    description: Optional[str] = None
    price: float = Field(gt=0)
    part_class: Optional[str] = None
    type: str = Field(pattern="^(manufactured|purchased)$")
    on_hand: int = Field(default=0, ge=0)
    lead_time: Optional[int] = Field(None, ge=0)


class ProductCreate(ProductBase):
    """Schema for creating a product"""
    pass


class ProductUpdate(BaseModel):
    """Schema for updating a product"""
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = Field(None, gt=0)
    part_class: Optional[str] = None
    type: Optional[str] = Field(None, pattern="^(manufactured|purchased)$")
    on_hand: Optional[int] = Field(None, ge=0)
    lead_time: Optional[int] = Field(None, ge=0)


class Product(ProductBase):
    """Product response schema"""
    id: int
    
    class Config:
        from_attributes = True


# BOM Schemas
class BOMBase(BaseModel):
    """Base BOM schema"""
    component_product_id: int
    quantity: float = Field(gt=0)


class BOMCreate(BOMBase):
    """Schema for creating a BOM entry"""
    pass


class BOMUpdate(BaseModel):
    """Schema for updating a BOM entry"""
    quantity: float = Field(gt=0)


class BOM(BOMBase):
    """BOM response schema"""
    id: int
    parent_product_id: int
    
    class Config:
        from_attributes = True


class BOMWithProduct(BOM):
    """BOM with nested component product details"""
    component_product: Product
    
    class Config:
        from_attributes = True


# BOP Schemas
class BOPBase(BaseModel):
    """Base BOP schema"""
    machine_id: int
    operation_time: float = Field(gt=0, description="Operation time in hours")


class BOPCreate(BOPBase):
    """Schema for creating a BOP entry"""
    pass


class BOPUpdate(BaseModel):
    """Schema for updating a BOP entry"""
    operation_time: float = Field(gt=0, description="Operation time in hours")


class BOP(BOPBase):
    """BOP response schema"""
    id: int
    product_id: int
    
    class Config:
        from_attributes = True


class BOPWithMachine(BOP):
    """BOP with machine details fetched from micro-machines service"""
    machine: Optional[dict] = None  # Machine details from micro-machines
    
    class Config:
        from_attributes = True
