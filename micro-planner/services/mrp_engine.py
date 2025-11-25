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
        
        # Machine Availability Tracking (when each machine becomes free)
        self.machine_availability = {}  # Map machine_id -> datetime when available
        
        # Daily Machine Usage Tracking (to enforce working hours limit)
        self.machine_daily_usage = {}  # Map (machine_id, date_str) -> hours_used
        
        # Per-Demand Results (reset for each demand)
        self.current_production_orders = []
        self.current_purchase_orders = []

    async def fetch_data(self):
        """Fetches all necessary data from other microservices"""
        async with httpx.AsyncClient() as client:
            # 1. Fetch Products
            r_prod = await client.get("http://localhost:8004/products/")
            if r_prod.status_code != 200:
                print(f"Error fetching products: {r_prod.status_code} {r_prod.text}")
                products_list = []
            else:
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

            # 3. Fetch Demand (Port 8002)
            r_demand = await client.get("http://localhost:8002/demand/")
            if r_demand.status_code != 200:
                print(f"Error fetching demand: {r_demand.status_code} {r_demand.text}")
                self.demands = []
            else:
                self.demands = r_demand.json()
            
            # 4. Fetch Machines (Port 8003)
            r_mach = await client.get("http://localhost:8003/machines/")
            if r_mach.status_code != 200:
                print(f"Error fetching machines: {r_mach.status_code} {r_mach.text}")
                machines_list = []
            else:
                machines_list = r_mach.json()
            self.machines = {m['id']: m for m in machines_list}
            
            # Initialize machine availability - all machines start available now
            now = datetime.now()
            for machine_id in self.machines.keys():
                self.machine_availability[machine_id] = now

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
            available_date = self._process_requirement_forward(
                product_id, 
                quantity, 
                today, 
                need_date,
                parent_product_id=None, # Top level demand has no parent product
                parent_product_name=None
            )
            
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

    def _process_requirement_forward(self, product_id: int, gross_quantity: float, earliest_start_date: datetime, need_date: datetime, parent_product_id: int = None, parent_product_name: str = None) -> datetime:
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
                return self._schedule_production_forward(product, net_quantity, earliest_start_date, need_date, parent_product_id, parent_product_name)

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

    def _schedule_production_forward(self, product, quantity, start_date, need_date, parent_product_id=None, parent_product_name=None) -> datetime:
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
                need_date, # This is just for reference/delay calc, not a hard constraint anymore
                parent_product_id=product['id'], # Current product is the parent
                parent_product_name=product['name']
            )
            component_availability_dates.append(avail_date)
            
        # Production Start Date = Max(Start Date, Max(Component Availability))
        if component_availability_dates:
            production_start_date = max(start_date, max(component_availability_dates))
        else:
            production_start_date = start_date
            
        # 2. Calculate Production Duration with Sequential Operations and Machine Assignment
        bop_entries = self.bops.get(product['id'], [])
        
        # Sort BOP entries by operation_order to ensure sequential execution
        bop_entries_sorted = sorted(bop_entries, key=lambda x: x.get('operation_order', 0))
        
        if not bop_entries_sorted:
            production_end_date = production_start_date
            machine_id = None
            machine_name = None
        else:
            # Process each operation sequentially and create individual production orders
            current_operation_start = production_start_date
            assigned_machine = None
            
            for idx, bop_entry in enumerate(bop_entries_sorted):
                machine_class_name = bop_entry.get('machine_class')
                operation_order_num = bop_entry.get('operation_order', idx + 1)
                
                # Find all machines of this class
                machines_of_class = [
                    (m_id, m) for m_id, m in self.machines.items() 
                    if m.get('machine_class') == machine_class_name
                ]
                
                if machines_of_class:
                    # Select the machine that will be available soonest (load balancing)
                    selected_machine_id, selected_machine = min(
                        machines_of_class,
                        key=lambda x: self.machine_availability.get(x[0], datetime.now())
                    )
                    
                    # Get machine capacity (pieces per hour) and working hours
                    capacity = selected_machine.get('capacity', 1.0)  # pieces/hour
                    working_hours = selected_machine.get('working_hours', 10.0)
                    
                    # Calculate when this machine will actually be available to start
                    machine_available_at = self.machine_availability.get(selected_machine_id, current_operation_start)
                    actual_operation_start = max(current_operation_start, machine_available_at)
                    
                    # Calculate time for this operation using CAPACITY (in hours - precise, no rounding!)
                    hours_needed = quantity / capacity if capacity > 0 else quantity
                    
                    # ENFORCE DAILY WORKING HOURS LIMIT using GREEDY BIN-PACKING
                    # Operations can split across days to fill available capacity
                    
                    remaining_hours = hours_needed
                    current_day = actual_operation_start.date()
                    operation_start_time = actual_operation_start
                    
                    # Allocate hours greedily across days
                    while remaining_hours > 0.001:  # Small epsilon for floating point
                        date_key = (selected_machine_id, current_day.strftime('%Y-%m-%d'))
                        used_today = self.machine_daily_usage.get(date_key, 0.0)
                        available_today = working_hours - used_today
                        
                        if available_today > 0.001:  # Some capacity available
                            # Allocate as much as possible to this day
                            hours_to_allocate = min(remaining_hours, available_today)
                            self.machine_daily_usage[date_key] = used_today + hours_to_allocate
                            remaining_hours -= hours_to_allocate
                        
                        # Move to next day if there are still hours remaining
                        if remaining_hours > 0.001:
                            current_day += timedelta(days=1)
                    
                    # Operation ends on the last day we allocated hours to
                    # Calculate end time more precisely
                    hours_allocated_on_last_day = self.machine_daily_usage[(selected_machine_id, current_day.strftime('%Y-%m-%d'))]
                    # End time on last day = start of day + hours allocated
                    operation_end = datetime.combine(current_day, operation_start_time.time()) + timedelta(hours=hours_allocated_on_last_day)
                    
                    # Update machine availability
                    self.machine_availability[selected_machine_id] = operation_end
                    
                    machine_id = selected_machine_id
                    machine_name = selected_machine['name']
                else:
                    # No machines - use defaults
                    capacity = 1.0
                    working_hours = 10.0
                    actual_operation_start = current_operation_start
                    hours_needed = quantity / capacity
                    operation_duration = timedelta(hours=hours_needed)
                    operation_end = current_operation_start + operation_duration
                    machine_id = None
                    machine_name = None
                
                # Create production order for THIS operation
                is_delayed = operation_end.date() > need_date.date()
                delay_days = (operation_end.date() - need_date.date()).days if is_delayed else 0
                
                # Calculate duration - only round for display purposes
                duration_hours = (operation_end - actual_operation_start).total_seconds() / 3600
                duration_days = math.ceil(duration_hours / 24)  # Convert to days, round up for display
                
                self.current_production_orders.append(ProductionOrder(
                    product_id=product['id'],
                    product_name=product['name'],
                    quantity=quantity,
                    start_date=actual_operation_start,
                    end_date=operation_end,
                    duration_days=duration_days,
                    required_machine_id=machine_id,
                    required_machine_name=machine_name,
                    is_delayed=is_delayed,
                    delay_days=delay_days,
                    operation_order=operation_order_num,  # NEW: Track operation sequence
                    machine_class=machine_class_name,      # NEW: Track machine class
                    parent_product_id=parent_product_id,   # NEW: Parent info
                    parent_product_name=parent_product_name # NEW: Parent info
                ))
                
                # Next operation starts after this one completes
                current_operation_start = operation_end
            
            # Final production end date is when the last operation completes
            production_end_date = current_operation_start
        
        return production_end_date
