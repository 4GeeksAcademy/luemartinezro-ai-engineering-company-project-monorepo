#!/usr/bin/env python3
"""
HealthCore — Incident Seeder for Performance Testing.

Loads a larger, varied set of incidents into the TinyDB incidents table so
that profiling of endpoint latency produces meaningful numbers — not
single-digit millisecond reads from near-empty tables.

Usage:
    uv run python seed_incidents.py

The seeder is idempotent: it will skip insertion if the incidents table
already has records, unless the FORCE_RELOAD environment variable is set.

Prioritises data quality:
    - Varied categories, branches, origins, and statuses
    - Realistic title/description texts based on HealthCore domain examples
    - Staggered created_at dates (past 6 months)

Expected counts after seeding (excluding existing data):
    - 500 incidents total, distributed realistically across branches
"""

import os
import random
import sys
from datetime import datetime, timedelta, timezone

# Ensure the project root is on the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.db.tinydb import get_table, init_db
from healthcore.validation import (
    Category,
    Status,
    Origin,
    Branch,
    VALID_CATEGORIES,
    VALID_STATUSES,
    VALID_ORIGINS,
    VALID_BRANCHES,
    BRANCH_DISPLAY_LABELS,
)


# ── Seed data ──────────────────────────────────────────────────────────────

# Realistic title templates per category (no patient-identifying data)
CATEGORY_TITLES: dict[str, list[str]] = {
    "clinical_equipment": [
        "Blood pressure monitor malfunction in exam room 3",
        "ECG machine calibration error detected",
        "Infusion pump battery failure",
        "X-ray processor chemical temperature out of range",
        "Defibrillator failed self-test routine",
        "Patient scale weight discrepancy over 0.5 kg",
        "Otoscope light source burned out",
        "Centrifuge unbalanced operation alert",
        "Ventilator pressure alarm false positive",
        "Thermometer probe cover sensor fault",
    ],
    "it_system": [
        "EHR system timeout during peak hours",
        "Patient portal login failure rate spike",
        "Billing platform integration disconnected",
        "Email delivery delay for lab results",
        "VPN certificate expired for remote access",
        "Printer queue stalled in nurses station B",
        "Scheduling module not syncing with central DB",
        "Password reset flow returning 500 error",
        "Backup job failed on primary domain controller",
        "Legacy system sunset database migration stalled",
    ],
    "billing_error": [
        "Claim rejected — missing modifier code",
        "Duplicate claim submitted for visit ID 4521",
        "Payer contract rate not applied correctly",
        "Co-pay amount mismatch with fee schedule",
        "ICD-10 code not recognised by clearinghouse",
        "EOB line item adjustment not reflected",
        "Write-off threshold exceeded without approval",
        "Claim attachment failed to transmit with batch",
        "Service date outside benefit coverage window",
        "Patient account credited twice for same payment",
    ],
    "compliance_breach": [
        "Unauthorised access attempt on audit log",
        "Shared credentials found on clinic workstation",
        "PHI document printed and left unattended",
        "User session timeout not enforced on kiosk",
        "Data export without business associate agreement",
        "Missing encryption on portable storage device",
        "Access termination delayed 72 hours past departure",
        "Sensitive email sent to external domain by mistake",
        "Improper shredding of administrative documents",
        "Consent form not recorded for new patient pathway",
    ],
    "patient_experience": [
        "Appointment wait time exceeded 45 minutes",
        "No interpreter available for Spanish-speaking patient",
        "Cleanliness concern in waiting area restroom",
        "Difficulty reaching front desk by phone this week",
        "Scheduling delay of 14 days for specialist referral",
        "Parking validation machine out of order",
        "Incorrect directions given within facility",
        "Temperature discomfort reported in lobby area",
        "Clinic signage confusing for first-time visitors",
        "Follow-up call not made within 48-hour window",
    ],
    "staff_issue": [
        "Mandatory training compliance below 70% in department",
        "Overtime cap exceeded for nursing roster this month",
        "Time-off request conflict for holiday period",
        "Staff badge access wrongly deactivated over weekend",
        "Inconsistent shift handover documentation",
        "Confidentiality agreement not signed by new hire",
        "Uniform policy not followed by afternoon shift",
        "Annual leave balance reporting discrepancy",
        "Mandatory fire drill attendance incomplete",
        "Staff satisfaction survey response rate below threshold",
    ],
    "facility_issue": [
        "HVAC unit noise level exceeds comfort threshold in ward B",
        "Water pressure low in staff restroom on floor 2",
        "LED ceiling light flickering in corridor",
        "Fire alarm test not logged for current month",
        "Waste disposal bin at loading bay overflowing",
        "Security gate sensor misaligned at staff entrance",
        "Leak detected under sink in break room",
        "Carpet stain in hallway requires professional cleaning",
        "Temperature log missing for vaccine refrigerator",
        "Emergency exit sign bulb needs replacement",
    ],
    "referral_issue": [
        "Referral document not faxed within 24 hours",
        "Specialist clinic referral status not tracked after 30 days",
        "Referral authorisation number missing from file",
        "Patient referral redirected to wrong department",
        "Referral outcome not communicated to referring clinician",
        "Duplicate referral created — merge required",
        "Referral priority level not set at creation",
        "External referral portal not returning confirmation",
        "Referral attachment exceeds file size limit",
        "Insurance pre-authorisation not linked to referral",
    ],
    "other": [
        "Internal process gap identified during weekly huddle",
        "Supply order not delivered by requested date",
        "Vendor credentialling expired for two contractors",
        "Quarterly report missing data from UK clinics",
        "Inter-department memo not distributed to all staff",
        "Document scanner unavailable during patient registration",
        "Meeting room booking double-scheduled for town hall",
        "Budget variance note required for IT procurement",
        "Policy update not yet published on intranet",
        "New starter workstation not ready on day one",
    ],
}

# Branch weight distribution for realistic spread (sum ~100)
BRANCH_WEIGHTS: dict[str, float] = {
    "central": 0.08,
    "austin_north": 0.07,
    "dallas_uptown": 0.06,
    "houston_med_center": 0.10,
    "san_antonio_west": 0.05,
    "miami_brickell": 0.08,
    "miami_doral": 0.05,
    "orlando_east": 0.06,
    "tampa_bay": 0.07,
    "atlanta_midtown": 0.10,
    "savannah": 0.06,
    "london_city": 0.08,
    "london_west": 0.07,
    "manchester_central": 0.07,
}

ORIGIN_WEIGHTS: dict[str, float] = {
    "customer": 0.50,
    "branch": 0.35,
    "internal": 0.15,
}

STATUS_WEIGHTS: dict[str, float] = {
    "open": 0.25,
    "in_progress": 0.10,
    "resolved": 0.55,
    "discarded": 0.10,
}


def _weighted_choice(options: dict[str, float]) -> str:
    """Pick a key from *options* using the weights as probabilities."""
    choices, weights = zip(*options.items())
    return random.choices(choices, weights=weights, k=1)[0]


def _generate_incident(idx: int, base_date: datetime) -> dict:
    """Generate a single incident document with varied, realistic data."""
    category = _weighted_choice(
        {c: 1.0 for c in VALID_CATEGORIES}
    )
    origin = _weighted_choice(ORIGIN_WEIGHTS)
    branch = _weighted_choice(BRANCH_WEIGHTS)
    status = _weighted_choice(STATUS_WEIGHTS)

    title = random.choice(CATEGORY_TITLES.get(category, CATEGORY_TITLES["other"]))
    description = f"Reported at {branch} via {origin} channel. {title}. Further investigation indicates standard protocol was followed but a note has been added for follow-up review during next operational meeting."

    # Stagger created_at over the past 180 days
    days_ago = random.randint(0, 180)
    created = base_date - timedelta(days=days_ago, hours=random.randint(0, 23))
    created_iso = created.isoformat()

    # updated_at is after created_at
    updated = created + timedelta(
        hours=random.randint(1, 72) if status == "resolved" else random.randint(1, 24)
    )
    updated_iso = updated.isoformat()

    return {
        "title": title,
        "description": description,
        "category": category,
        "status": status,
        "origin": origin,
        "branch": branch,
        "created_at": created_iso,
        "updated_at": updated_iso,
    }


DEPARTMENT_DESCRIPTIONS: dict[str, list[str]] = {
    "clinical_equipment": [
        "Biomedical engineering team notified for calibration check.",
        "Replacement unit ordered — ETA 48 hours.",
        "Unit taken offline for preventive maintenance.",
        "Spare part requested from central supply.",
        "Vendor service ticket opened for warranty repair.",
    ],
    "it_system": [
        "IT team escalated to level 2 support.",
        "Ticket created in service management system.",
        "Root cause identified — DNS cache corruption.",
        "Patch deployed to affected servers overnight.",
        "Monitoring alert threshold adjusted after review.",
    ],
    "billing_error": [
        "Claim reprocessed with correct modifier.",
        "Payer portal updated with corrected amount.",
        "Write-off approved per policy section 4.2.",
        "Audit trail updated for compliance review.",
        "Training note added for coding team.",
    ],
    "compliance_breach": [
        "Claire Whitfield notified for compliance review.",
        "Incident logged in compliance tracking system.",
        "Retraining assigned to relevant staff members.",
        "Policy exception documented with expiration date.",
        "Root cause analysis submitted to legal.",
    ],
    "patient_experience": [
        "Service recovery protocol initiated.",
        "Patient feedback forwarded to clinic manager.",
        "Follow-up call scheduled within 24 hours.",
        "Process improvement logged for quarterly review.",
        "Staff reminded of service standards during huddle.",
    ],
    "staff_issue": [
        "HR notified for formal documentation.",
        "Manager counselling session scheduled.",
        "Policy reminder distributed to department.",
        "Training enrolment confirmed for next cohort.",
        "Record updated in personnel file.",
    ],
    "facility_issue": [
        "Facilities team dispatched for repair.",
        "Work order created in maintenance system.",
        "Service request prioritised for same-day fix.",
        "Vendor contractor scheduled for next visit.",
        "Part ordered and logged in inventory tracker.",
    ],
    "referral_issue": [
        "Referral resent with correct attachment.",
        "Authorisation number obtained and filed.",
        "Duplicate referral merged in the system.",
        "Referral status updated to completed.",
        "Outcome letter sent to referring clinician.",
    ],
    "other": [
        "Forwarded to relevant department for action.",
        "Note added to shared drive for reference.",
        "Item added to next team meeting agenda.",
        "Assigned to operations coordinator for follow-up.",
        "Process documented in knowledge base.",
    ],
}

# ── Seeder ─────────────────────────────────────────────────────────────────


def seed_incidents(count: int = 500) -> int:
    """Insert *count* incidents into the TinyDB incidents table.

    Returns the number of incidents inserted (0 if skipped because the
    table already has data and FORCE_RELOAD is not set).
    """
    init_db()
    table = get_table("incidents")

    # Idempotency check
    force = os.environ.get("FORCE_RELOAD", "").lower() in ("1", "true", "yes")
    existing = len(table)
    if existing > 0 and not force:
        print(
            f"⚠️  Incidents table already has {existing} record(s). "
            f"Skipping seed. Set FORCE_RELOAD=1 to reseed."
        )
        return 0

    if force:
        print(f"🧹 FORCE_RELOAD detected. Removing {existing} existing incident(s)...")
        table.truncate()

    base_date = datetime.now(timezone.utc)

    inserted = 0
    for i in range(1, count + 1):
        doc = _generate_incident(i, base_date)
        doc["id"] = f"SEED-{i:05d}"
        table.insert(doc)
        inserted += 1

    print(f"✅ Seeded {inserted} incidents into the incidents table.")
    return inserted


# ── CLI ────────────────────────────────────────────────────────────────────


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Seed the HealthCore incidents table with realistic test data."
    )
    parser.add_argument(
        "--count",
        type=int,
        default=500,
        help="Number of incidents to generate (default: 500)",
    )
    args = parser.parse_args()

    seed_incidents(count=args.count)