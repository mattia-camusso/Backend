"""Pydantic schemas for micro-planner service"""
from pydantic import BaseModel
from typing import List, Optional
from datetime import date, datetime

class ProductionOrder(BaseModel):
    product_id: int
    product_name: str
    quantity: float
    start_date: datetime
    end_date: datetime
    duration_days: int = 0  # NEW: Number of days required for this operation
    status: str = "planned"
    required_machine_id: Optional[int] = None
    required_machine_name: Optional[str] = None
    is_delayed: bool = False
    delay_days: int = 0
    operation_order: Optional[int] = None  # NEW: Operation sequence number
    machine_class: Optional[str] = None    # NEW: Machine class for this operation
    parent_product_id: Optional[int] = None # NEW: Parent product ID
    parent_product_name: Optional[str] = None # NEW: Parent product name

class PurchaseOrder(BaseModel):
    product_id: int
    product_name: str
    quantity: float
    order_date: date
    need_date: date
    status: str = "planned"
    lead_time: int
    is_delayed: bool = False
    delay_days: int = 0

class DemandPlan(BaseModel):
    demand_id: int
    product_name: str
    quantity: float
    due_date: date
    is_delayed: bool
    delay_days: int
    production_orders: List[ProductionOrder]
    purchase_orders: List[PurchaseOrder]

# The response will now be a list of DemandPlan objects
