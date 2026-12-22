# Input layout expected by code/04_panel_did.py (row 500)

## Postings (vendor data, Revelio Labs; not public, licence needed)

One csv, one line per country, occupation and month:

| column | type | meaning |
|---|---|---|
| country | text | country name (the paper uses 39 OECD and BRICS countries, with China, Ethiopia, Iran, Egypt and Iceland excluded, paper section 4) |
| onet | text | O*NET-SOC 8-digit code of the vacancy, as in Eloundou et al. (O*NET 27.2), for example 13-1071.00 |
| month | text | YYYY-MM, month in which the vacancy was posted |
| new_postings | number | count of new vacancies posted in the cell (paper section 3.3) |
| mean_salary | number | mean advertised annual salary in the cell, USD (vendor imputes missing salaries, paper footnote 7) |

Sample rules applied by the code (paper section 3.3 and Table 1):
- window August 2021 to October 2025, 51 months;
- within each country, an occupation is kept only if it has a cell with new_postings above zero in every month of the window (balanced panel; the paper says "observations in all months");
- occupations without both exposure and expertise change are dropped;
- each country, occupation and month is given once (the script stops otherwise).

The script writes how many countries, occupations and cells are left after each rule to sample_counts.csv.

## Occupation file

| column | type | meaning |
|---|---|---|
| onet | text | O*NET-SOC 8-digit code |
| exposure | number | Equation (5), out/occ_exposure.csv (column exposure) |
| delta_expertise | number | Equation (6), out/occ_expertise_<backend>.csv (column delta_expertise) |

`--occ` takes the exposure file and `--expertise` the expertise file; the script joins them on onet. One file with both columns also works, as `--occ`. The 2-digit group of Equation (7) is the first two digits of onet.
