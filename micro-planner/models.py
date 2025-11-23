"""Database models for micro-planner service"""
# Note: The planner might not strictly need a database if it calculates on the fly, 
# but storing the last generated plan is good practice.
# For this iteration, we will calculate on the fly and return the results, 
# so we might not need persistent models yet, but we'll define the structures.

from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import date, datetime

# We will use Pydantic models for the plan structure since it's a computed result
# rather than a stored entity for now. If we decide to save plans, we'll add SQLAlchemy models.
