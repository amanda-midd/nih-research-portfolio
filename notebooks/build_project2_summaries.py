from collections import defaultdict
from pathlib import Path

import pandas as pd


SCRIPT_FOLDER = Path(__file__).resolve().parent
PROJECT_FILE = (
    SCRIPT_FOLDER / "Project 1" / "data_clean" / "project_master_df.csv"
)
FUNDING_FILE = (
    SCRIPT_FOLDER / "Project 1" / "data_clean" / "funding_master_df.csv"
)
OUTPUT_FOLDER = SCRIPT_FOLDER / "Project 2" / "data_summary"
OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)


annual_parts = []
organization_parts = []
topic_year_parts = []

project_columns = [
    "appl_id",
    "fiscal_year",
    "award_amount",
    "spending_categories_desc",
    "organization_name",
    "organization_type_code",
]

# Read the large project dataset in manageable pieces
for chunk in pd.read_csv(
    PROJECT_FILE,
    usecols=project_columns,
    chunksize=25000,
    low_memory=False,
):
    chunk["award_amount"] = pd.to_numeric(
        chunk["award_amount"], errors="coerce"
    )

    # Summarize project counts and awards by fiscal year
    annual = (
        chunk.groupby("fiscal_year", dropna=False)
        .agg(
            project_year_records=("appl_id", "count"),
            nonmissing_awards=("award_amount", "count"),
            total_award_amount=("award_amount", "sum"),
        )
        .reset_index()
    )
    annual_parts.append(annual)

    # Summarize recipient organizations
    organizations = (
        chunk.dropna(subset=["organization_name"])
        .groupby("organization_name")
        .agg(
            project_year_records=("appl_id", "count"),
            total_award_amount=("award_amount", "sum"),
        )
        .reset_index()
    )
    organization_parts.append(organizations)

    # Convert semicolon-separated RCDC categories to one category per row
    topic_rows = chunk[
        ["appl_id", "fiscal_year", "award_amount", "spending_categories_desc"]
    ].dropna(subset=["spending_categories_desc"])

    if len(topic_rows) > 0:
        topic_rows = topic_rows.assign(
            topic=topic_rows["spending_categories_desc"]
            .astype("string")
            .str.split(";")
        ).explode("topic")

        topic_rows["topic"] = topic_rows["topic"].str.strip()
        topic_rows = topic_rows[topic_rows["topic"] != ""]

        topic_year = (
            topic_rows.groupby(["fiscal_year", "topic"])
            .agg(
                project_year_records=("appl_id", "count"),
                total_award_amount=("award_amount", "sum"),
            )
            .reset_index()
        )
        topic_year_parts.append(topic_year)

# Combine annual project summaries
annual_summary = (
    pd.concat(annual_parts, ignore_index=True)
    .groupby("fiscal_year", as_index=False)
    .sum(numeric_only=True)
)
annual_summary["mean_award_amount"] = (
    annual_summary["total_award_amount"]
    / annual_summary["nonmissing_awards"]
)

# Combine organization summaries
organization_summary = (
    pd.concat(organization_parts, ignore_index=True)
    .groupby("organization_name", as_index=False)
    .sum(numeric_only=True)
    .sort_values("total_award_amount", ascending=False)
)

# Combine topic-year summaries
topic_year_summary = (
    pd.concat(topic_year_parts, ignore_index=True)
    .groupby(["fiscal_year", "topic"], as_index=False)
    .sum(numeric_only=True)
)

topic_summary = (
    topic_year_summary.groupby("topic", as_index=False)
    .sum(numeric_only=True)
    .drop(columns="fiscal_year")
    .sort_values("total_award_amount", ascending=False)
)

biotechnology_trend = topic_year_summary[
    topic_year_summary["topic"] == "Biotechnology"
].copy()

# Define 2026 biotechnology projects with transparent text keywords
project_2026_file = PROJECT_FILE.parent / "project_years" / "project_info_2026.csv"
biotech_2026 = pd.read_csv(
    project_2026_file,
    usecols=[
        "appl_id",
        "project_title",
        "abstract_text",
        "pref_terms",
        "organization_type_code",
        "award_amount",
    ],
    low_memory=False,
)

biotech_keywords = [
    "biotechnology",
    "bioengineering",
    "genomics",
    "gene therapy",
    "stem cell",
    "regenerative medicine",
    "synthetic biology",
    "nanotechnology",
]

biotech_text = (
    biotech_2026[["project_title", "abstract_text", "pref_terms"]]
    .fillna("")
    .astype(str)
    .agg(" ".join, axis=1)
    .str.lower()
)

biotech_mask = biotech_text.str.contains(
    "|".join(biotech_keywords), regex=True, na=False
)
biotech_2026 = biotech_2026.loc[biotech_mask].copy()
biotech_2026["award_amount"] = pd.to_numeric(
    biotech_2026["award_amount"], errors="coerce"
)
biotech_2026["organization_type_code"] = (
    biotech_2026["organization_type_code"].astype("string")
)

biotech_2026["organization_group"] = biotech_2026[
    "organization_type_code"
].map(
    {
        "10": "Universities and higher education",
        "FP": "For-profit companies",
        "20": "Research institutes",
        "30": "Independent hospitals",
        "NP": "Other domestic nonprofits",
    }
).fillna("Unavailable or other")

biotech_2026_summary = (
    biotech_2026.groupby("organization_group")
    .agg(
        project_year_records=("appl_id", "count"),
        total_award_amount=("award_amount", "sum"),
    )
    .reset_index()
    .sort_values("total_award_amount", ascending=False)
)


# Summarize contributing funding agencies
agency_parts = []

for chunk in pd.read_csv(
    FUNDING_FILE,
    usecols=[
        "appl_id",
        "funding_agency_code",
        "funding_agency_name",
        "funding_total_cost",
    ],
    chunksize=100000,
    low_memory=False,
):
    chunk["funding_total_cost"] = pd.to_numeric(
        chunk["funding_total_cost"], errors="coerce"
    )

    agency = (
        chunk.dropna(subset=["funding_agency_name"])
        .groupby(["funding_agency_code", "funding_agency_name"], dropna=False)
        .agg(
            contribution_rows=("appl_id", "count"),
            total_funding_contribution=("funding_total_cost", "sum"),
        )
        .reset_index()
    )
    agency_parts.append(agency)

funding_agency_summary = (
    pd.concat(agency_parts, ignore_index=True)
    .groupby(
        ["funding_agency_code", "funding_agency_name"],
        as_index=False,
        dropna=False,
    )
    .sum(numeric_only=True)
    .sort_values("total_funding_contribution", ascending=False)
)


# Save compact analysis inputs for Project 2
outputs = {
    "annual_project_summary.csv": annual_summary,
    "organization_summary.csv": organization_summary,
    "topic_year_summary.csv": topic_year_summary,
    "topic_summary.csv": topic_summary,
    "biotechnology_trend.csv": biotechnology_trend,
    "biotechnology_2026_organization_groups.csv": biotech_2026_summary,
    "funding_agency_summary.csv": funding_agency_summary,
}

for filename, dataframe in outputs.items():
    dataframe.to_csv(OUTPUT_FOLDER / filename, index=False)


print("Annual totals")
print(annual_summary.tail().to_string(index=False))
print("\nTop topics")
print(topic_summary.head(10).to_string(index=False))
print("\nTop organizations")
print(organization_summary.head(10).to_string(index=False))
print("\nTop funding agencies")
print(funding_agency_summary.head(10).to_string(index=False))
print("\nBiotechnology trend")
print(biotechnology_trend.to_string(index=False))
print("\n2026 biotechnology organization groups")
print(biotech_2026_summary.to_string(index=False))
