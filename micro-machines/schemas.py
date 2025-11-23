"""Pydantic schemas for micro-machines service"""
from pydantic import BaseModel, Field
from typing import Optional


class MachineBase(BaseModel):
    """Base machine schema"""
    name: str
    description: Optional[str] = None
    capacity: float = Field(gt=0)
    status: str
    machine_class: Optional[str] = Field(None, alias="machine_class")
    working_hours: float = Field(default=10.0, gt=0, le=24)


class MachineCreate(MachineBase):
    """Schema for creating a machine"""
    pass


class MachineUpdate(BaseModel):
    """Schema for updating a machine"""
    name: Optional[str] = None
    description: Optional[str] = None
    capacity: Optional[float] = Field(None, gt=0)
    status: Optional[str] = None
    machine_class: Optional[str] = Field(None, alias="machine_class")
    working_hours: Optional[float] = Field(None, gt=0, le=24)


class Machine(MachineBase):
    """Machine response schema"""
    id: int
    
    class Config:
        from_attributes = True
