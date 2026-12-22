"""Rebuild the final-project summaries from the original project-year CSV files.

Run: python build_analysis.py
The historical analysis uses NIH-administered FY2010-2025 records. A distinct
FY2026 keyword snapshot is written for context, never appended to the trends.
"""

from __future__ import annotations

import csv
import json
import argparse
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
parser = argparse.ArgumentParser(description="Summarize locally downloaded NIH project-year CSVs")
parser.add_argument("--source", type=Path, required=True,
                    help="Directory containing project_info_2010.csv through project_info_2026.csv")
SOURCE = parser.parse_args().source.expanduser().resolve()
OUT = ROOT / "site" / "data"
OUT.mkdir(parents=True, exist_ok=True)

# NIH institutes, centers, and Office of the Director present in the source.
# Other RePORTER agencies (e.g. VA, FDA, AHRQ, CDC) are excluded consistently.
NIH_CODES = set("AA AG AI AR AT CA CL DA DC DE DK EB ES EY GM HD HG HL LM MD MH NR NS OD TR TW".split())
BIO = {"Biotechnology", "Bioengineering"}


def write_csv(name, rows, fields):
    with (OUT / name).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


annual = defaultdict(Counter)
category_year = defaultdict(Counter)
group_2025 = defaultdict(Counter)
co_2025 = Counter()
terms_2025 = Counter()
biotech_2025 = []
excluded_agencies = Counter()
label_annual = defaultdict(Counter)
biotechnology_co_2025 = defaultdict(Counter)
biotechnology_terms_2025 = Counter()

for year in range(2010, 2026):
    path = SOURCE / f"project_info_{year}.csv"
    if not path.exists():
        raise FileNotFoundError(path)
    with path.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            code = row["admin_agency_code"].strip()
            if code not in NIH_CODES:
                excluded_agencies[code or "(blank)"] += 1
                continue
            amount = float(row["award_amount"]) if row["award_amount"] else None
            labels = {s.strip() for s in row["spending_categories_desc"].split(";") if s.strip()}
            selected = BIO & labels
            group = (
                "Both labels" if len(selected) == 2 else
                "Biotechnology only" if "Biotechnology" in selected else
                "Bioengineering only" if "Bioengineering" in selected else ""
            )
            a = annual[year]
            a["records"] += 1
            a["awards_recorded"] += amount is not None
            a["award_dollars"] += amount or 0
            a["category_recorded"] += bool(labels)
            for label in BIO & labels:
                labeled = label_annual[(year, label)]
                labeled["records"] += 1
                labeled["awards_recorded"] += amount is not None
                labeled["award_dollars"] += amount or 0
            if year == 2025 and "Biotechnology" in labels:
                for label in labels - BIO:
                    detail = biotechnology_co_2025[label]
                    detail["records"] += 1
                    detail["award_dollars"] += amount or 0
                for term in {t.strip() for t in row["pref_terms"].split(";") if t.strip()}:
                    biotechnology_terms_2025[term] += 1
            if group:
                a["biotech_records"] += 1
                a["biotech_awards_recorded"] += amount is not None
                a["biotech_award_dollars"] += amount or 0
                a[group] += 1
                if year == 2025:
                    g = group_2025[group]
                    g["records"] += 1
                    g["awards_recorded"] += amount is not None
                    g["award_dollars"] += amount or 0
                    for label in labels - BIO:
                        co_2025[(group, label)] += 1
                    for term in {t.strip() for t in row["pref_terms"].split(";") if t.strip()}:
                        terms_2025[(group, term)] += 1
                    if "Biotechnology" in labels:
                        biotech_2025.append({
                            "appl_id": row["appl_id"],
                            "project_title": row["project_title"],
                            "project_url": row["project_detail_url"],
                            "group": group,
                            "award_amount": amount if amount is not None else "",
                            "spending_categories_desc": row["spending_categories_desc"],
                            "pref_terms": row["pref_terms"],
                        })
            for label in labels:
                c = category_year[(year, label)]
                c["records"] += 1
                c["awards_recorded"] += amount is not None
                c["award_dollars"] += amount or 0
    print(f"Processed {year}: {annual[year]['records']:,} NIH records", flush=True)

annual_rows = []
for year, c in sorted(annual.items()):
    b = label_annual[(year, "Biotechnology")]
    e = label_annual[(year, "Bioengineering")]
    annual_rows.append({
        "fiscal_year": year, "records": c["records"],
        "awards_recorded": c["awards_recorded"], "award_dollars": round(c["award_dollars"]),
        "category_recorded": c["category_recorded"],
        "biotechnology_records": b["records"],
        "biotechnology_awards_recorded": b["awards_recorded"],
        "biotechnology_award_dollars": round(b["award_dollars"]),
        "biotechnology_record_share_pct": round(100*b["records"]/c["records"], 3),
        "biotechnology_award_share_pct": round(100*b["award_dollars"]/c["award_dollars"], 3) if c["award_dollars"] else 0,
        "bioengineering_records": e["records"],
        "bioengineering_record_share_pct": round(100*e["records"]/c["records"], 3),
    })
write_csv("annual.csv", annual_rows, list(annual_rows[0]))

category_rows = [
    {"fiscal_year": year, "category": label, "records": c["records"],
     "awards_recorded": c["awards_recorded"], "award_dollars": round(c["award_dollars"])}
    for (year, label), c in sorted(category_year.items())
]
write_csv("categories.csv", category_rows, list(category_rows[0]))

group_rows = [
    {"group": group, "records": c["records"], "awards_recorded": c["awards_recorded"],
     "award_dollars": round(c["award_dollars"])}
    for group, c in sorted(group_2025.items())
]
write_csv("groups_2025.csv", group_rows, list(group_rows[0]))

co_rows = [
    {"group": group, "category": label, "records": count,
     "within_group_pct": round(100*count/group_2025[group]["records"], 2)}
    for (group, label), count in co_2025.items()
]
co_rows.sort(key=lambda r: (r["group"], -r["records"], r["category"]))
write_csv("co_categories_2025.csv", co_rows, list(co_rows[0]))

term_rows = [
    {"group": group, "term": term, "records": count,
     "within_group_pct": round(100*count/group_2025[group]["records"], 2)}
    for (group, term), count in terms_2025.items()
]
term_rows.sort(key=lambda r: (r["group"], -r["records"], r["term"]))
write_csv("terms_2025.csv", term_rows, list(term_rows[0]))
biotechnology_count_2025 = label_annual[(2025, "Biotechnology")]["records"]
bio_co_rows = [
    {"category": label, "records": c["records"],
     "award_dollars": round(c["award_dollars"]),
     "within_biotechnology_pct": round(100*c["records"]/biotechnology_count_2025, 2)}
    for label, c in biotechnology_co_2025.items()
]
bio_co_rows.sort(key=lambda r: (-r["award_dollars"], r["category"]))
write_csv("biotechnology_co_2025.csv", bio_co_rows,
          ["category", "records", "award_dollars", "within_biotechnology_pct"])
bio_term_rows = [
    {"term": term, "records": count,
     "share_pct": round(100*count/biotechnology_count_2025, 2)}
    for term, count in biotechnology_terms_2025.items()
]
bio_term_rows.sort(key=lambda r: (-r["records"], r["term"]))
write_csv("biotechnology_terms_2025.csv", bio_term_rows,
          ["term", "records", "share_pct"])
write_csv("selected_projects_2025.csv", biotech_2025,
          ["appl_id", "project_title", "project_url", "group", "award_amount", "spending_categories_desc", "pref_terms"])

# FY2026 lacks category descriptions in this saved API file. Use the exact
# Biotechnology preferred term for a separate, descriptive snapshot.
SNAPSHOT_THEMES = {
    "Genomics and gene editing": {"Genomics", "genome editing", "CRISPR/Cas technology", "gene therapy"},
    "Proteins and synthetic biology": {"Proteomics", "synthetic biology", "Protein Engineering"},
    "Cells and therapies": {"Cell Therapy", "stem cells", "Drug Delivery Systems"},
    "Computing and AI": {"Machine Learning", "Artificial Intelligence"},
    "Vaccines": {"Vaccines"},
    "Sensors": {"Biosensor"},
}
snapshot = []
snapshot_themes = Counter()
with (SOURCE / "project_info_2026.csv").open(newline="", encoding="utf-8") as stream:
    for row in csv.DictReader(stream):
        if row["admin_agency_code"].strip() not in NIH_CODES:
            continue
        preferred = {term.strip() for term in row["pref_terms"].split(";") if term.strip()}
        if "Biotechnology" not in preferred:
            continue
        if not row["award_amount"]:
            continue
        for theme, theme_terms in SNAPSHOT_THEMES.items():
            snapshot_themes[theme] += bool(preferred & theme_terms)
        snapshot.append({
            "appl_id": row["appl_id"], "project_title": row["project_title"].strip(),
            "project_url": row["project_detail_url"],
            "award_amount": round(float(row["award_amount"])),
            "organization_name": row["organization_name"].strip(),
            "title_match": "yes" if "biotechnology" in row["project_title"].lower() else "no",
            "pref_terms": row["pref_terms"],
        })
snapshot.sort(key=lambda r: (-r["award_amount"], r["project_title"]))
write_csv("snapshot_candidates_2026.csv", snapshot,
          ["appl_id", "project_title", "project_url", "award_amount", "organization_name", "title_match", "pref_terms"])
theme_rows = [
    {"theme": theme, "cohort_records": len(snapshot),
     "title_matches": sum(r["title_match"] == "yes" for r in snapshot),
     "records": snapshot_themes[theme],
     "share_pct": round(100*snapshot_themes[theme]/len(snapshot), 1),
     "matched_terms": "; ".join(sorted(theme_terms))}
    for theme, theme_terms in SNAPSHOT_THEMES.items()
]
theme_rows.sort(key=lambda r: -r["records"])
write_csv("snapshot_themes_2026.csv", theme_rows,
          ["theme", "cohort_records", "title_matches", "records", "share_pct", "matched_terms"])

meta = {"scope": "NIH-administered project-year records", "years": "2010-2025",
        "biotech_rule": "Exact Biotechnology value in spending_categories_desc; Bioengineering is a separate comparison",
        "snapshot_rule": "Exact Biotechnology entry in FY2026 pref_terms, a project-term field rather than an RCDC spending category; separate from the trend",
        "excluded_agency_codes": dict(excluded_agencies),
        "snapshot_candidates": len(snapshot)}
(OUT / "analysis_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
print(f"Wrote summaries to {OUT}; {len(snapshot)} FY2026 snapshot candidates", flush=True)
