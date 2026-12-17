"""
Seed script — populates Supabase with initial inventory data.

Run: uv run --package api python3 seed_inventory.py

Adds:
  - Medical supplies (products) at various clinic branches.
  - Inbound orders (stock additions).
  - Outbound orders (stock removals).

Usage:
  DATABASE_URL=... uv run --package api python3 seed_inventory.py
"""

from decimal import Decimal

from sqlmodel import Session, select

from app.db.inventory import engine, create_all_tables
from app.models.inventory import InboundOrder, MedicalSupply, OutboundOrder


def seed() -> None:
    """Seed inventory data into Supabase."""
    create_all_tables()

    with Session(engine) as session:
        # ── Check if already seeded ──
        existing = session.exec(select(MedicalSupply).limit(1)).first()
        if existing:
            print("Inventory already seeded. Skipping.")
            return

        # ── Medical Supplies ──
        supplies = [
            MedicalSupply(
                name="Surgical Gloves (Box of 100)",
                sku="SUP-GLOVES-001",
                category="clinical_equipment",
                warehouse="austin_north",
                unit="box",
            ),
            MedicalSupply(
                name="Face Masks (Box of 50)",
                sku="SUP-MASKS-001",
                category="clinical_equipment",
                warehouse="austin_north",
                unit="box",
            ),
            MedicalSupply(
                name="Syringes (Pack of 10)",
                sku="SUP-SYRINGE-001",
                category="clinical_equipment",
                warehouse="dallas_uptown",
                unit="pack",
            ),
            MedicalSupply(
                name="IV Bags (Case of 20)",
                sku="SUP-IVBAG-001",
                category="clinical_equipment",
                warehouse="dallas_uptown",
                unit="case",
            ),
            MedicalSupply(
                name="Bandages (Roll)",
                sku="SUP-BAND-001",
                category="clinical_equipment",
                warehouse="houston_med_center",
                unit="unit",
            ),
            MedicalSupply(
                name="Hand Sanitizer (1L)",
                sku="SUP-SANITIZER-001",
                category="clinical_equipment",
                warehouse="houston_med_center",
                unit="unit",
            ),
            MedicalSupply(
                name="Workstation Monitor",
                sku="IT-MONITOR-001",
                category="it_system",
                warehouse="central",
                unit="unit",
            ),
            MedicalSupply(
                name="Network Switch",
                sku="IT-SWITCH-001",
                category="it_system",
                warehouse="central",
                unit="unit",
            ),
            MedicalSupply(
                name="Printer Paper (Ream)",
                sku="SUP-PAPER-001",
                category="facility_issue",
                warehouse="miami_brickell",
                unit="ream",
            ),
            MedicalSupply(
                name="Examination Table",
                sku="CLIN-TABLE-001",
                category="clinical_equipment",
                warehouse="miami_brickell",
                unit="unit",
            ),
        ]
        for supply in supplies:
            session.add(supply)
        session.commit()

        for supply in supplies:
            session.refresh(supply)

        # ── Inbound Orders ──
        inbound_orders = [
            InboundOrder(
                medical_supply_id=supplies[0].id,
                quantity=Decimal("50"),
                user_uuid="1",
                warehouse="austin_north",
                notes="Initial stock",
            ),
            InboundOrder(
                medical_supply_id=supplies[1].id,
                quantity=Decimal("100"),
                user_uuid="1",
                warehouse="austin_north",
                notes="Initial stock",
            ),
            InboundOrder(
                medical_supply_id=supplies[2].id,
                quantity=Decimal("200"),
                user_uuid="1",
                warehouse="dallas_uptown",
                notes="Initial stock",
            ),
            InboundOrder(
                medical_supply_id=supplies[3].id,
                quantity=Decimal("30"),
                user_uuid="1",
                warehouse="dallas_uptown",
                notes="Initial stock",
            ),
            InboundOrder(
                medical_supply_id=supplies[4].id,
                quantity=Decimal("500"),
                user_uuid="1",
                warehouse="houston_med_center",
                notes="Initial stock",
            ),
            InboundOrder(
                medical_supply_id=supplies[5].id,
                quantity=Decimal("200"),
                user_uuid="1",
                warehouse="houston_med_center",
                notes="Initial stock",
            ),
            InboundOrder(
                medical_supply_id=supplies[6].id,
                quantity=Decimal("15"),
                user_uuid="1",
                warehouse="central",
                notes="Initial stock",
            ),
            InboundOrder(
                medical_supply_id=supplies[7].id,
                quantity=Decimal("5"),
                user_uuid="1",
                warehouse="central",
                notes="Initial stock",
            ),
            InboundOrder(
                medical_supply_id=supplies[8].id,
                quantity=Decimal("100"),
                user_uuid="1",
                warehouse="miami_brickell",
                notes="Initial stock",
            ),
            InboundOrder(
                medical_supply_id=supplies[9].id,
                quantity=Decimal("10"),
                user_uuid="1",
                warehouse="miami_brickell",
                notes="Initial stock",
            ),
        ]
        for order in inbound_orders:
            session.add(order)
        session.commit()

        # ── Outbound Orders ──
        outbound_orders = [
            OutboundOrder(
                medical_supply_id=supplies[0].id,
                quantity=Decimal("5"),
                user_uuid="1",
                warehouse="austin_north",
                notes="Used in surgery",
            ),
            OutboundOrder(
                medical_supply_id=supplies[1].id,
                quantity=Decimal("10"),
                user_uuid="1",
                warehouse="austin_north",
                notes="Distributed to staff",
            ),
            OutboundOrder(
                medical_supply_id=supplies[2].id,
                quantity=Decimal("20"),
                user_uuid="1",
                warehouse="dallas_uptown",
                notes="Patient treatment",
            ),
            OutboundOrder(
                medical_supply_id=supplies[4].id,
                quantity=Decimal("50"),
                user_uuid="1",
                warehouse="houston_med_center",
                notes="Wound care",
            ),
            OutboundOrder(
                medical_supply_id=supplies[8].id,
                quantity=Decimal("10"),
                user_uuid="1",
                warehouse="miami_brickell",
                notes="Administrative use",
            ),
        ]
        for order in outbound_orders:
            session.add(order)
        session.commit()

        print("Seed complete!")
        print(f"  Medical Supplies: {len(supplies)}")
        print(f"  Inbound Orders:   {len(inbound_orders)}")
        print(f"  Outbound Orders:  {len(outbound_orders)}")


if __name__ == "__main__":
    seed()