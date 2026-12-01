# Hospital Waiting List Analytics

**Charity Umoh, Business Analyst | Business Intelligence**

**Power BI | Power Query | DAX | SQL | Python**

Waiting in healthcare happens at two levels: **months on a waiting list** before treatment, and **minutes in the clinic** on the day. This project looks at both.

- **Part 1, national waiting list:** monthly snapshots of everyone waiting for inpatient, day case and outpatient care, January 2018 to March 2021 (453,119 rows).
- **Part 2, outpatient clinic flow:** 29,998 clinic visits over 13 days in November 2019, with arrival, consultation and completion times, doctor type, payer and revenue.

I cleaned and prepared the data, modelled it as two star schemas in Power BI with DAX measures and designed the report pages. I answered each question with SQL, reconciled 61 headline figures in Python, and turned the results into a three page executive brief.

![Part 1: national waiting list](images/brief_page1.png)

[Download the full executive brief (PDF)](report/executive_brief.pdf)

---

## Project overview

Hospital leaders needed to see whether waiting is getting worse, for whom and where, both on the national waiting list and in the outpatient clinic on the day, and what the clinic is missing in revenue.

## Tools and technologies

| Stage | Tools |
|---|---|
| Data source | Eight waiting list CSV files (inpatient, day case and outpatient, 2018 to 2021) and one Excel sheet of 29,998 clinic visits |
| Data cleaning and preparation | Python (pandas), SQL, Power Query |
| Data model | Two star schemas: one for the waiting list and one for clinic visits |
| Measures | DAX |
| Visualisation | Power BI report pages, theme and layout; executive brief |
| Validation | SQL data quality checks and a Python script that recalculates every headline figure |

## Data cleaning and preparation

1. Combined the eight yearly waiting list files into one table, dropped empty unnamed columns and lined up column names that differed between files.
2. Converted the snapshot dates and visit dates from text to date values, and removed extra spaces from specialty, case type and age fields.
3. Labelled blank age profiles and time bands as "Not recorded", and made the over 18 months band read the same way in every file.
4. Cleaned the money columns in the clinic sheet: removed dollar signs, commas and spaces, and turned blank or dash entries into zero.
5. Gave doctor types plain names (permanent, locum and floating), grouped payers into self pay and third party, and grouped visit hours into morning peak, midday, afternoon and evening.
6. Ran eleven data quality checks before loading the model. Eight must pass, including row and patient totals matching the source, no months missing, no duplicate visits, no negative waits and no negative money values. Three are flagged for the reader: 175 rows with no age profile, 2 rows with no time band and 389 visits where completion was recorded before the end of consultation.

## Power BI

| Part | What I built | Files |
|---|---|---|
| Power Query | Loads the eleven cleaned model tables with the correct data types | [`data/model/`](data/model/) |
| Data model | Two star schemas: `fact_waiting_list` with month, specialty, case type, age profile and time band; `fact_visit` with date, hour, doctor type and payer | [`images/model_waiting_list.png`](images/model_waiting_list.png), [`images/model_clinic.png`](images/model_clinic.png) |
| DAX measures | Waiting list, year on year change, share waiting over 12 months, visits, long wait rate, seen within one hour, revenue and net revenue per visit, lab test rate and cost per test | [`powerbi/measures.dax`](powerbi/measures.dax) |
| Report | Two pages, national waiting list, then outpatient clinic flow: KPI cards across the top and each visual in its own box with its insight below it | [`powerbi/dashboard_layout.md`](powerbi/dashboard_layout.md) |
| Theme | Report colours and fonts | [`powerbi/theme_hospital.json`](powerbi/theme_hospital.json) |

![Data model](images/model_waiting_list.png)

![Data model](images/model_clinic.png)

## Analysis areas

1. How the waiting list grew before and during COVID.
2. How long people wait, by type of care, age group and specialty.
3. When clinic patients arrive and where the time on the day goes.
4. How doctor type and locum cover affect waiting times.
5. Revenue and lab costs by payer and doctor type.

## Part 1: the national waiting list

**The question:** is the list getting worse, for whom, and where?

| Theme | Finding | Evidence |
|---|---|---|
| How big is the list | The list grew **almost three times faster** in the COVID year | 584,169 (Mar 2018), 640,441 (Mar 2020), 708,729 (Mar 2021): +3.8% then +10.7% |
| Length of wait | Long waits rose across **all three types of care** | Waiting a year or more: outpatient 32% to 45%, inpatient 19% to 37%, day case 11% to 27% |
| Day case and inpatient trend | Numbers stayed **fairly flat** while waits roughly doubled | Day case peaked at 62,283 (May 2020); inpatient stayed between 19,880 and 24,663 |
| Age profile trend | The list grew among **adults, most of all over 65s** | 65+ up 29%, 16 to 64 up 24% since Jan 2018; children flat |
| Children's waits | Nearly **half of children** on the list had waited a year or more | 46% in March 2021, up from 30% in January 2018; 43% for adults |
| Specialties | Orthopaedics had the largest list; **ENT** had the most people waiting a year or more | Orthopaedics 84,856; ENT 45,213 of 72,391 (62%) |

## Part 2: the outpatient clinic

**The question:** where do patients wait too long on the day, why, and what is the clinic missing in revenue?

![Part 2: outpatient clinic flow](images/brief_page2.png)

| Theme | Finding | Evidence |
|---|---|---|
| When patients arrive | Half arrive between **8am and noon**, and they wait the longest | 49% of visits; 23% of them wait over an hour |
| Where the time goes | Most recorded time comes **before the end of consultation** | Morning median 32 minutes from arrival to end of consultation; about 2 minutes after it |
| Doctor type | Morning visits took **10 minutes longer** with permanent doctors | Median 35 minutes from arrival to end of consultation against 25 for locums |
| How cover is used | **Locum cover goes to the evening**, not the morning rush | 49% of evening patients against 21% of morning patients |
| Revenue by payer | **Self pay** visits brought in $16 per visit after recorded lab costs | Insurance $45, HMO $51; no medicine sales recorded for any self pay visit |
| Lab costs | Permanent doctors accounted for **91%** of recorded lab costs | Lab test in 5.6% of their visits against 2.5% for locums; $50 against $27 per test |

## Recommendations

These are proposals for discussion, based on what the data shows.

1. **Manage the list by time waited, not size.** Monthly share over 12 and 18 months by case type and specialty, with targets and owners.
2. **Target ENT and the over 65s first.**
3. **Set a separate target for children.**
4. **Pilot moving some locum cover into the morning clinic peak**, and compare times before and after.
5. **Look into self pay medicine sales.**

![Findings and recommendations](images/brief_page3.png)

---

## How I validated it

```
waiting list CSVs (8 files) ──┐                                   ┌──► SQL views ──► Python checks ──► charts and brief
                              ├──► staging ──► DuckDB (2 star schemas) ┤
clinic visit sheet ───────────┘                                   └──► model export (CSV) ──► Power BI
```

| Layer | What it does | Files |
|---|---|---|
| **Database** | `fact_waiting_list` (monthly snapshot, 453,119 rows) with month, specialty, case type, age profile and time band dimensions; `fact_visit` (29,998 rows) with date, hour, doctor type and payer dimensions | [`sql/waitlist_01_create_schema.sql`](sql/waitlist_01_create_schema.sql), [`sql/clinic_01_create_schema.sql`](sql/clinic_01_create_schema.sql) |
| **SQL** | 14 views, one per business question, using CTEs, window functions (`LAG` for year on year, `RANK`) and percentiles | [`sql/waitlist_03_analysis_views.sql`](sql/waitlist_03_analysis_views.sql), [`sql/clinic_03_analysis_views.sql`](sql/clinic_03_analysis_views.sql) |
| **Data quality** | 11 checks: 8 blocking (the build stops if any fails) and 3 flagged source issues | [`sql/*_04_data_quality_checks.sql`](sql/) |
| **Python** | Staging and build pipeline, 61 figure reconciliation (SQL view vs raw files), chart generation, PDF rendering | [`python/`](python/) |

### Data model

Both diagrams are drawn from the database catalogue by [`python/draw_data_model.py`](python/draw_data_model.py), so they always match the tables.

![Waiting list data model](images/model_waiting_list.png)

![Clinic data model](images/model_clinic.png)

### Run it

```bash
pip install duckdb pandas openpyxl matplotlib playwright
cd python
python build_database.py          # builds data/hospital.duckdb, runs quality checks, exports data/model/*.csv
python validate_waitlist.py       # 30 figures, exits 1 on any mismatch
python validate_clinic.py         # 31 figures
python make_charts_waitlist.py
python make_charts_clinic.py
python draw_data_model.py         # ER diagrams from the DuckDB catalogue (needs Graphviz)
python render_brief.py            # report/executive_brief.pdf and page images
```

### Data notes

- **The waiting list is a snapshot.** Each month counts everyone waiting on its last day, so months are never added together. List size is always read at a point in time (for example March 2021), and trends compare one month end with another.
- The two waiting list file sets use different labels for the same field ("Speciality" and "Specialty_Name"; "18 Months +" and "18+ Months"). Both are aligned at staging.
- 175 outpatient rows have no age recorded and 2 rows have no time band. They are kept as "Not recorded", not dropped.
- Waiting list thresholds: the time bands start at 12 and 18 months, so "a year or more" means 12 months or more.
- Clinic times: the source's after consultation stamp marks the end of the consultation. "Time to end of consultation" therefore includes the consultation itself.
- In the clinic data, every visit is outpatient, so patient type is not used as a split. 389 visits show completion before the end of consultation; they are kept for wait times and excluded only from time after the doctor.
- Typefaces: Source Serif 4 and Public Sans, both under the SIL Open Font License, bundled in `assets/fonts`.
- Waiting list source: national inpatient, day case and outpatient waiting list open data, via a public GitHub copy of the files.

---

**Tools:** SQL (DuckDB), Python (pandas, matplotlib), Power BI, Excel

[Connect with me on LinkedIn](https://www.linkedin.com/in/umoh-charity-7065a5105/)
