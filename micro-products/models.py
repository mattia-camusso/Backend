"""Database models for micro-products service"""
from sqlalchemy import Column, Integer, String, Float, ForeignKey
from sqlalchemy.orm import relationship
import sys
sys.path.append('..')
from shared.database_utils import Base


class Product(Base):
    """Product model"""
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    description = Column(String)
    price = Column(Float, nullable=False)
    part_class = Column(String)
    type = Column(String, nullable=False)  # 'manufactured' or 'purchased'
    on_hand = Column(Integer, default=0, nullable=False)
    lead_time = Column(Integer, nullable=True)  # Days, only for purchased
    
    # Relationships for BOM
    bom_entries = relationship("BillOfMaterial", foreign_keys="BillOfMaterial.parent_product_id", back_populates="parent_product", cascade="all, delete-orphan")
    used_in = relationship("BillOfMaterial", foreign_keys="BillOfMaterial.component_product_id", back_populates="component_product")
    
    # Relationships for BOP
    bop_entries = relationship("BillOfOperation", back_populates="product", cascade="all, delete-orphan")


class BillOfMaterial(Base):
    """Bill of Material model - defines components needed for manufactured products"""
    __tablename__ = "bill_of_materials"
    
    id = Column(Integer, primary_key=True, index=True)
    parent_product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    component_product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Float, nullable=False)
    
    # Relationships
    parent_product = relationship("Product", foreign_keys=[parent_product_id], back_populates="bom_entries")
    component_product = relationship("Product", foreign_keys=[component_product_id], back_populates="used_in")


class BillOfOperation(Base):
    """Bill of Operation model - defines machine classes needed for manufactured products"""
    __tablename__ = "bill_of_operations"
    
    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    machine_class = Column(String, nullable=False)  # Machine class that can perform this operation
    operation_time = Column(Float, nullable=False)  # Time in hours
    operation_order = Column(Integer, nullable=False, default=0)  # Order of operation execution
    
    # Relationship
    product = relationship("Product", back_populates="bop_entries")
