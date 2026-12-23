
"""Idempotent synthetic operational dataset generator for the five NEXUS demo tenants."""
import random
from uuid import uuid4
from datetime import date, timedelta
from app.models import Organization, IndustryRecord, IndustryRelationship, IndustrySeedRun, AuditLog

# Stored in the database to mark seeded tenants. Do not change it, or demo data is seeded again.
SEED_VERSION = "batch7-v1"
COMPANIES = {
    "nexusbank": {
        "types": [("customer", 30), ("account", 42), ("transaction", 110), ("loan", 24), ("branch", 5)],
        "primary": "customer",
    },
    "technova-solutions": {
        "types": [("client", 18), ("project", 30), ("employee", 42), ("ticket", 88), ("deployment", 24)],
        "primary": "client",
    },
    "swiftmove-logistics": {
        "types": [("shipper", 20), ("shipment", 115), ("vehicle", 24), ("driver", 32), ("warehouse", 8)],
        "primary": "shipper",
    },
    "shopsphere": {
        "types": [("customer", 40), ("product", 65), ("order", 105), ("order_item", 175), ("supplier", 18)],
        "primary": "customer",
    },
    "medicore-healthcare": {
        "types": [("patient", 55), ("appointment", 110), ("provider", 24), ("department", 8), ("invoice", 75)],
        "primary": "patient",
    },
}
FIRST = ["Aarav","Ishita","Vihaan","Anaya","Kabir","Meera","Reyansh","Diya","Arjun","Aadhya","Rohan","Saanvi","Aditya","Myra","Dev","Kiara"]
LAST = ["Sharma","Verma","Patel","Singh","Rao","Gupta","Mehta","Nair","Kapoor","Das","Joshi","Iyer"]
CITIES = ["Raipur","Pune","Bengaluru","Hyderabad","Indore","Mumbai","Nagpur","Delhi","Jaipur","Chennai"]
PRODUCTS = ["Wireless Keyboard","Ergonomic Mouse","USB-C Dock","27-inch Monitor","Noise-Canceling Headset","Portable SSD","Webcam Pro","Laptop Stand"]
STATUSES = ["active","in_progress","completed","pending","under_review","on_hold"]

def _person(rng):
    return f"{rng.choice(FIRST)} {rng.choice(LAST)}"

def _date(rng, days=540):
    return (date(2025, 1, 1) + timedelta(days=rng.randint(0, days))).isoformat()

def _payload(org_slug, kind, i, rng, primary_keys):
    person = _person(rng)
    city = rng.choice(CITIES)
    amount = round(rng.uniform(850, 185000), 2)
    common = {"record_code": f"{org_slug[:3].upper()}-{kind[:3].upper()}-{i:05d}", "region": city, "opened_on": _date(rng)}
    if kind in ("customer","client","shipper","patient"):
        common.update({"contact_name": person, "segment": rng.choice(["SMB","Enterprise","Retail","Priority"]), "city": city,
                       "email": f"contact{i:04d}@example.test", "onboarded_on": _date(rng)})
    elif kind == "account":
        common.update({"account_type": rng.choice(["Savings","Current","Business"]), "currency":"INR",
                       "available_balance": amount*3, "customer_ref": rng.choice(primary_keys)})
    elif kind == "transaction":
        common.update({"transaction_type": rng.choice(["NEFT","UPI","IMPS","Card","RTGS"]), "amount": amount,
                       "currency":"INR", "status": rng.choice(["settled","settled","pending_review","reversed"]),
                       "customer_ref": rng.choice(primary_keys), "reference": f"TXN-{rng.randrange(10**8,10**9)}"})
    elif kind == "loan":
        common.update({"loan_type": rng.choice(["Home","Vehicle","Business","Personal"]), "principal": amount*20,
                       "outstanding": amount*13, "interest_rate": round(rng.uniform(7.2,14.5),2),
                       "customer_ref": rng.choice(primary_keys), "risk_band": rng.choice(["Low","Medium","Elevated"])})
    elif kind == "branch":
        common.update({"branch_code":f"BR-{i:03d}","city":city,"ifsc_suffix":f"{rng.randrange(1000,9999)}","staff_count":rng.randint(8,65)})
    elif kind == "project":
        common.update({"client_ref":rng.choice(primary_keys),"budget_inr":amount*100,"delivery_stage":rng.choice(["Discovery","Build","QA","Deployment"]),
                       "health":rng.choice(["Green","Amber","Red"]),"target_date":_date(rng,720)})
    elif kind == "employee":
        common.update({"employee_name":person,"team":rng.choice(["Platform","Data","Cloud","Security","Product"]),
                       "role":rng.choice(["Engineer","Analyst","Architect","Delivery Lead"]),"utilization_pct":rng.randint(55,100)})
    elif kind == "ticket":
        common.update({"client_ref":rng.choice(primary_keys),"priority":rng.choice(["P1","P2","P3","P4"]),
                       "category":rng.choice(["Access","Performance","Integration","Incident","Change"]),
                       "assignee":person,"sla_hours":rng.choice([4,8,24,48])})
    elif kind == "deployment":
        common.update({"environment":rng.choice(["staging","production","production","development"]),
                       "release":f"v{rng.randint(1,8)}.{rng.randint(0,12)}.{rng.randint(0,20)}",
                       "result":rng.choice(["successful","successful","rolled_back"]),"project_ref":f"PRO-{rng.randint(1,30):05d}"})
    elif kind == "shipment":
        common.update({"shipper_ref":rng.choice(primary_keys),"origin":city,"destination":rng.choice(CITIES),
                       "weight_kg":round(rng.uniform(0.5,850),1),"freight_inr":amount,
                       "service_level":rng.choice(["Express","Standard","Economy"]),"eta":_date(rng,180)})
    elif kind == "vehicle":
        common.update({"registration":f"CG{rng.randint(1,28):02d}AB{rng.randint(1000,9999)}",
                       "vehicle_type":rng.choice(["Truck","Van","Mini Truck"]),"capacity_kg":rng.choice([1200,3500,7500,12000]),
                       "odometer_km":rng.randint(12000,280000)})
    elif kind == "driver":
        common.update({"driver_name":person,"license_class":rng.choice(["LMV","HMV","Transport"]),
                       "safety_score":rng.randint(72,100),"home_base":city})
    elif kind == "warehouse":
        common.update({"warehouse_code":f"WH-{i:03d}","city":city,"capacity_units":rng.randint(800,12000),
                       "utilization_pct":rng.randint(30,94)})
    elif kind == "product":
        common.update({"sku":f"SKU-{rng.randrange(100000,999999)}","category":rng.choice(["Electronics","Accessories","Office","Storage"]),
                       "unit_price_inr":amount/10,"stock_on_hand":rng.randint(0,450),"supplier_ref":f"SUP-{rng.randint(1,18):05d}"})
        common["product_name"] = rng.choice(PRODUCTS)
    elif kind == "order":
        common.update({"customer_ref":rng.choice(primary_keys),"order_total_inr":amount,
                       "payment_status":rng.choice(["paid","paid","pending","refunded"]),
                       "fulfillment_status":rng.choice(["processing","packed","shipped","delivered","returned"])})
    elif kind == "order_item":
        common.update({"order_ref":f"ORD-{rng.randint(1,105):05d}","product_ref":f"PRD-{rng.randint(1,65):05d}",
                       "quantity":rng.randint(1,4),"line_total_inr":amount/10})
    elif kind == "supplier":
        common.update({"supplier_name":f"{rng.choice(['Apex','BluePeak','Core','Delta','Evergreen'])} {rng.choice(['Supply','Trading','Distributors'])}",
                       "city":city,"on_time_rate_pct":rng.randint(82,100),"active_contracts":rng.randint(1,12)})
    elif kind == "appointment":
        common.update({"patient_ref":rng.choice(primary_keys),"provider_ref":f"PRV-{rng.randint(1,24):05d}",
                       "department":rng.choice(["Cardiology","General Medicine","Orthopedics","Diagnostics"]),
                       "visit_type":rng.choice(["Consultation","Follow-up","Diagnostic"]), "scheduled_on":_date(rng,240)})
    elif kind == "provider":
        common.update({"provider_name":person,"specialty":rng.choice(["Cardiology","General Medicine","Orthopedics","Pediatrics","Radiology"]),
                       "department":rng.choice(["Clinical Services","Diagnostics","Outpatient"]),"weekly_capacity":rng.randint(20,55)})
    elif kind == "department":
        common.update({"department_name":rng.choice(["Cardiology","General Medicine","Orthopedics","Diagnostics","Outpatient"]),
                       "beds_or_slots":rng.randint(12,90),"occupancy_pct":rng.randint(25,92),"manager":person})
    elif kind == "invoice":
        common.update({"patient_ref":rng.choice(primary_keys),"invoice_amount_inr":amount,
                       "payment_status":rng.choice(["paid","pending","partially_paid","under_review"]),
                       "service_category":rng.choice(["Consultation","Diagnostics","Procedure","Pharmacy"])})
    return common

def seed_industry_datasets(db):
    """Seed once per tenant/version. Re-running startup never duplicates generated records."""
    total_records = total_links = 0
    for slug, config in COMPANIES.items():
        org = db.query(Organization).filter_by(slug=slug).one_or_none()
        if org is None:
            continue
        if db.query(IndustrySeedRun).filter_by(organization_id=org.id, seed_version=SEED_VERSION).first():
            continue
        rng = random.Random(f"nexus:{slug}:{SEED_VERSION}")
        generated = {}
        for kind, count in config["types"]:
            keys = [f"{kind[:3].upper()}-{i:05d}" for i in range(1, count+1)]
            generated[kind] = keys
        primary = generated[config["primary"]]
        records = {}
        for kind, count in config["types"]:
            for i in range(1, count+1):
                key = generated[kind][i-1]
                payload = _payload(slug, kind, i, rng, primary)
                display = payload.get("contact_name") or payload.get("employee_name") or payload.get("driver_name") or payload.get("provider_name") or payload.get("product_name") or payload.get("department_name") or payload.get("supplier_name") or f"{kind.replace('_',' ').title()} {i:04d}"
                record = IndustryRecord(
                    id=str(uuid4()), organization_id=org.id, record_type=kind, external_key=key,
                    display_name=str(display), status=rng.choice(STATUSES), payload=payload
                )
                db.add(record)
                records[(kind,key)] = record
        links = []
        seen_links = set()
        def link(source, target, rel, meta=None):
            signature = (source.id, target.id, rel) if source and target else None
            if source and target and source.id != target.id and signature not in seen_links:
                seen_links.add(signature)
                links.append(IndustryRelationship(organization_id=org.id, source_record_id=source.id,
                    target_record_id=target.id, relationship_type=rel, metadata_json=meta or {}))
        primary_records = [records[(config["primary"], key)] for key in primary]
        for kind, count in config["types"]:
            if kind == config["primary"]:
                continue
            for i in range(1, count+1):
                source = records[(kind, generated[kind][i-1])]
                target = primary_records[(i*7) % len(primary_records)]
                link(source, target, f"{kind}_belongs_to_{config['primary']}")
                if kind in ("account","transaction","loan","shipment","order","appointment","invoice"):
                    source.parent_id = target.id
        # Industry-specific cross-entity relationships.
        kinds = [k for k,_ in config["types"]]
        for i in range(max(len(records), 1)):
            left_kind = kinds[i % len(kinds)]
            right_kind = kinds[(i+1) % len(kinds)]
            left_keys, right_keys = generated[left_kind], generated[right_kind]
            left = records[(left_kind,left_keys[i % len(left_keys)])]
            right = records[(right_kind,right_keys[(i*3) % len(right_keys)])]
            link(left, right, f"operationally_related_to")
        db.add_all(links)
        seed = IndustrySeedRun(organization_id=org.id, seed_version=SEED_VERSION,
            record_count=len(records), relationship_count=len(links))
        db.add(seed)
        db.flush()
        db.add(AuditLog(organization_id=org.id, action="industry_data.seeded",
            resource_type="industry_dataset", resource_id=seed.id,
            details={"seed_version":SEED_VERSION,"records":len(records),"relationships":len(links),"synthetic":True}))
        total_records += len(records); total_links += len(links)
    db.commit()
    return {"records":total_records,"relationships":total_links,"seed_version":SEED_VERSION}
