"""Regenerates the sample CSV files in ./data (optional - the CSVs are already included)."""
import random
from datetime import date, timedelta
from pathlib import Path
import pandas as pd

random.seed(2026)
OUT = Path(__file__).parent / "data"
OUT.mkdir(exist_ok=True)
TODAY = date(2026, 12, 10)

FIRST_M = ["Juan", "Pedro", "Jose", "Mark", "Kenneth", "Rey", "Carlo", "Jericho", "Allan", "Ramon", "Noel", "Jun", "Dante", "Ronnie", "Bryan", "Joel", "Arnel", "Mario", "Eduardo", "Rodel"]
FIRST_F = ["Maria", "Ana", "Rosa", "Liza", "Jasmine", "Grace", "Cristina", "Joy", "Mylene", "Rowena", "Jenny", "Angelica", "Marites", "Elena", "Lorna", "Shiela", "Aileen", "Nenita", "Gloria", "Divina"]
LAST = ["Dela Cruz", "Santos", "Reyes", "Garcia", "Ramos", "Mendoza", "Torres", "Flores", "Villanueva", "Bautista", "Aquino", "Navarro", "Pacquiao", "Abella", "Tan", "Lopez", "Cabrera", "Salazar", "Ocampo", "Pineda", "Rosales", "Yap", "Uy", "Mabini", "Lumbay"]
MIDDLE = ["Cruz", "Santos", "Reyes", "Garcia", "Lim", "Diaz", "Castro", "Soriano", "Valdez", "Morales"]

# ---------- users (staff) ----------
users = [
    {"user_id": "U001", "email": "secretary@barangayserve.ph", "password_hash": "sha256$sample", "role": "admin", "full_name": "Hon. Rosario Valdez (Secretary)", "created_at": "2026-06-15"},
    {"user_id": "U002", "email": "clerk.ana@barangayserve.ph", "password_hash": "sha256$sample", "role": "staff", "full_name": "Ana Lumbay (Clerk)", "created_at": "2026-06-15"},
    {"user_id": "U003", "email": "clerk.ramon@barangayserve.ph", "password_hash": "sha256$sample", "role": "staff", "full_name": "Ramon Salazar (Clerk)", "created_at": "2026-06-15"},
]
STAFF = ["U001", "U002", "U003"]

# ---------- residents ----------
N = 260
residents = []
for i in range(1, N + 1):
    gender = random.choice(["Male", "Female"])
    first = random.choice(FIRST_M if gender == "Male" else FIRST_F)
    age = int(min(88, max(1, random.gauss(38, 19))))
    bd = TODAY - timedelta(days=age * 365 + random.randint(0, 364))
    if age < 18:
        civil = "Single"
    else:
        civil = random.choices(["Single", "Married", "Widowed", "Separated"], [0.35, 0.50, 0.10, 0.05] if age < 60 else [0.05, 0.55, 0.35, 0.05])[0]
    purok = random.choices(range(1, 8), [14, 12, 16, 15, 13, 17, 13])[0]
    uid = f"U1{i:03d}"
    rid = f"R{i:03d}"
    last = random.choice(LAST)
    users.append({"user_id": uid, "email": f"{first.lower()}.{last.lower().replace(' ', '')}{i}@mail.com", "password_hash": "sha256$sample", "role": "resident", "full_name": f"{first} {last}", "created_at": f"2026-0{random.randint(6, 9)}-{random.randint(1, 28):02d}"})
    residents.append({
        "resident_id": rid, "user_id": uid, "first_name": first, "middle_name": random.choice(MIDDLE), "last_name": last,
        "birthdate": bd.isoformat(), "gender": gender, "civil_status": civil, "purok_zone": f"Purok {purok}",
        "address": f"{random.randint(1, 120)} Sample St., Purok {purok}", "contact_no": "09" + "".join(random.choice("0123456789") for _ in range(9)),
        "voter_status": "Registered" if age >= 18 and random.random() < 0.85 else "Not Registered",
        "is_senior": age >= 60, "is_pwd": random.random() < 0.04, "is_indigent": random.random() < 0.16,
        "has_blotter": random.random() < 0.04, "valid_id_path": f"uploads/ids/{rid}.jpg",
        "verification_status": "Verified" if random.random() < 0.82 else "Pending",
    })
res_df = pd.DataFrame(residents)

# ---------- certificate types (fees are SAMPLE amounts) ----------
types = pd.DataFrame([
    {"cert_type_id": "C001", "cert_name": "Barangay Clearance", "description": "General clearance for employment, ID, etc.", "fee": 100.0, "requirements": "Valid ID, proof of residency"},
    {"cert_type_id": "C002", "cert_name": "Certificate of Residency", "description": "Proof that the resident lives in the barangay", "fee": 50.0, "requirements": "Valid ID"},
    {"cert_type_id": "C003", "cert_name": "Certificate of Indigency", "description": "For social/financial assistance", "fee": 0.0, "requirements": "Valid ID, proof of indigency"},
    {"cert_type_id": "C004", "cert_name": "Barangay Business Clearance", "description": "Required for business permits", "fee": 300.0, "requirements": "Valid ID, business details"},
])
PURPOSE = {
    "C001": ["Employment", "Government ID", "Travel", "Loan application", "School requirement"],
    "C002": ["School enrollment", "Bank account", "Voter registration", "Scholarship"],
    "C003": ["Medical assistance", "Scholarship", "Burial assistance", "4Ps / DSWD"],
    "C004": ["New business", "Business renewal"],
}

# ---------- requests ----------
START, END = date(2026, 7, 1), date(2026, 12, 9)
span = (END - START).days
indigents = res_df[res_df.is_indigent].resident_id.tolist()
all_ids = res_df.resident_id.tolist()
rows = []
for _ in range(680):
    # more requests in recent months
    d = START + timedelta(days=int(span * (random.random() ** 0.75)))
    ct = random.choices(["C001", "C002", "C003", "C004"], [38, 30, 20, 12])[0]
    rid = random.choice(indigents) if ct == "C003" and random.random() < 0.8 else random.choice(all_ids)
    days_ago = (TODAY - d).days
    r = random.random()
    if days_ago <= 3:
        status = random.choices(["Pending", "Approved", "Ready for Pickup"], [0.6, 0.25, 0.15])[0]
    elif days_ago <= 10:
        status = random.choices(["Pending", "Approved", "Ready for Pickup", "Rejected"], [0.12, 0.13, 0.65, 0.10])[0]
    else:
        status = random.choices(["Pending", "Approved", "Ready for Pickup", "Rejected"], [0.02, 0.03, 0.87, 0.08])[0]
    processed = "" if status == "Pending" else random.choice(STAFF)
    issued = (d + timedelta(days=random.randint(1, 4))).isoformat() if status == "Ready for Pickup" else ""
    remarks = random.choice(["Incomplete requirements", "ID not verified", "Duplicate request"]) if status == "Rejected" else ""
    rows.append({"resident_id": rid, "cert_type_id": ct, "purpose": random.choice(PURPOSE[ct]), "status": status,
                 "remarks": remarks, "date_requested": d.isoformat(), "date_issued": issued, "processed_by": processed})
req = pd.DataFrame(rows).sort_values("date_requested").reset_index(drop=True)
req.insert(0, "request_id", [f"REQ{i:04d}" for i in range(1, len(req) + 1)])
req.insert(1, "tracking_code", [f"BRGY-2026-{i:04d}" for i in range(1, len(req) + 1)])

res_df.to_csv(OUT / "residents.csv", index=False)
types.to_csv(OUT / "certificate_types.csv", index=False)
req.to_csv(OUT / "certificate_requests.csv", index=False)
pd.DataFrame(users).to_csv(OUT / "users.csv", index=False)
print("Wrote", len(res_df), "residents,", len(req), "requests,", len(users), "users")
