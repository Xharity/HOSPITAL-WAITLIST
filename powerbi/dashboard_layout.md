# Power BI dashboard layout

Canvas 1280 × 720, white background, theme `theme_hospital.json`. Every visual sits in its own rounded box with an Insight and a So what under it. KPI cards are filled, with the colour bar on the left (amber for problems, indigo for context).

## Page 1: National waiting list

| Zone | Position (x, y, w, h) | Visual | Content |
|---|---|---|---|
| Header | 0, 0, 1280, 64 | Text box | Title and one-line headline |
| KPI row | 24, 76, 1232, 90 | 6 cards | Waiting List · Waiting List YoY % · Share Waiting Over 12 Months · Waiting 18 Months Plus · Share of List (Outpatient) · Share of List (top 5) |
| Top row | y 178, h 262, w 400 at x 24 / 440 / 856 | Line · line · line | Patients at Month End by month · Share Over 12 Months at Month End by case type · Day case and inpatient Patients at Month End |
| Bottom row | y 452, h 262, w 400 at x 24 / 440 / 856 | Line · stacked bar · 100% stacked bar | Age profile trend (indexed to Jan 2018) · Top 5 specialties split by time band group · Time band mix by age profile, latest month |
| Slicers | collapsible right panel | Month, Case type, Specialty, Age profile |

## Page 2: Outpatient clinic flow

| Zone | Position | Visual | Content |
|---|---|---|---|
| KPI row | 24, 76, 1232, 90 | 6 cards | Visits · Median Wait · Long Wait Rate · Morning share · Revenue (and Net Revenue) · Medication Attach Rate (Self pay) |
| Top row | as page 1 | Combo · stacked bar · column | Arrivals and Long Wait Rate by hour · Median time before and after the doctor by session · Morning Median Wait by doctor type |
| Bottom row | as page 1 | 100% stacked column · stacked bar · column | Cover Doctor Share by session · Net Revenue per Visit by payer · Lab Test Rate and Cost per Test by doctor type |
