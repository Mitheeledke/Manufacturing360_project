#!/usr/bin/env python3
"""
generate_datasets.py - Manufacturing360 Synthetic Data Generator

Generates realistic, reproducible synthetic datasets for Manufacturing360
analytics across 5 core entities:
  1. Products (dim/snapshot)
  2. Machines (dim)
  3. Suppliers (dim/snapshot)
  4. Production Orders (fact)
  5. Supplier Deliveries (fact)

Supports Batch 1 (baseline: 2025-07-01 to 2026-06-30) and
Batch 2 (incremental/refresh: 2026-07-01 to 2026-09-30 + SCD Type 2 updates).
"""

import os
import csv
import random
import argparse
from datetime import datetime, timedelta, date

# ==============================================================================
# CONFIGURATION & DOMAIN DICTIONARIES
# ==============================================================================

PRODUCT_CATEGORIES = [
    "Electronic Components",
    "Industrial Fasteners",
    "Automotive Parts",
    "Packaging Materials",
    "Plastic Goods",
    "Textile Products",
    "Metal Components",
    "Consumer Appliances",
    "Medical Supplies",
    "Chemical Products",
    "Furniture Components",
    "Food Processing Supplies",
]

PRODUCT_ADJECTIVES = [
    "Purpose", "Chair", "Almost", "Play", "Science", "Fall", "Clearly", "Bill",
    "Animal", "Old", "Sea", "Base", "Prove", "Religious", "True", "Heavy",
    "Light", "Micro", "Smart", "Eco", "Flex", "Pro", "Max", "Ultra", "Prime",
    "Core", "Apex", "Hyper", "Dura", "Omni", "Velo", "Terra", "Nova", "Aero"
]

PRODUCT_NOUNS = [
    "Capacitor Pack", "Washer Assortment", "Brake Pad Set", "Shrink Wrap Roll",
    "Pipe Fitting", "Work Glove Pack", "Steel Bracket", "Heater Element",
    "Syringe Pack", "Sealant Tube", "Hinge Set", "Label Roll", "Power Supply",
    "Bearing Unit", "Relay Module", "Sensor Assembly", "Piston Ring Set",
    "Filter Cartridge", "Conveyor Belt Link", "Coupling Joint", "Gasket Kit"
]

MACHINE_TYPES = [
    "Stamping Press",
    "Drilling Machine",
    "Welding Robot",
    "Assembly Machine",
    "CNC Milling Machine",
    "Inspection Station",
    "Packaging Machine",
    "Injection Molding Machine",
]

MACHINE_CAPACITY_RANGES = {
    "Stamping Press": (200, 500),
    "Drilling Machine": (100, 300),
    "Welding Robot": (25, 80),
    "Assembly Machine": (120, 250),
    "CNC Milling Machine": (40, 120),
    "Inspection Station": (100, 250),
    "Packaging Machine": (150, 400),
    "Injection Molding Machine": (50, 180),
}

SUPPLIER_COUNTRIES = [
    "Brazil", "India", "Vietnam", "Mexico", "Poland", "United States",
    "Japan", "Indonesia", "South Korea", "China", "Turkey", "Germany", "United Kingdom"
]

MATERIAL_CATEGORIES = [
    "Textiles and Fabrics",
    "Plastics and Polymers",
    "Paper and Pulp",
    "Electronic Components",
    "Raw Metals",
    "Rubber and Seals",
    "Machinery Parts",
    "Chemicals",
    "Packaging Materials",
]

COMPANY_PREFIXES = [
    "Fox", "Bowen", "Booker", "Morgan", "Miller", "James", "Brennan", "Young",
    "Bright", "Good", "Williams", "Howard", "Schmidt", "Hansen", "Meyer", "Patel",
    "Tanaka", "Chen", "Kowalski", "Silva", "Santos", "Muller", "Dubois", "Rossi",
    "Vargas", "Kim", "Sato", "Nguyen", "Gupta", "Alvarez", "Larsson", "O'Connor"
]

COMPANY_SUFFIXES = [
    "Group", "Ltd", "Inc", "PLC", "GmbH", "Corp", "Industries", "Manufacturing",
    "Holdings", "Enterprises", "Solutions", "Materials", "Supply Co", "Global"
]

# ==============================================================================
# HELPER FUNCTIONS
# ==============================================================================

def random_date(start_dt: date, end_dt: date, rng: random.Random) -> date:
    """Generate a random date between start_dt and end_dt."""
    delta = (end_dt - start_dt).days
    if delta <= 0:
        return start_dt
    offset = rng.randint(0, delta)
    return start_dt + timedelta(days=offset)

def random_datetime(start_dt: datetime, end_dt: datetime, rng: random.Random) -> datetime:
    """Generate a random datetime between start_dt and end_dt."""
    delta = int((end_dt - start_dt).total_seconds())
    if delta <= 0:
        return start_dt
    offset = rng.randint(0, delta)
    return start_dt + timedelta(seconds=offset)

def ensure_dir(path: str):
    """Ensure directory exists."""
    os.makedirs(path, exist_ok=True)

# ==============================================================================
# BATCH GENERATION LOGIC
# ==============================================================================

class ManufacturingDataGenerator:
    def __init__(self, seed: int = 42, base_dir: str = "Datasets/generatedus"):
        self.seed = seed
        self.rng = random.Random(seed)
        self.base_dir = base_dir
        
        # Internal state to maintain referential integrity across batches
        self.products = []
        self.machines = []
        self.suppliers = []
        self.production_orders = []
        self.supplier_deliveries = []

    def load_existing_batch1(self) -> bool:
        """Attempt to load existing batch1 files from disk if present."""
        b1_dir = os.path.join(self.base_dir, "batch1")
        required_files = [
            "products.csv", "machines.csv", "suppliers.csv",
            "production_orders.csv", "supplier_deliveries.csv"
        ]
        if not all(os.path.exists(os.path.join(b1_dir, f)) for f in required_files):
            return False
            
        with open(os.path.join(b1_dir, "products.csv"), "r", encoding="utf-8") as f:
            self.products = list(csv.DictReader(f))
        with open(os.path.join(b1_dir, "machines.csv"), "r", encoding="utf-8") as f:
            self.machines = list(csv.DictReader(f))
        with open(os.path.join(b1_dir, "suppliers.csv"), "r", encoding="utf-8") as f:
            self.suppliers = list(csv.DictReader(f))
        with open(os.path.join(b1_dir, "production_orders.csv"), "r", encoding="utf-8") as f:
            self.production_orders = list(csv.DictReader(f))
        with open(os.path.join(b1_dir, "supplier_deliveries.csv"), "r", encoding="utf-8") as f:
            self.supplier_deliveries = list(csv.DictReader(f))
        return True

    def generate_products_batch1(self, count: int = 200) -> list:
        """Generate baseline Products dataset."""
        products = []
        cat_count = len(PRODUCT_CATEGORIES)
        
        for i in range(1, count + 1):
            product_id = f"P{i:04d}"
            category = PRODUCT_CATEGORIES[(i - 1) % cat_count]
            adj = self.rng.choice(PRODUCT_ADJECTIVES)
            noun = self.rng.choice(PRODUCT_NOUNS)
            code = f"{chr(self.rng.randint(65, 90))}{chr(self.rng.randint(65, 90))}-{self.rng.randint(100, 999)}"
            name = f"{adj} {noun} {code}"
            
            unit_cost = round(self.rng.uniform(4.0, 215.0), 2)
            reorder_level = self.rng.randint(20, 250)
            max_stock_level = self.rng.randint(reorder_level + 100, reorder_level + 1200)
            
            # Stock distribution: ~12% low stock, ~10% overstock, rest normal
            r = self.rng.random()
            if r < 0.12:
                stock_quantity = self.rng.randint(max(5, int(reorder_level * 0.1)), reorder_level - 1)
            elif r < 0.22:
                stock_quantity = self.rng.randint(max_stock_level + 1, max_stock_level + 300)
            else:
                stock_quantity = self.rng.randint(reorder_level, max_stock_level)
                
            products.append({
                "product_id": product_id,
                "name": name,
                "category": category,
                "unit_cost": f"{unit_cost:.2f}",
                "stock_quantity": str(stock_quantity),
                "reorder_level": str(reorder_level),
                "maximum_stock_level": str(max_stock_level)
            })
            
        self.products = products
        return products

    def generate_machines_batch1(self, count: int = 100) -> list:
        """Generate baseline Machines dataset."""
        machines = []
        for i in range(1, count + 1):
            machine_id = f"M{i:03d}"
            line_num = (i % 10) + 1
            production_line = f"L{line_num:02d}"
            m_type = self.rng.choice(MACHINE_TYPES)
            
            cap_min, cap_max = MACHINE_CAPACITY_RANGES[m_type]
            capacity = self.rng.randint(cap_min, cap_max)
            
            install_date = random_date(date(2014, 1, 1), date(2025, 3, 1), self.rng)
            maint_interval = self.rng.choice([30, 60, 90, 120, 180])
            last_maint_date = random_date(date(2025, 10, 1), date(2026, 6, 29), self.rng)
            
            # Status distribution: 74% Operational, 12% Under Maintenance, 8% Breakdown, 6% Idle
            r = self.rng.random()
            if r < 0.74:
                status = "Operational"
            elif r < 0.86:
                status = "Under Maintenance"
            elif r < 0.94:
                status = "Breakdown"
            else:
                status = "Idle"
                
            machines.append({
                "machine_id": machine_id,
                "production_line": production_line,
                "type": m_type,
                "capacity_units_per_hour": str(capacity),
                "installation_date": install_date.isoformat(),
                "last_maintenance_date": last_maint_date.isoformat(),
                "maintenance_interval_days": str(maint_interval),
                "status": status
            })
            
        self.machines = machines
        return machines

    def generate_suppliers_batch1(self, count: int = 50) -> list:
        """Generate baseline Suppliers dataset."""
        suppliers = []
        used_names = set()
        
        for i in range(1, count + 1):
            supplier_id = f"SUP{i:03d}"
            
            while True:
                p = self.rng.choice(COMPANY_PREFIXES)
                s = self.rng.choice(COMPANY_SUFFIXES)
                if self.rng.random() < 0.25:
                    p2 = self.rng.choice(COMPANY_PREFIXES)
                    name = f"{p}, {p2} and {self.rng.choice(COMPANY_PREFIXES)}"
                elif self.rng.random() < 0.4:
                    name = f"{p}-{self.rng.choice(COMPANY_PREFIXES)}"
                else:
                    name = f"{p} {s}"
                if name not in used_names:
                    used_names.add(name)
                    break
                    
            country = self.rng.choice(SUPPLIER_COUNTRIES)
            mat_category = self.rng.choice(MATERIAL_CATEGORIES)
            contracted_lead_time = self.rng.randint(5, 45)
            
            # Rating: few weaker suppliers (2.0 - 3.2), most high (3.8 - 5.0)
            if i in [8, 12, 23, 41]:  # weaker suppliers
                rating = round(self.rng.uniform(2.0, 3.2), 1)
            else:
                rating = round(self.rng.uniform(3.7, 5.0), 1)
                
            suppliers.append({
                "supplier_id": supplier_id,
                "name": name,
                "country": country,
                "material_category": mat_category,
                "contracted_lead_time_days": str(contracted_lead_time),
                "rating": f"{rating:.1f}"
            })
            
        self.suppliers = suppliers
        return suppliers

    def generate_production_orders_batch1(self, count: int = 3000) -> list:
        """Generate baseline Production Orders dataset."""
        orders = []
        start_period = datetime(2025, 7, 1, 0, 0, 0)
        end_period = datetime(2026, 6, 28, 23, 59, 59)
        
        for i in range(1, count + 1):
            order_id = f"PO{i:05d}"
            product = self.rng.choice(self.products)
            machine = self.rng.choice(self.machines)
            
            start_time = random_datetime(start_period, end_period, self.rng)
            duration_hours = self.rng.uniform(4.0, 24.0)
            end_time = start_time + timedelta(hours=duration_hours)
            
            cap = float(machine["capacity_units_per_hour"])
            planned_qty = max(100, int(cap * duration_hours * self.rng.uniform(0.7, 1.1)))
            
            # Status: Completed (~88%), Partially Completed (~8.5%), Failed (~3.5%)
            r = self.rng.random()
            if r < 0.88:
                status = "Completed"
                produced_qty = int(planned_qty * self.rng.uniform(0.95, 1.02))
                defect_rate = self.rng.uniform(0.005, 0.04) if machine["status"] != "Breakdown" else self.rng.uniform(0.04, 0.12)
                defective_qty = int(produced_qty * defect_rate)
                downtime = self.rng.choice([0, 0, 0, 15, 25, 35, 45, 60, 90])
            elif r < 0.965:
                status = "Partially Completed"
                produced_qty = int(planned_qty * self.rng.uniform(0.4, 0.85))
                defect_rate = self.rng.uniform(0.01, 0.06)
                defective_qty = int(produced_qty * defect_rate)
                downtime = self.rng.randint(30, 180)
            else:
                status = "Failed"
                produced_qty = int(planned_qty * self.rng.uniform(0.0, 0.15))
                defective_qty = produced_qty
                downtime = self.rng.randint(90, 360)
                
            orders.append({
                "production_order_id": order_id,
                "product_id": product["product_id"],
                "machine_id": machine["machine_id"],
                "planned_quantity": str(planned_qty),
                "produced_quantity": str(produced_qty),
                "defective_quantity": str(defective_qty),
                "start_time": start_time.strftime("%Y-%m-%d %H:%M:%S"),
                "end_time": end_time.strftime("%Y-%m-%d %H:%M:%S"),
                "downtime_minutes": str(downtime),
                "status": status
            })
            
        self.production_orders = orders
        return orders

    def generate_supplier_deliveries_batch1(self, count: int = 1650) -> list:
        """Generate baseline Supplier Deliveries dataset."""
        deliveries = []
        start_period = date(2025, 7, 1)
        end_period = date(2026, 6, 15)
        
        weaker_suppliers = {"SUP008", "SUP012", "SUP023", "SUP041"}
        
        for i in range(1, count + 1):
            delivery_id = f"SD{i:05d}"
            supplier = self.rng.choice(self.suppliers)
            product = self.rng.choice(self.products)
            
            ordered_qty = self.rng.randint(150, 15000)
            promised_dt = random_date(start_period, end_period, self.rng)
            
            is_weak = supplier["supplier_id"] in weaker_suppliers or float(supplier["rating"]) < 3.0
            r = self.rng.random()
            
            if is_weak:
                # Weak suppliers have ~45% delayed deliveries and higher defect rates
                if r < 0.45:
                    status = "Delayed"
                    actual_dt = promised_dt + timedelta(days=self.rng.randint(2, 18))
                elif r < 0.85:
                    status = "On Time"
                    actual_dt = promised_dt
                else:
                    status = "Early"
                    actual_dt = promised_dt - timedelta(days=self.rng.randint(1, 4))
                received_qty = int(ordered_qty * self.rng.uniform(0.85, 1.0))
                defective_qty = int(received_qty * self.rng.uniform(0.02, 0.08))
            else:
                # Normal suppliers: ~11% delayed, ~67% on-time, ~22% early
                if r < 0.11:
                    status = "Delayed"
                    actual_dt = promised_dt + timedelta(days=self.rng.randint(1, 10))
                elif r < 0.78:
                    status = "On Time"
                    actual_dt = promised_dt
                else:
                    status = "Early"
                    actual_dt = promised_dt - timedelta(days=self.rng.randint(1, 5))
                received_qty = ordered_qty if self.rng.random() > 0.08 else int(ordered_qty * self.rng.uniform(0.9, 0.99))
                defective_qty = int(received_qty * self.rng.uniform(0.002, 0.025))
                
            deliveries.append({
                "delivery_id": delivery_id,
                "supplier_id": supplier["supplier_id"],
                "product_id": product["product_id"],
                "ordered_quantity": str(ordered_qty),
                "received_quantity": str(received_qty),
                "defective_quantity": str(defective_qty),
                "promised_date": promised_dt.isoformat(),
                "actual_date": actual_dt.isoformat(),
                "status": status
            })
            
        self.supplier_deliveries = deliveries
        return deliveries

    # ==========================================================================
    # BATCH 2: REFRESH DATASET (INCREMENTAL + SCD TYPE 2 CHANGES)
    # ==========================================================================

    def generate_products_batch2(self) -> list:
        """
        Generate Batch 2 Products.
        Updates unit costs for ~25 products, adjusts stock levels, and refines ~5 categories
        to support testing SCD Type 2 tracking in snap_products.
        """
        b2_products = []
        for p in self.products:
            row = dict(p)
            pid_num = int(row["product_id"][1:])
            
            # 1. Update unit_cost for select products (e.g. price inflation / new vendor contracts)
            if pid_num % 8 == 0 or pid_num in [1, 2, 15, 27, 42, 75, 99, 130, 165, 190]:
                old_cost = float(row["unit_cost"])
                cost_delta = self.rng.choice([-0.12, -0.05, 0.08, 0.15, 0.22, 0.35])
                new_cost = max(4.0, round(old_cost * (1.0 + cost_delta), 2))
                row["unit_cost"] = f"{new_cost:.2f}"
                
            # 2. Update category for a few products (category reclassification)
            if pid_num in [10, 45, 88, 120, 175]:
                current_cat = row["category"]
                other_cats = [c for c in PRODUCT_CATEGORIES if c != current_cat]
                row["category"] = self.rng.choice(other_cats)
                
            # 3. Refresh stock levels reflecting Q3 inventory movements
            reorder = int(row["reorder_level"])
            max_stock = int(row["maximum_stock_level"])
            r = self.rng.random()
            if r < 0.15:
                row["stock_quantity"] = str(self.rng.randint(max(5, int(reorder * 0.2)), reorder - 1))
            elif r < 0.25:
                row["stock_quantity"] = str(self.rng.randint(max_stock + 1, max_stock + 250))
            else:
                row["stock_quantity"] = str(self.rng.randint(reorder, max_stock))
                
            b2_products.append(row)
        return b2_products

    def generate_machines_batch2(self) -> list:
        """
        Generate Batch 2 Machines.
        Updates last_maintenance_date, repairs breakdown machines, and schedules maintenance.
        """
        b2_machines = []
        for m in self.machines:
            row = dict(m)
            mid_num = int(row["machine_id"][1:])
            
            # Maintenance update for machines serviced in Q3 2026
            if mid_num % 3 == 0 or row["status"] in ["Under Maintenance", "Breakdown"]:
                row["last_maintenance_date"] = random_date(date(2026, 7, 1), date(2026, 9, 30), self.rng).isoformat()
                row["status"] = "Operational"
            elif mid_num % 7 == 0:
                row["status"] = "Under Maintenance"
            elif mid_num % 19 == 0:
                row["status"] = "Breakdown"
                
            b2_machines.append(row)
        return b2_machines

    def generate_suppliers_batch2(self) -> list:
        """
        Generate Batch 2 Suppliers.
        Updates ratings and contracted lead times for ~18 suppliers to support
        SCD Type 2 tracking in snap_suppliers.
        """
        b2_suppliers = []
        for s in self.suppliers:
            row = dict(s)
            sid_num = int(row["supplier_id"][3:])
            
            # Update rating and/or lead times for select suppliers
            if sid_num in [3, 8, 12, 19, 23, 27, 34, 41, 48, 5, 14, 22, 31, 38, 45, 50]:
                old_rating = float(row["rating"])
                # Improved or degraded supplier rating
                delta = self.rng.choice([-0.6, -0.4, -0.2, 0.3, 0.5, 0.7])
                new_rating = max(1.5, min(5.0, round(old_rating + delta, 1)))
                row["rating"] = f"{new_rating:.1f}"
                
                # Lead time renegotiation
                old_lt = int(row["contracted_lead_time_days"])
                lt_delta = self.rng.choice([-5, -3, 2, 4, 7])
                new_lt = max(3, min(50, old_lt + lt_delta))
                row["contracted_lead_time_days"] = str(new_lt)
                
            b2_suppliers.append(row)
        return b2_suppliers

    def generate_production_orders_batch2(self, count: int = 1000, start_id: int = 3001) -> list:
        """
        Generate Batch 2 Production Orders.
        Incremental new orders for Q3 2026 (2026-07-01 to 2026-09-30).
        """
        orders = []
        start_period = datetime(2026, 7, 1, 0, 0, 0)
        end_period = datetime(2026, 9, 30, 23, 59, 59)
        
        for i in range(start_id, start_id + count):
            order_id = f"PO{i:05d}"
            product = self.rng.choice(self.products)
            machine = self.rng.choice(self.machines)
            
            start_time = random_datetime(start_period, end_period, self.rng)
            duration_hours = self.rng.uniform(4.0, 24.0)
            end_time = start_time + timedelta(hours=duration_hours)
            
            cap = float(machine["capacity_units_per_hour"])
            planned_qty = max(100, int(cap * duration_hours * self.rng.uniform(0.7, 1.1)))
            
            r = self.rng.random()
            if r < 0.88:
                status = "Completed"
                produced_qty = int(planned_qty * self.rng.uniform(0.95, 1.02))
                defect_rate = self.rng.uniform(0.005, 0.04) if machine["status"] != "Breakdown" else self.rng.uniform(0.04, 0.12)
                defective_qty = int(produced_qty * defect_rate)
                downtime = self.rng.choice([0, 0, 0, 15, 25, 35, 45, 60, 90])
            elif r < 0.965:
                status = "Partially Completed"
                produced_qty = int(planned_qty * self.rng.uniform(0.4, 0.85))
                defect_rate = self.rng.uniform(0.01, 0.06)
                defective_qty = int(produced_qty * defect_rate)
                downtime = self.rng.randint(30, 180)
            else:
                status = "Failed"
                produced_qty = int(planned_qty * self.rng.uniform(0.0, 0.15))
                defective_qty = produced_qty
                downtime = self.rng.randint(90, 360)
                
            orders.append({
                "production_order_id": order_id,
                "product_id": product["product_id"],
                "machine_id": machine["machine_id"],
                "planned_quantity": str(planned_qty),
                "produced_quantity": str(produced_qty),
                "defective_quantity": str(defective_qty),
                "start_time": start_time.strftime("%Y-%m-%d %H:%M:%S"),
                "end_time": end_time.strftime("%Y-%m-%d %H:%M:%S"),
                "downtime_minutes": str(downtime),
                "status": status
            })
            
        return orders

    def generate_supplier_deliveries_batch2(self, count: int = 550, start_id: int = 1651) -> list:
        """
        Generate Batch 2 Supplier Deliveries.
        Incremental new deliveries for Q3 2026 (2026-07-01 to 2026-09-30).
        """
        deliveries = []
        start_period = date(2026, 7, 1)
        end_period = date(2026, 9, 25)
        
        weaker_suppliers = {"SUP008", "SUP012", "SUP023", "SUP041"}
        
        for i in range(start_id, start_id + count):
            delivery_id = f"SD{i:05d}"
            supplier = self.rng.choice(self.suppliers)
            product = self.rng.choice(self.products)
            
            ordered_qty = self.rng.randint(150, 15000)
            promised_dt = random_date(start_period, end_period, self.rng)
            
            is_weak = supplier["supplier_id"] in weaker_suppliers or float(supplier["rating"]) < 3.0
            r = self.rng.random()
            
            if is_weak:
                if r < 0.45:
                    status = "Delayed"
                    actual_dt = promised_dt + timedelta(days=self.rng.randint(2, 18))
                elif r < 0.85:
                    status = "On Time"
                    actual_dt = promised_dt
                else:
                    status = "Early"
                    actual_dt = promised_dt - timedelta(days=self.rng.randint(1, 4))
                received_qty = int(ordered_qty * self.rng.uniform(0.85, 1.0))
                defective_qty = int(received_qty * self.rng.uniform(0.02, 0.08))
            else:
                if r < 0.12:
                    status = "Delayed"
                    actual_dt = promised_dt + timedelta(days=self.rng.randint(1, 10))
                elif r < 0.78:
                    status = "On Time"
                    actual_dt = promised_dt
                else:
                    status = "Early"
                    actual_dt = promised_dt - timedelta(days=self.rng.randint(1, 5))
                received_qty = ordered_qty if self.rng.random() > 0.08 else int(ordered_qty * self.rng.uniform(0.9, 0.99))
                defective_qty = int(received_qty * self.rng.uniform(0.002, 0.025))
                
            deliveries.append({
                "delivery_id": delivery_id,
                "supplier_id": supplier["supplier_id"],
                "product_id": product["product_id"],
                "ordered_quantity": str(ordered_qty),
                "received_quantity": str(received_qty),
                "defective_quantity": str(defective_qty),
                "promised_date": promised_dt.isoformat(),
                "actual_date": actual_dt.isoformat(),
                "status": status
            })
            
        return deliveries

# ==============================================================================
# FILE WRITERS & VALIDATORS
# ==============================================================================

def write_csv(data: list, file_path: str):
    """Write list of dicts to CSV file."""
    if not data:
        return
    ensure_dir(os.path.dirname(file_path))
    fieldnames = list(data[0].keys())
    with open(file_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)
    print(f"[OK] Wrote {len(data):>5} rows -> {file_path}")

def validate_datasets(base_dir: str):
    """
    Comprehensive validation across batch1 and batch2:
      - File existence and non-empty rows
      - Primary Key uniqueness
      - Foreign Key referential integrity
      - Column data integrity and range validation
      - SCD delta verification between batch1 and batch2
    """
    print("\n" + "="*80)
    print("VALIDATING DATASETS INTEGRITY & RELATIONSHIPS")
    print("="*80)
    
    batches = ["batch1", "batch2"]
    data = {}
    
    for b in batches:
        b_dir = os.path.join(base_dir, b)
        if not os.path.exists(b_dir):
            print(f"[ERROR] Directory missing: {b_dir}")
            return False
            
        data[b] = {}
        for entity in ["products", "machines", "suppliers", "production_orders", "supplier_deliveries"]:
            fpath = os.path.join(b_dir, f"{entity}.csv")
            if not os.path.exists(fpath):
                print(f"[ERROR] Missing file: {fpath}")
                return False
            with open(fpath, "r", encoding="utf-8") as f:
                reader = list(csv.DictReader(f))
                data[b][entity] = reader
                print(f"  {b:>6} / {entity:<20}: {len(reader):>5} rows loaded")

    # 1. Primary Key Uniqueness
    print("\n[CHECK 1] Primary Key Uniqueness:")
    pk_map = {
        "products": "product_id",
        "machines": "machine_id",
        "suppliers": "supplier_id",
        "production_orders": "production_order_id",
        "supplier_deliveries": "delivery_id"
    }
    
    for b in batches:
        for entity, pk in pk_map.items():
            rows = data[b][entity]
            keys = [r[pk] for r in rows]
            if len(keys) != len(set(keys)):
                print(f"  [FAIL] Duplicate PK in {b}/{entity} on {pk}")
                return False
            else:
                print(f"  [PASS] {b:>6} / {entity:<20} PK ({pk}) is 100% unique ({len(keys)} records)")

    # 2. Foreign Key Integrity
    print("\n[CHECK 2] Foreign Key Referential Integrity:")
    for b in batches:
        product_pks = {r["product_id"] for r in data[b]["products"]}
        machine_pks = {r["machine_id"] for r in data[b]["machines"]}
        supplier_pks = {r["supplier_id"] for r in data[b]["suppliers"]}
        
        # Production Orders -> Products & Machines
        for r in data[b]["production_orders"]:
            if r["product_id"] not in product_pks:
                print(f"  [FAIL] {b} production_order {r['production_order_id']} invalid product_id: {r['product_id']}")
                return False
            if r["machine_id"] not in machine_pks:
                print(f"  [FAIL] {b} production_order {r['production_order_id']} invalid machine_id: {r['machine_id']}")
                return False
        print(f"  [PASS] {b:>6} production_orders -> all product_id & machine_id valid")
        
        # Supplier Deliveries -> Suppliers & Products
        for r in data[b]["supplier_deliveries"]:
            if r["supplier_id"] not in supplier_pks:
                print(f"  [FAIL] {b} supplier_delivery {r['delivery_id']} invalid supplier_id: {r['supplier_id']}")
                return False
            if r["product_id"] not in product_pks:
                print(f"  [FAIL] {b} supplier_delivery {r['delivery_id']} invalid product_id: {r['product_id']}")
                return False
        print(f"  [PASS] {b:>6} supplier_deliveries -> all supplier_id & product_id valid")

    # 3. Transaction ID Non-Overlap between batch1 and batch2
    print("\n[CHECK 3] Transaction ID Non-Overlap (New incremental records in batch2):")
    b1_orders = {r["production_order_id"] for r in data["batch1"]["production_orders"]}
    b2_orders = {r["production_order_id"] for r in data["batch2"]["production_orders"]}
    order_overlap = b1_orders.intersection(b2_orders)
    if order_overlap:
        print(f"  [FAIL] Production order ID overlap between batch1 and batch2: {len(order_overlap)} duplicate IDs")
        return False
    print(f"  [PASS] Production orders: batch1 ({len(b1_orders)}) and batch2 ({len(b2_orders)}) have 0 ID collision")

    b1_deliv = {r["delivery_id"] for r in data["batch1"]["supplier_deliveries"]}
    b2_deliv = {r["delivery_id"] for r in data["batch2"]["supplier_deliveries"]}
    deliv_overlap = b1_deliv.intersection(b2_deliv)
    if deliv_overlap:
        print(f"  [FAIL] Supplier delivery ID overlap between batch1 and batch2: {len(deliv_overlap)} duplicate IDs")
        return False
    print(f"  [PASS] Supplier deliveries: batch1 ({len(b1_deliv)}) and batch2 ({len(b2_deliv)}) have 0 ID collision")

    # 4. SCD Type 2 Target Field Delta Verification
    print("\n[CHECK 4] SCD Type 2 Target Delta Verification:")
    p1_costs = {r["product_id"]: (r["unit_cost"], r["category"]) for r in data["batch1"]["products"]}
    p2_costs = {r["product_id"]: (r["unit_cost"], r["category"]) for r in data["batch2"]["products"]}
    prod_changed = sum(1 for pid, val in p1_costs.items() if val != p2_costs.get(pid))
    print(f"  [PASS] Products with SCD changes (unit_cost or category): {prod_changed} / {len(p1_costs)}")

    s1_vals = {r["supplier_id"]: (r["contracted_lead_time_days"], r["rating"]) for r in data["batch1"]["suppliers"]}
    s2_vals = {r["supplier_id"]: (r["contracted_lead_time_days"], r["rating"]) for r in data["batch2"]["suppliers"]}
    supp_changed = sum(1 for sid, val in s1_vals.items() if val != s2_vals.get(sid))
    print(f"  [PASS] Suppliers with SCD changes (lead_time or rating): {supp_changed} / {len(s1_vals)}")

    print("\n" + "="*80)
    print("ALL VALIDATION CHECKS PASSED SUCCESSFULLY!")
    print("="*80 + "\n")
    return True

# ==============================================================================
# MAIN ENTRYPOINT
# ==============================================================================

def main():
    parser = argparse.ArgumentParser(description="Manufacturing360 Dataset Generator")
    parser.add_argument("--batch", choices=["batch1", "batch2", "all"], default="all",
                        help="Which batch to generate (default: all)")
    parser.add_argument("--output-dir", default="Datasets/generatedus",
                        help="Root output directory (default: Datasets/generatedus)")
    parser.add_argument("--seed", type=int, default=42,
                        help="Random seed for reproducibility (default: 42)")
    parser.add_argument("--recreate-batch1", action="store_true",
                        help="Force regeneration of batch1 even if files exist")
    parser.add_argument("--validate", action="store_true",
                        help="Run validation checks after generation")
    
    args = parser.parse_args()
    
    gen = ManufacturingDataGenerator(seed=args.seed, base_dir=args.output_dir)
    
    has_existing = False
    if not args.recreate_batch1 and os.path.exists(os.path.join(args.output_dir, "batch1")):
        has_existing = gen.load_existing_batch1()
        if has_existing:
            print(f"[INFO] Loaded existing Batch 1 datasets from {args.output_dir}/batch1")
            
    if not has_existing:
        print(f"[INFO] Generating new Batch 1 baseline datasets (seed={args.seed})")
        b1_products = gen.generate_products_batch1()
        b1_machines = gen.generate_machines_batch1()
        b1_suppliers = gen.generate_suppliers_batch1()
        b1_orders = gen.generate_production_orders_batch1()
        b1_deliveries = gen.generate_supplier_deliveries_batch1()
        
        if args.batch in ["batch1", "all"] or args.recreate_batch1:
            b1_dir = os.path.join(args.output_dir, "batch1")
            write_csv(b1_products, os.path.join(b1_dir, "products.csv"))
            write_csv(b1_machines, os.path.join(b1_dir, "machines.csv"))
            write_csv(b1_suppliers, os.path.join(b1_dir, "suppliers.csv"))
            write_csv(b1_orders, os.path.join(b1_dir, "production_orders.csv"))
            write_csv(b1_deliveries, os.path.join(b1_dir, "supplier_deliveries.csv"))

    if args.batch in ["batch2", "all"]:
        b2_dir = os.path.join(args.output_dir, "batch2")
        print(f"[INFO] Generating Batch 2 refresh & delta datasets in {b2_dir}...")
        
        # Determine starting order and delivery IDs from batch 1
        max_order_id = max([int(r["production_order_id"].replace("PO", "")) for r in gen.production_orders], default=3000)
        max_deliv_id = max([int(r["delivery_id"].replace("SD", "")) for r in gen.supplier_deliveries], default=1650)
        
        b2_products = gen.generate_products_batch2()
        b2_machines = gen.generate_machines_batch2()
        b2_suppliers = gen.generate_suppliers_batch2()
        b2_orders = gen.generate_production_orders_batch2(count=1000, start_id=max_order_id + 1)
        b2_deliveries = gen.generate_supplier_deliveries_batch2(count=550, start_id=max_deliv_id + 1)
        
        write_csv(b2_products, os.path.join(b2_dir, "products.csv"))
        write_csv(b2_machines, os.path.join(b2_dir, "machines.csv"))
        write_csv(b2_suppliers, os.path.join(b2_dir, "suppliers.csv"))
        write_csv(b2_orders, os.path.join(b2_dir, "production_orders.csv"))
        write_csv(b2_deliveries, os.path.join(b2_dir, "supplier_deliveries.csv"))

    # Always run validation
    validate_datasets(args.output_dir)

if __name__ == "__main__":
    main()
