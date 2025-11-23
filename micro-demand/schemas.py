"""Pydantic schemas for micro-demand service"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import date


class DemandBase(BaseModel):
    """Base demand schema"""
    product_id: int
    quantity: float = Field(gt=0)
    need_date: date
    status: str = Field(default="pending", pattern="^(pending|in_progress|fulfilled)$")


class DemandCreate(DemandBase):
    """Schema for creating a demand"""
    pass


class DemandUpdate(BaseModel):
    """Schema for updating a demand"""
    product_id: Optional[int] = None
    quantity: Optional[float] = Field(None, gt=0)
    need_date: Optional[date] = None
    status: Optional[str] = Field(None, pattern="^(pending|in_progress|fulfilled)$")


class Demand(DemandBase):
    """Demand response schema"""
    id: int
    
    class Config:
        from_attributes = True
