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
    machine_class: str = Field(description="Machine class that can perform this operation")
    operation_time: float = Field(gt=0, description="Operation time in hours")
    operation_order: int = Field(default=0, ge=0, description="Order of operation execution")


class BOPCreate(BOPBase):
    """Schema for creating a BOP entry"""
    operation_order: Optional[int] = Field(None, ge=0, description="Order of operation execution (auto-assigned if not provided)")


class BOPUpdate(BaseModel):
    """Schema for updating a BOP entry"""
    machine_class: Optional[str] = Field(None, description="Machine class that can perform this operation")
    operation_time: Optional[float] = Field(None, gt=0, description="Operation time in hours")
    operation_order: Optional[int] = Field(None, ge=0, description="Order of operation execution")


class BOP(BOPBase):
    """BOP response schema"""
    id: int
    product_id: int
    
    class Config:
        from_attributes = True


class BOPWithMachines(BOP):
    """BOP with available machines of the specified class"""
    available_machines: Optional[List[dict]] = None  # List of machines of this class
    
    class Config:
        from_attributes = True
