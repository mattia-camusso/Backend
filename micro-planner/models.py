"""Database models for micro-planner service"""
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Date, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
import sys
sys.path.append('..')
from shared.database_utils import Base


class SavedPlan(Base):
    """Saved MRP Plan model"""
    __tablename__ = "saved_plans"
    
    id = Column(Integer, primary_key=True, index=True)
    generated_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    is_current = Column(Boolean, default=True, nullable=False)
    
    # Relationships
    production_orders = relationship("SavedProductionOrder", back_populates="plan", cascade="all, delete-orphan")
    purchase_orders = relationship("SavedPurchaseOrder", back_populates="plan", cascade="all, delete-orphan")


class SavedProductionOrder(Base):
    """Saved Production Order model"""
    __tablename__ = "saved_production_orders"
    
    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey("saved_plans.id"), nullable=False)
    demand_id = Column(Integer, nullable=True)  # Link to demand that triggered this order
    product_id = Column(Integer, nullable=False)
    product_name = Column(String, nullable=False)
    quantity = Column(Float, nullable=False)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    duration_days = Column(Integer, default=0)  # Number of days required
    required_machine_id = Column(Integer, nullable=True)
    required_machine_name = Column(String, nullable=True)
    is_delayed = Column(Boolean, default=False)
    delay_days = Column(Integer, default=0)
    status = Column(String, default="planned")
    
    # NEW: Operation-level tracking
    operation_order = Column(Integer, nullable=True)  # Which step in the BOP sequence
    machine_class = Column(String, nullable=True)     # Machine class for this operation
    
    # Relationship
    plan = relationship("SavedPlan", back_populates="production_orders")


class SavedPurchaseOrder(Base):
    """Saved Purchase Order model"""
    __tablename__ = "saved_purchase_orders"
    
    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey("saved_plans.id"), nullable=False)
    demand_id = Column(Integer, nullable=True)  # Link to demand that triggered this order
    product_id = Column(Integer, nullable=False)
    product_name = Column(String, nullable=False)
    quantity = Column(Float, nullable=False)
    order_date = Column(Date, nullable=False)
    need_date = Column(Date, nullable=False)
    lead_time = Column(Integer, nullable=False)
    is_delayed = Column(Boolean, default=False)
    delay_days = Column(Integer, default=0)
    status = Column(String, default="planned")
    
    # Relationship
    plan = relationship("SavedPlan", back_populates="purchase_orders")
