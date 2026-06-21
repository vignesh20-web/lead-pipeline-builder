"""
Lead Pipeline Builder
---------------------
Builds qualified B2B prospect lists from multiple sources,
deduplicates, scores, and stores into MongoDB.

Tools used: PyMongo, Pandas, LinkedIn Sales Navigator export
Author: Vigneshprabu E | Adapt.io
"""

import pandas as pd
from pymongo import MongoClient, UpdateOne
from datetime import datetime
import re


# ── MongoDB Setup ─────────────────────────────────────────────
client = MongoClient("mongodb://localhost:27017/")
db = client["b2b_leads"]
collection = db["prospects"]

# Create index for faster lookups
collection.create_index("email", unique=True)
collection.create_index([("industry", 1), ("lead_score", -1)])


# ── Lead Scoring Logic ────────────────────────────────────────
def score_lead(row: dict) -> int:
    """
    Score each lead 0–100 based on firmographic signals.
    Higher = more qualified.
    """
    score = 0

    # Company size signal
    size = str(row.get("company_size", "")).lower()
    if "501-1000" in size or "1001-5000" in size:
        score += 30
    elif "51-200" in size or "201-500" in size:
        score += 20
    elif "11-50" in size:
        score += 10

    # Seniority signal
    title = str(row.get("title", "")).lower()
    if any(t in title for t in ["ceo", "cto", "vp", "founder", "director"]):
        score += 35
    elif any(t in title for t in ["manager", "head", "lead"]):
        score += 20
    elif "senior" in title:
        score += 10

    # Industry relevance (SaaS-heavy industries)
    industry = str(row.get("industry", "")).lower()
    if any(i in industry for i in ["software", "saas", "technology", "fintech"]):
        score += 25
    elif any(i in industry for i in ["healthcare", "finance", "retail"]):
        score += 15

    # Email verified signal
    if row.get("email_verified") is True:
        score += 10

    return min(score, 100)


# ── Email Validator ───────────────────────────────────────────
def is_valid_email(email: str) -> bool:
    pattern = r"^[\w\.\+\-]+@[\w\-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, str(email)))


# ── Data Cleaner ──────────────────────────────────────────────
def clean_leads(df: pd.DataFrame) -> pd.DataFrame:
    """
    Standardise column names, strip whitespace,
    drop rows with missing emails, remove duplicates.
    """
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    # Drop rows without email
    df = df.dropna(subset=["email"])
    df["email"] = df["email"].str.strip().str.lower()

    # Filter valid emails only
    df = df[df["email"].apply(is_valid_email)]

    # Deduplicate within the file
    df = df.drop_duplicates(subset=["email"])

    # Fill blanks
    df["company_name"] = df.get("company_name", pd.Series()).fillna("Unknown")
    df["title"] = df.get("title", pd.Series()).fillna("Unknown")

    return df.reset_index(drop=True)


# ── Upsert to MongoDB ─────────────────────────────────────────
def upsert_leads(df: pd.DataFrame, campaign: str) -> dict:
    """
    Bulk upsert leads into MongoDB.
    Returns summary counts.
    """
    ops = []
    for _, row in df.iterrows():
        doc = row.to_dict()
        doc["lead_score"] = score_lead(doc)
        doc["campaign"] = campaign
        doc["ingested_at"] = datetime.utcnow()
        doc["status"] = "new"

        ops.append(
            UpdateOne(
                {"email": doc["email"]},
                {"$set": doc},
                upsert=True,
            )
        )

    if not ops:
        return {"upserted": 0, "modified": 0}

    result = collection.bulk_write(ops, ordered=False)
    return {
        "upserted": result.upserted_count,
        "modified": result.modified_count,
        "total_processed": len(ops),
    }


# ── Pipeline Entry Point ──────────────────────────────────────
def run_pipeline(csv_path: str, campaign_name: str):
    print(f"\n[Pipeline] Starting: {campaign_name}")

    df_raw = pd.read_csv(csv_path)
    print(f"[Pipeline] Loaded {len(df_raw)} rows from {csv_path}")

    df_clean = clean_leads(df_raw)
    print(f"[Pipeline] After cleaning: {len(df_clean)} valid leads")

    summary = upsert_leads(df_clean, campaign_name)
    print(f"[Pipeline] MongoDB result: {summary}")

    # Top leads report
    top = list(
        collection.find(
            {"campaign": campaign_name, "lead_score": {"$gte": 70}},
            {"_id": 0, "email": 1, "title": 1, "company_name": 1, "lead_score": 1},
        ).sort("lead_score", -1).limit(10)
    )
    print(f"\n[Pipeline] Top {len(top)} high-score leads:")
    for lead in top:
        print(f"  {lead['lead_score']:>3}  {lead['title']:<30}  {lead['email']}")

    return summary


# ── Run ───────────────────────────────────────────────────────
if __name__ == "__main__":
    run_pipeline("leads_export.csv", "SaaS_Q2_2025")
