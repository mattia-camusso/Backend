import httpx
import asyncio
from datetime import datetime, timedelta
import math
from typing import List, Dict, Any
from schemas import DemandPlan, ProductionOrder, PurchaseOrder

class MRPEngine:
    def __init__(self):
        self.demands = []
        self.products = {}  # Map id -> product
        self.boms = {}      # Map parent_id -> list of components
        self.bops = {}      # Map product_id -> list of operations
        self.machines = {}  # Map id -> machine
        
        # Global Inventory State (maintained across demands)
        self.projected_inventory = {} # Map product_id -> quantity
        
        # Per-Demand Results (reset for each demand)
        self.current_production_orders = []
        self.current_purchase_orders = []

    async def fetch_data(self):
        """Fetches all necessary data from other microservices"""
        async with httpx.AsyncClient() as client:
            # 1. Fetch Products
            r_prod = await client.get("http://localhost:8004/products/")
            products_list = r_prod.json()
            self.products = {p['id']: p for p in products_list}
            
            # Initialize projected inventory
            for p in products_list:
                self.projected_inventory[p['id']] = p.get('on_hand', 0)

            # 2. Fetch BOMs and BOPs
            for p in products_list:
                if p['type'] == 'manufactured':
                    r_bom = await client.get(f"http://localhost:8004/bom/products/{p['id']}/bom")
                    if r_bom.status_code == 200:
                        self.boms[p['id']] = r_bom.json()
                    
                    r_bop = await client.get(f"http://localhost:8004/bop/products/{p['id']}/bop")
                    if r_bop.status_code == 200:
                        self.bops[p['id']] = r_bop.json()

            # 3. Fetch Demand
            r_demand = await client.get("http://localhost:8003/demand/")
            self.demands = r_demand.json()
            
            # 4. Fetch Machines
            r_mach = await client.get("http://localhost:8002/machines/")
            machines_list = r_mach.json()
            self.machines = {m['id']: m for m in machines_list}

    def run_mrp(self) -> List[DemandPlan]:
        """Executes the MRP logic with Forward Scheduling, grouped by Demand"""
        demand_plans = []
        
        # Sort demand by date
        sorted_demand = sorted(self.demands, key=lambda x: x['need_date'])
        
        for demand in sorted_demand:
            if demand['status'] == 'fulfilled':
                continue
                
            # Reset collectors for this demand
            self.current_production_orders = []
            self.current_purchase_orders = []
            
            product_id = demand['product_id']
            quantity = demand['quantity']
            need_date_str = demand['need_date']
            need_date = datetime.strptime(need_date_str, "%Y-%m-%d")
            product = self.products.get(product_id)
            product_name = product['name'] if product else "Unknown"
            
            # Start planning from Today
            today = datetime.now()
            
            # Calculate Earliest Availability Date and create orders
            available_date = self._process_requirement_forward(product_id, quantity, today, need_date)
            
            # Check for delay
            is_delayed = available_date.date() > need_date.date()
            delay_days = (available_date.date() - need_date.date()).days if is_delayed else 0
            
            demand_plans.append(DemandPlan(
                demand_id=demand['id'],
                product_name=product_name,
                quantity=quantity,
                due_date=need_date.date(),
                is_delayed=is_delayed,
                delay_days=delay_days,
                production_orders=self.current_production_orders,
                purchase_orders=self.current_purchase_orders
            ))
            
        return demand_plans

    def _process_requirement_forward(self, product_id: int, gross_quantity: float, earliest_start_date: datetime, need_date: datetime) -> datetime:
        """
        Calculates when a product can be available starting from earliest_start_date.
        Creates orders along the way.
        Returns the Available Date.
        """
        product = self.products.get(product_id)
        if not product:
            return earliest_start_date

        # Netting
        on_hand = self.projected_inventory.get(product_id, 0)
        
        if on_hand >= gross_quantity:
            self.projected_inventory[product_id] -= gross_quantity
            return earliest_start_date # Available immediately (or at start date)
        else:
            # Consume all stock
            net_quantity = gross_quantity - on_hand
            self.projected_inventory[product_id] = 0
            
            if product['type'] == 'purchased':
                return self._schedule_purchase_forward(product, net_quantity, earliest_start_date, need_date)
            else:
                return self._schedule_production_forward(product, net_quantity, earliest_start_date, need_date)

    def _schedule_purchase_forward(self, product, quantity, start_date, need_date) -> datetime:
        lead_time = product.get('lead_time') or 0
        
        # Order Date = Start Date (Today or when needed)
        # Available Date = Order Date + Lead Time
        order_date = start_date
        available_date = order_date + timedelta(days=lead_time)
        
        is_delayed = available_date.date() > need_date.date()
        delay_days = (available_date.date() - need_date.date()).days if is_delayed else 0

        self.current_purchase_orders.append(PurchaseOrder(
            product_id=product['id'],
            product_name=product['name'],
            quantity=quantity,
            order_date=order_date.date(),
            need_date=available_date.date(), # This is when it WILL be available
            status="planned",
            lead_time=lead_time,
            is_delayed=is_delayed,
            delay_days=delay_days
        ))
        
        return available_date

    def _schedule_production_forward(self, product, quantity, start_date, need_date) -> datetime:
        # 1. Determine when components will be available
        bom_entries = self.boms.get(product['id'], [])
        
        component_availability_dates = []
        for bom in bom_entries:
            component_qty = bom['quantity'] * quantity
            # Components must be available before we can START production
            avail_date = self._process_requirement_forward(
                bom['component_product_id'], 
                component_qty, 
                start_date, # Can start looking for components from now
                need_date # This is just for reference/delay calc, not a hard constraint anymore
            )
            component_availability_dates.append(avail_date)
            
        # Production Start Date = Max(Start Date, Max(Component Availability))
        if component_availability_dates:
            production_start_date = max(start_date, max(component_availability_dates))
        else:
            production_start_date = start_date
            
        # 2. Calculate Production Duration
        bop_entries = self.bops.get(product['id'], [])
        
        if not bop_entries:
            production_end_date = production_start_date
            machine_id = None
            machine_name = None
        else:
            first_op = bop_entries[0]
            machine_id = first_op['machine_id']
            machine = self.machines.get(machine_id)
            machine_name = machine['name'] if machine else None
            working_hours = machine.get('working_hours', 10.0) if machine else 10.0
            
            total_hours_per_unit = sum(entry['operation_time'] for entry in bop_entries)
            total_production_hours = total_hours_per_unit * quantity
            days_needed = math.ceil(total_production_hours / working_hours)
            
            production_end_date = production_start_date + timedelta(days=days_needed)

        is_delayed = production_end_date.date() > need_date.date()
        delay_days = (production_end_date.date() - need_date.date()).days if is_delayed else 0

        self.current_production_orders.append(ProductionOrder(
            product_id=product['id'],
            product_name=product['name'],
            quantity=quantity,
            start_date=production_start_date,
            end_date=production_end_date,
            required_machine_id=machine_id,
            required_machine_name=machine_name,
            is_delayed=is_delayed,
            delay_days=delay_days
        ))
        
        return production_end_date
