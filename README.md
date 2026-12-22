# Inside the NIH research portfolio

**Amanda Middelthon · DSC 530 Projects 1 and 2 · DSC 540 final project**

How did NIH project records and recorded awards change from FY2010 to FY2025, and how prominent was the **Biotechnology** spending category? The final analysis finds that Biotechnology appeared on **17.9%** of NIH-administered project-year records in FY2010 and **18.8%** in FY2025. Its recorded awards rose from **$6.3 billion** to **$8.8 billion** in nominal dollars, while its share of all recorded award dollars stayed near one-fifth. These are descriptive results, not evidence of why funding changed.

**Start with the work:** [Open the rendered site](site/dist/index.html) · [Explore the interactive dashboard](site/dist/dashboard.html) · [Read the results and figures](site/dist/results.html) · [View the slides](site/assets/nih_portfolio_slides.pdf)

![Biotechnology's share of NIH-administered project-year records changed from 17.9% in FY2010 to 18.8% in FY2025, while Bioengineering rose from 10.9% to 15.6%.](site/dist/results_files/figure-html/unnamed-chunk-5-1.png)

The final site uses the exact NIH RCDC **Biotechnology spending category**. It includes records also labeled Bioengineering, but counts each Biotechnology record once. Its denominator is NIH-administered project-year records in each year. The separate FY2026 examples use a **preferred project term** because the saved API snapshot lacks spending categories; they are not part of the historical trend. Award dollars are not inflation adjusted, and parent and subproject costs can overlap. [Methods and source notes](site/dist/data.html) explain the limits.

## Follow the work

| Stage | Open | Purpose |
|---|---|---|
| Collect and validate | [DSC 530 Project 1 notebook](notebooks/Project%201/project1.ipynb) · [validation tables](notebooks/Project%201/data_clean/) | Downloads NIH RePORTER API and ExPORTER records, constructs project and funding masters, and checks row counts and duplicates. |
| Analyze funding | [DSC 530 Project 2 notebook](notebooks/Project%202/project2.ipynb) · [compact summary tables](notebooks/Project%202/data_summary/) | Examines topics, organizations, funding agencies, and biotechnology related areas using the Project 1 datasets. Its cohort and framing differ from the narrower final site. |
| Tell the final story | [DSC 540 site source](site/index.qmd) · [results](site/results.qmd) · [dashboard](site/dashboard.qmd) · [recent examples](site/recent.qmd) | Presents the NIH-administered historical comparison, figures, interactive views, and a distinct FY2026 snapshot. |

The rendered site is checked in so the figures and dashboard can be viewed immediately. The Quarto source, notebooks, analysis scripts, and compact CSVs are editable. Original coursework remains in its original folders; this repository has its own history.

## Data and reproducibility

The data come from the [NIH RePORTER API](https://api.reporter.nih.gov/) and [NIH ExPORTER project files](https://reporter.nih.gov/exporter). NIH's [RCDC documentation](https://report.nih.gov/funding/categorical-spending/rcdc) describes the overlapping spending categories. The collection notebook and [shared functions](notebooks/project_functions.py) record the acquisition and validation steps. The [Project 2 summary builder](notebooks/build_project2_summaries.py) and [final analysis script](scripts/build_analysis.py) show how the supplied summary CSVs were derived.

Large raw downloads and master datasets are omitted. To rebuild the full analysis, collect the Project 1 files first, run the Project 2 notebook from `notebooks/Project 2`, and give the final script a directory containing `project_info_2010.csv` through `project_info_2026.csv`:

```sh
python scripts/build_analysis.py --source /path/to/project_years
python scripts/prepare_site_data.py
python scripts/make_slides.py
cd site && quarto render
```

The final site can be rendered from the included compact CSVs without downloading the raw data. It needs Quarto, R, and the R packages `tidyverse`, `scales`, `gt`, `gtExtras`, and `plotly`. The Python scripts use the standard library plus `reportlab` for slides; the collection notebooks additionally use `pandas`, `requests`, `matplotlib`, `selenium`, and Jupyter. See [requirements.txt](requirements.txt) and [R-packages.txt](R-packages.txt).

The summary tables are derived from NIH public data. The notebooks report their original validation outcomes, but rerunning all collection and validation cells requires the omitted multi-gigabyte source files and network access. The separate FY2026 API snapshot is incomplete and should not be combined with FY2010–FY2025 trends.
