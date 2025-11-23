"""Database models for micro-machines service"""
from sqlalchemy import Column, Integer, String, Float
import sys
sys.path.append('..')
from shared.database_utils import Base


class Machine(Base):
    """Machine model"""
    __tablename__ = "machines"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    description = Column(String)
    capacity = Column(Float, nullable=False)
    status = Column(String, nullable=False)
    machine_class = Column(String)
    working_hours = Column(Float, default=10.0, nullable=False)
