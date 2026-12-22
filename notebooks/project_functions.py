"""Reusable NIH RePORTER functions for Project 1."""

import os
import time

import pandas as pd
import requests


API_URL = "https://api.reporter.nih.gov/v2/projects/search"
RECORDS_PER_REQUEST = 500

PROJECT_VARIABLES = [
    "ApplId",
    "ProjectNum",
    "SubprojectId",
    "CoreProjectNum",
    "ProjectTitle",
    "ProjectDetailUrl",
    "AbstractText",
    "PhrText",
    "PrefTerms",
    "Terms",
    "SpendingCategories",
    "SpendingCategoriesDesc",
    "AwardAmount",
    "FundingMechanism",
    "ActivityCode",
    "FiscalYear",
    "OrganizationType",
    "Organization",
    "AgencyIcAdmin",
]

FUNDING_VARIABLES = [
    "ApplId",
    "ProjectNum",
    "CoreProjectNum",
    "FiscalYear",
    "FundingMechanism",
    "AwardAmount",
    "AgencyIcAdmin",
    "AgencyIcFundings",
]


def download_projects(year, agency, expected_total):
    """Download one agency-year group of project records."""

    projects = []
    offset = 0

    while offset < expected_total:
        payload = {
            "criteria": {
                "fiscal_years": [year],
                "agencies": [agency],
                "is_agency_admin": True,
            },
            "include_fields": PROJECT_VARIABLES,
            "offset": offset,
            "limit": RECORDS_PER_REQUEST,
            "sort_field": "appl_id",
            "sort_order": "asc",
        }

        response = requests.post(API_URL, json=payload)

        if response.status_code != 200:
            print(
                f"{year} | {agency} | request failed: "
                f"{response.status_code}"
            )
            break

        results = response.json()["results"]
        projects.extend(results)

        if len(results) == 0:
            break

        offset = offset + len(results)
        time.sleep(1.1)

    if len(projects) != expected_total:
        print(
            f"{year} | {agency} | incomplete: "
            f"{len(projects):,} of {expected_total:,}"
        )

    return projects


def download_funding_data(year, application_ids, expected_funding_df):
    """Download funding records for prechecked application-ID batches."""

    all_funding_records = []
    download_worked = True

    for i in range(len(expected_funding_df)):
        start = int(expected_funding_df.loc[i, "start_position"])
        expected_total = int(expected_funding_df.loc[i, "expected_records"])
        id_batch = application_ids[start : start + RECORDS_PER_REQUEST]

        payload = {
            "criteria": {"appl_ids": id_batch},
            "include_fields": FUNDING_VARIABLES,
            "offset": 0,
            "limit": RECORDS_PER_REQUEST,
        }

        try:
            response = requests.post(API_URL, json=payload)
        except requests.exceptions.RequestException as error:
            print(f"{year} | connection failed at {start}")
            print(error)
            download_worked = False
            break

        if response.status_code != 200:
            print(
                f"{year} | request failed at {start} | "
                f"status: {response.status_code}"
            )
            download_worked = False
            break

        results = response.json()["results"]

        if len(results) != expected_total:
            print(
                f"{year} | count changed at {start} | "
                f"expected: {expected_total:,} | returned: {len(results):,}"
            )
            download_worked = False
            break

        all_funding_records.extend(results)
        time.sleep(1.1)

    if download_worked is False:
        print(f"{year} | download stopped early")

    return all_funding_records, download_worked


def get_application_ids(year):
    """Read the application IDs for one fiscal year."""

    id_index_file = os.path.join("data_clean", "project_id_index.csv")
    project_id_index = pd.read_csv(id_index_file)
    year_ids = project_id_index[project_id_index["fiscal_year"] == year]
    return year_ids["appl_id"].astype(int).tolist()


def check_funding_year(year, application_ids):
    """Precheck the expected result count for each funding batch."""

    expected_batches = []

    for start in range(0, len(application_ids), RECORDS_PER_REQUEST):
        id_batch = application_ids[start : start + RECORDS_PER_REQUEST]

        payload = {
            "criteria": {"appl_ids": id_batch},
            "include_fields": ["ApplId"],
            "offset": 0,
            "limit": 1,
        }

        response = requests.post(API_URL, json=payload)

        if response.status_code == 200:
            expected_total = response.json()["meta"]["total"]
            expected_batches.append(
                {
                    "fiscal_year": year,
                    "start_position": start,
                    "ids_requested": len(id_batch),
                    "expected_records": expected_total,
                    "request_worked": True,
                    "under_500_limit": expected_total <= RECORDS_PER_REQUEST,
                }
            )
        else:
            expected_batches.append(
                {
                    "fiscal_year": year,
                    "start_position": start,
                    "ids_requested": len(id_batch),
                    "expected_records": None,
                    "request_worked": False,
                    "under_500_limit": False,
                }
            )
            print(
                f"{year} | check failed at {start} | "
                f"status: {response.status_code}"
            )

        time.sleep(1.1)

    return pd.DataFrame(expected_batches)


def clean_project_data(project_data):
    """Standardize project identifiers, amounts, and text fields."""

    integer_columns = ["appl_id", "subproject_id", "fiscal_year"]

    for column in integer_columns:
        if column in project_data.columns:
            project_data[column] = pd.to_numeric(
                project_data[column], errors="coerce"
            ).astype("Int64")

    if "award_amount" in project_data.columns:
        project_data["award_amount"] = pd.to_numeric(
            project_data["award_amount"], errors="coerce"
        )

    text_columns = [
        "project_num",
        "core_project_num",
        "project_title",
        "project_detail_url",
        "funding_mechanism",
        "activity_code",
        "organization_type_name",
        "organization_type_code",
        "organization_name",
        "organization_ipf_code",
        "organization_ueis",
        "admin_agency_name",
        "admin_agency_code",
        "data_source",
    ]

    for column in text_columns:
        if column in project_data.columns:
            project_data[column] = (
                project_data[column].astype("string").str.strip()
            )

    return project_data


def list_to_text(value):
    """Convert API lists to semicolon-separated text."""

    if isinstance(value, list):
        return ";".join([str(item) for item in value])

    if value is None:
        return pd.NA

    return value


MASTER_COLUMNS = [
    "appl_id",
    "project_num",
    "subproject_id",
    "core_project_num",
    "project_title",
    "project_detail_url",
    "abstract_text",
    "phr_text",
    "pref_terms",
    "terms",
    "spending_categories",
    "spending_categories_desc",
    "award_amount",
    "funding_mechanism",
    "activity_code",
    "fiscal_year",
    "organization_type_name",
    "organization_type_code",
    "organization_name",
    "organization_ipf_code",
    "organization_ueis",
    "admin_agency_name",
    "admin_agency_code",
    "data_source"
]

# Shared website, year, schema, and analysis settings
NIH_URL = "https://reporter.nih.gov/"
HISTORICAL_YEARS = range(2010, 2026)
FUNDING_YEARS = range(2010, 2027)

FUNDING_COLUMNS = [
    "appl_id",
    "project_num",
    "core_project_num",
    "fiscal_year",
    "funding_mechanism",
    "award_amount",
    "admin_agency_name",
    "admin_agency_code",
    "funding_agency_name",
    "funding_agency_code",
    "funding_agency_fy",
    "funding_total_cost",
]

EXPORTER_RENAME_COLUMNS = {
    "APPLICATION_ID": "appl_id",
    "FULL_PROJECT_NUM": "project_num",
    "SUBPROJECT_ID": "subproject_id",
    "CORE_PROJECT_NUM": "core_project_num",
    "PROJECT_TITLE": "project_title",
    "ABSTRACT_TEXT": "abstract_text",
    "PHR": "phr_text",
    "PROJECT_TERMS": "pref_terms",
    "NIH_SPENDING_CATS": "spending_categories_desc",
    "TOTAL_COST": "award_amount",
    "TOTAL_COST_SUB_PROJECT": "subproject_award_amount",
    "FUNDING_MECHANISM": "funding_mechanism",
    "ACTIVITY": "activity_code",
    "FY": "fiscal_year",
    "ED_INST_TYPE": "organization_type_name",
    "ORG_NAME": "organization_name",
    "ORG_IPF_CODE": "organization_ipf_code",
    "IC_NAME": "admin_agency_name",
    "ADMINISTERING_IC": "admin_agency_code",
}

# RePORTER uses two-letter IC codes; these are the familiar agency acronyms
AGENCY_ACRONYMS = {
    "CA": "NCI",
    "AI": "NIAID",
    "HL": "NHLBI",
    "GM": "NIGMS",
    "AG": "NIA",
    "DK": "NIDDK",
    "NS": "NINDS",
    "OD": "NIH OD",
    "MH": "NIMH",
    "HD": "NICHD",
}

EMERGING_AREAS = [
    "Biotechnology",
    "Bioengineering",
    "Human Genome",
    "Stem Cell Research",
    "Biomedical Imaging",
    "Regenerative Medicine",
    "Machine Learning and Artificial Intelligence",
    "Cancer Genomics",
    "Nanotechnology",
    "Microbiome",
    "Gene Therapy",
]

# Broad recipient types returned by the NIH RePORTER API
ORGANIZATION_TYPE_GROUPS = {
    "10": "Universities and higher education",
    "20": "Research institutes",
    "30": "Independent hospitals",
    "FP": "For-profit companies",
    "NP": "Other domestic nonprofits",
}

