"""Database models for micro-demand service"""
from sqlalchemy import Column, Integer, Float, Date, String
import sys
sys.path.append('..')
from shared.database_utils import Base


class Demand(Base):
    """Demand model"""
    __tablename__ = "demand"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, nullable=False, index=True)
    quantity = Column(Float, nullable=False)
    need_date = Column(Date, nullable=False)
    status = Column(String, default="pending", nullable=False)
