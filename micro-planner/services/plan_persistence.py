"""Plan persistence service for saving and retrieving MRP plans"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from typing import List, Optional
from datetime import datetime
from models import SavedPlan, SavedProductionOrder, SavedPurchaseOrder
from schemas import DemandPlan, ProductionOrder, PurchaseOrder


class PlanPersistenceService:
    """Handles saving and retrieving MRP plans from database"""
    
    async def save_plan(
        self,
        db: AsyncSession,
        demand_plans: List[DemandPlan]
    ) -> SavedPlan:
        """Save a new plan to the database"""
        
        # Mark all existing plans as not current
        await db.execute(
            update(SavedPlan).values(is_current=False)
        )
        
        # Create new saved plan
        new_plan = SavedPlan(
            generated_at=datetime.utcnow(),
            is_current=True
        )
        db.add(new_plan)
        await db.flush()  # Get the plan ID
        
        # Save all production and purchase orders
        for demand_plan in demand_plans:
            # Save production orders
            for prod_order in demand_plan.production_orders:
                saved_prod_order = SavedProductionOrder(
                    plan_id=new_plan.id,
                    demand_id=demand_plan.demand_id,
                    product_id=prod_order.product_id,
                    product_name=prod_order.product_name,
                    quantity=prod_order.quantity,
                    start_date=prod_order.start_date,
                    end_date=prod_order.end_date,
                    duration_days=prod_order.duration_days,
                    required_machine_id=prod_order.required_machine_id,
                    required_machine_name=prod_order.required_machine_name,
                    is_delayed=prod_order.is_delayed,
                    delay_days=prod_order.delay_days,
                    status=prod_order.status,
                    operation_order=prod_order.operation_order,  # NEW
                    machine_class=prod_order.machine_class        # NEW
                )
                db.add(saved_prod_order)
            
            # Save purchase orders
            for purch_order in demand_plan.purchase_orders:
                saved_purch_order = SavedPurchaseOrder(
                    plan_id=new_plan.id,
                    demand_id=demand_plan.demand_id,
                    product_id=purch_order.product_id,
                    product_name=purch_order.product_name,
                    quantity=purch_order.quantity,
                    order_date=purch_order.order_date,
                    need_date=purch_order.need_date,
                    lead_time=purch_order.lead_time,
                    is_delayed=purch_order.is_delayed,
                    delay_days=purch_order.delay_days,
                    status=purch_order.status
                )
                db.add(saved_purch_order)
        
        await db.commit()
        await db.refresh(new_plan)
        return new_plan
    
    async def get_current_plan(
        self,
        db: AsyncSession
    ) -> Optional[SavedPlan]:
        """Retrieve the current saved plan"""
        from sqlalchemy.orm import selectinload
        result = await db.execute(
            select(SavedPlan)
            .filter(SavedPlan.is_current == True)
            .order_by(SavedPlan.generated_at.desc())
            .options(selectinload(SavedPlan.production_orders))
            .limit(1)
        )
        return result.scalars().first()
    
    async def get_plan_as_demand_plans(
        self,
        db: AsyncSession,
        plan: SavedPlan
    ) -> List[DemandPlan]:
        """Convert saved plan to DemandPlan format"""
        
        # Fetch all production orders for this plan
        prod_result = await db.execute(
            select(SavedProductionOrder)
            .filter(SavedProductionOrder.plan_id == plan.id)
            .order_by(SavedProductionOrder.start_date)
        )
        prod_orders = prod_result.scalars().all()
        
        # Fetch all purchase orders for this plan
        purch_result = await db.execute(
            select(SavedPurchaseOrder)
            .filter(SavedPurchaseOrder.plan_id == plan.id)
            .order_by(SavedPurchaseOrder.order_date)
        )
        purch_orders = purch_result.scalars().all()
        
        # Group by demand_id
        demand_map = {}
        
        for prod_order in prod_orders:
            demand_id = prod_order.demand_id
            if demand_id not in demand_map:
                demand_map[demand_id] = {
                    'production_orders': [],
                    'purchase_orders': []
                }
            
            demand_map[demand_id]['production_orders'].append(
                ProductionOrder(
                    product_id=prod_order.product_id,
                    product_name=prod_order.product_name,
                    quantity=prod_order.quantity,
                    start_date=prod_order.start_date,
                    end_date=prod_order.end_date,
                    duration_days=prod_order.duration_days,
                    required_machine_id=prod_order.required_machine_id,
                    required_machine_name=prod_order.required_machine_name,
                    is_delayed=prod_order.is_delayed,
                    delay_days=prod_order.delay_days,
                    status=prod_order.status,
                    operation_order=prod_order.operation_order,  # NEW
                    machine_class=prod_order.machine_class        # NEW
                )
            )
        
        for purch_order in purch_orders:
            demand_id = purch_order.demand_id
            if demand_id not in demand_map:
                demand_map[demand_id] = {
                    'production_orders': [],
                    'purchase_orders': []
                }
            
            demand_map[demand_id]['purchase_orders'].append(
                PurchaseOrder(
                    product_id=purch_order.product_id,
                    product_name=purch_order.product_name,
                    quantity=purch_order.quantity,
                    order_date=purch_order.order_date,
                    need_date=purch_order.need_date,
                    lead_time=purch_order.lead_time,
                    is_delayed=purch_order.is_delayed,
                    delay_days=purch_order.delay_days,
                    status=purch_order.status
                )
            )
        
        # Note: We don't have the demand details stored, so we'll return a simplified structure
        # This is suitable for display but doesn't include full demand metadata
        demand_plans = []
        for demand_id, orders in demand_map.items():
            # Use first production or purchase order to get product info
            if orders['production_orders']:
                first_order = orders['production_orders'][0]
                product_name = first_order.product_name
                quantity = first_order.quantity
                is_delayed = first_order.is_delayed
                delay_days = first_order.delay_days
                due_date = first_order.end_date.date()
            elif orders['purchase_orders']:
                first_order = orders['purchase_orders'][0]
                product_name = first_order.product_name
                quantity = first_order.quantity
                is_delayed = first_order.is_delayed
                delay_days = first_order.delay_days
                due_date = first_order.need_date
            else:
                continue
            
            demand_plans.append(
                DemandPlan(
                    demand_id=demand_id,
                    product_name=product_name,
                    quantity=quantity,
                    due_date=due_date,
                    is_delayed=is_delayed,
                    delay_days=delay_days,
                    production_orders=orders['production_orders'],
                    purchase_orders=orders['purchase_orders']
                )
            )
        
        return demand_plans
