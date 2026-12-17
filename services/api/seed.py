#!/usr/bin/env python3
"""
HealthCore — Supplier Seeder.

Loads initial supplier data into TinyDB.
Designed to be executed with:  uv run python seed.py  (from services/api/)
Also works with:               uv run seed.py
Also works with:               uv run -m seed

If the database already has data, the seeder skips insertion
to avoid creating duplicates.
"""

import sys
import os

# Ensure the project root is on the path so we can import app modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import suppliers_table, is_empty, SupplierQuery
from app.models.suppliers import (
    SupplierDocument,
    SupplierCreate,
    SupplierCategory,
    SupplierStatus,
)


# ── Initial suppliers (aligned with HealthCore's healthcare procurement) ──

INITIAL_SUPPLIERS: list[dict] = [
    {
        "name": "MedSupply Texas LLC",
        "country": "US",
        "categories": [SupplierCategory.MEDICAL_SUPPLIES],
        "rate": 250.00,
        "status": SupplierStatus.ACTIVE,
    },
    {
        "name": "PharmaCare Solutions",
        "country": "US",
        "categories": [SupplierCategory.PHARMACEUTICALS],
        "rate": 480.00,
        "status": SupplierStatus.ACTIVE,
    },
    {
        "name": "HealthTech Equipment",
        "country": "US",
        "categories": [SupplierCategory.MEDICAL_EQUIPMENT],
        "rate": 1200.00,
        "status": SupplierStatus.ACTIVE,
    },
    {
        "name": "CloudMed IT Services",
        "country": "UK",
        "categories": [SupplierCategory.IT_SERVICES],
        "rate": 350.00,
        "status": SupplierStatus.ACTIVE,
    },
    {
        "name": "OfficePro Admin Supplies",
        "country": "US",
        "categories": [SupplierCategory.ADMINISTRATIVE],
        "rate": 85.00,
        "status": SupplierStatus.ACTIVE,
    },
    {
        "name": "UK Pharma Distributors",
        "country": "UK",
        "categories": [SupplierCategory.PHARMACEUTICALS],
        "rate": 420.00,
        "status": SupplierStatus.ACTIVE,
    },
    {
        "name": "GlobalScan Imaging",
        "country": "US",
        "categories": [SupplierCategory.MEDICAL_EQUIPMENT, SupplierCategory.IT_SERVICES],
        "rate": 950.00,
        "status": SupplierStatus.SUSPENDED,
    },
    {
        "name": "London Medical Supplies",
        "country": "UK",
        "categories": [SupplierCategory.MEDICAL_SUPPLIES],
        "rate": 195.00,
        "status": SupplierStatus.ACTIVE,
    },
    {
        "name": "Atlantic Healthcare IT",
        "country": "US",
        "categories": [SupplierCategory.IT_SERVICES],
        "rate": 600.00,
        "status": SupplierStatus.ACTIVE,
    },
    {
        "name": "CleanCare Administrative",
        "country": "UK",
        "categories": [SupplierCategory.ADMINISTRATIVE],
        "rate": 65.00,
        "status": SupplierStatus.SUSPENDED,
    },
    {
        "name": "Florida Pharma Group",
        "country": "US",
        "categories": [SupplierCategory.PHARMACEUTICALS],
        "rate": 510.00,
        "status": SupplierStatus.ACTIVE,
    },
    {
        "name": "Manchester MedEquipment",
        "country": "UK",
        "categories": [SupplierCategory.MEDICAL_EQUIPMENT],
        "rate": 875.00,
        "status": SupplierStatus.ACTIVE,
    },
]


# ── Initial medical supply products (suppliers match INITIAL_SUPPLIERS) ──

INITIAL_PRODUCTS: list[dict] = [
    {"name": "Nitrile Examination Gloves (M)", "sku": "MS-GLV-NIT-M", "unit": "box of 100", "category": "medical_supplies", "supplier": "MedSupply Texas LLC", "min_stock": 40, "current_stock": 120},
    {"name": "Disposable Syringe 5 ml", "sku": "MS-SYR-5ML", "unit": "box of 100", "category": "medical_supplies", "supplier": "London Medical Supplies", "min_stock": 30, "current_stock": 25},
    {"name": "Sterile Gauze Pads 10x10 cm", "sku": "MS-GZE-1010", "unit": "pack of 50", "category": "medical_supplies", "supplier": "MedSupply Texas LLC", "min_stock": 20, "current_stock": 0},
    {"name": "Paracetamol 500 mg", "sku": "PH-PCM-500", "unit": "box of 24", "category": "pharmaceuticals", "supplier": "PharmaCare Solutions", "min_stock": 50, "current_stock": 200},
    {"name": "Amoxicillin 500 mg", "sku": "PH-AMX-500", "unit": "box of 21", "category": "pharmaceuticals", "supplier": "UK Pharma Distributors", "min_stock": 30, "current_stock": 35},
    {"name": "Digital Thermometer", "sku": "ME-THM-DIG", "unit": "unit", "category": "medical_equipment", "supplier": "HealthTech Equipment", "min_stock": 10, "current_stock": 18},
    {"name": "Patient Intake Forms", "sku": "AD-FRM-INT", "unit": "pack of 500", "category": "administrative", "supplier": "OfficePro Admin Supplies", "min_stock": 5, "current_stock": 12},
]


def seed_products() -> None:
    """Load initial inventory products if the products table is empty."""
    from app.db.tinydb import get_table
    from app.models.inventory import ProductCreate
    from app.routers.inventory import PRODUCTS_TABLE

    table = get_table(PRODUCTS_TABLE)
    if len(table) > 0:
        print(f"Inventory already contains {len(table)} products. Skipping seed.")
        return
    for data in INITIAL_PRODUCTS:
        table.insert(ProductCreate(**data).model_dump(mode="json"))
    print(f"✅ Inventory seeding complete. {len(INITIAL_PRODUCTS)} product(s) inserted.")


def main() -> None:
    """Run the seeder: load initial suppliers if the database is empty."""
    seed_products()
    try:
        if not is_empty():
            print(f"Database already contains {len(suppliers_table)} suppliers. Skipping seed.")
            return
    except Exception:
        print("ERROR: Could not read the supplier database.", file=sys.stderr)
        raise SystemExit(1)

    inserted = 0
    for data in INITIAL_SUPPLIERS:
        # Build a SupplierCreate to validate the data
        try:
            create = SupplierCreate(**data)
        except (ValueError, TypeError) as exc:
            print(f"  WARNING: Skipping supplier with invalid seed data ({type(exc).__name__}).", file=sys.stderr)
            continue

        # Convert to document and insert
        doc = SupplierDocument.from_create(create)
        try:
            doc_id = suppliers_table.insert(doc.model_dump())
        except Exception:
            print("ERROR: Could not write supplier data to the database.", file=sys.stderr)
            raise SystemExit(1)
        inserted += 1
        print(f"  ✓ Inserted '{doc.name}' (ID: {doc_id})")

    print(f"\n✅ Seeding complete. {inserted} supplier(s) inserted.")


if __name__ == "__main__":
    main()