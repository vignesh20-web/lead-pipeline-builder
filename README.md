# 🎯 Lead Pipeline Builder

Automated B2B prospect pipeline that ingests raw CSV exports from LinkedIn Sales Navigator, cleans, scores, deduplicates, and bulk-upserts into MongoDB — ready for outreach in minutes.

## What it does

- Ingests CSV exports from LinkedIn Sales Navigator / ZoomInfo / Apollo
- Cleans & validates emails using regex + rules
- Scores each lead 0–100 based on seniority, company size, industry
- Bulk-upserts into MongoDB using `UpdateOne` with upsert flag
- Prints top high-score leads for immediate outreach

## Tech Stack

| Tool | Purpose |
|------|---------|
| Python 3.11 | Core logic |
| Pandas | Data cleaning & transformation |
| PyMongo | MongoDB bulk upsert |
| MongoDB | Persistent lead storage |

## Results at Adapt.io

- Processed **500+ leads per campaign** across 10+ industries
- Reduced manual data entry time by **40%**
- Lead scoring improved outreach conversion rate

## Usage

```bash
pip install pandas pymongo
python lead_pipeline.py
```

Edit `run_pipeline("your_file.csv", "campaign_name")` at the bottom.

## Sample Output

```
[Pipeline] Starting: SaaS_Q2_2025
[Pipeline] Loaded 620 rows from leads_export.csv
[Pipeline] After cleaning: 543 valid leads
[Pipeline] MongoDB result: {'upserted': 498, 'modified': 45, 'total_processed': 543}

[Pipeline] Top 5 high-score leads:
   95  VP of Engineering              vp.eng@techcorp.com
   90  CTO                            cto@saasplatform.io
   85  Director of Operations         dir.ops@fintech.co
```

---
*Built by Vigneshprabu E — Senior Market Research Executive @ Adapt.io*
