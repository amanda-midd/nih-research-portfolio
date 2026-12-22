"""Select compact, reviewable exhibits from the raw analysis outputs."""

import csv
import shutil
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "site" / "data"
ARCHIVE = ROOT / "analysis_output"
ARCHIVE.mkdir(exist_ok=True)

def read(name):
    with (DATA / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def write(name, rows, fields):
    with (DATA / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(rows)

# A short set of concrete scientific/technical descriptors, selected before
# ranking. Counts are records with that exact preferred term, not word counts.
chosen = {
    "Genomics", "gene therapy", "CRISPR/Cas technology",
    "Magnetic Resonance Imaging", "Machine Learning", "Artificial Intelligence",
    "stem cells", "Cell Therapy", "Drug Delivery Systems", "genome editing",
    "Biosensor", "synthetic biology", "Protein Engineering",
}
counts = Counter()
for row in read("biotechnology_terms_2025.csv"):
    if row["term"] in chosen:
        counts[row["term"]] += int(row["records"])
term_lookup = {r["term"]: r for r in read("biotechnology_terms_2025.csv")}
terms = [{"term": name, "records": count, "share_pct": term_lookup[name]["share_pct"]}
         for name,count in counts.most_common()]
write("selected_terms_2025.csv",terms,["term","records","share_pct"])

# Curated examples from the exact Biotechnology preferred-term snapshot.
# Topics illustrate range; examples are not selected by award amount.
examples = [
    ("11515082", "Gene editing"),
    ("11419566", "Cell therapy"),
    ("11600269", "AI and protein knowledge"),
    ("11310774", "Vaccines"),
    ("11578747", "Synthetic biology"),
    ("11335730", "Biotechnology in the title"),
]
by_id = {r["appl_id"]:r for r in read("snapshot_candidates_2026.csv")}
missing = {i for i, _ in examples}-set(by_id)
if missing:raise ValueError(f"Missing snapshot examples: {missing}")
snapshot_fields = ["appl_id","project_title","project_url","award_amount","organization_name","title_match","example_theme"]
snapshot = [{field: (theme if field == "example_theme" else by_id[i][field])
             for field in snapshot_fields} for i, theme in examples]
write("snapshot_2026.csv",snapshot,snapshot_fields)

# Keep the full, newly created cohorts available for audit without placing
# project-level data and verbose term lists in the public website build.
for name in ["selected_projects_2025.csv","groups_2025.csv","co_categories_2025.csv",
             "terms_2025.csv","biotechnology_terms_2025.csv","snapshot_candidates_2026.csv"]:
    shutil.move(str(DATA/name),str(ARCHIVE/name))
print(f"Prepared {len(terms)} selected terms and {len(snapshot)} FY2026 examples")
