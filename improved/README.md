# Improvement of "AI, Automation, and Expertise" (Klein Teeselink and Carey, working paper of 17 April 2026)

Census row 500. What was improved and how it was checked: [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).
Code written from the paper; the authors published no code and no data. The job postings
are a vendor product (Revelio Labs) and are not here. Built on 2026-12-18, checked a second time and
corrected on 2026-12-22.

## What each script does (code/)

| script | what it does | output |
|---|---|---|
| common.py | reads the O*NET 27.2 tasks with the Eloundou et al. beta and the O*NET importance weight | |
| 01_exposure.py | Equation (5): occupation exposure, importance-weighted mean of the task beta | out/occ_exposure.csv |
| 02_check_exposure.py | our exposure against Table 2 (twelve occupations) and Table 1 Panel B, diagnostic | out/checks_exposure.txt |
| 03_expertise.py | Appendix A2: scores each task with the paper's prompt (code/expertise_prompt.txt is a placeholder: paste the prompt of Appendix A2, PDF pages 57 and 58, there; the script stops with that message until it is filled); Equation (6), change in expertise after removing tasks with beta above 0 | test/ (stub) or out/ (real scores) |
| 04_panel_did.py | balanced occupation-by-month panel per country, Equation (7) (or (9)) per country with occupation and 2-digit group by month fixed effects, clustered by occupation, then REML pooling | country_coefficients.csv, pooled.csv, sample_counts.csv |
| meta.py | random-effects meta-analysis with a REML between-country variance | |
| 05_meta_check.py | meta.py on the 39 printed country estimates of Figure 2(a), against the printed pooled value | out/checks_meta.txt |

test/run_test.py runs the chain on made-up files (header line "MADE UP, FOR EXECUTION ONLY") and writes only
passed or failed to test/RESULT.txt.

## How to run

    python3 code/01_exposure.py                      # default; switches --weights, --unrated, --level, --labels, --tag
    python3 code/02_check_exposure.py                # builds the variants itself (see Switches)
    python3 code/03_expertise.py --backend file --scores <task scores csv>   # or --backend openai (paid)
    python3 code/04_panel_did.py --postings <postings csv> --occ out/occ_exposure.csv --expertise out/occ_expertise_file.csv
    python3 code/05_meta_check.py <the paper PDF>
    python3 test/run_test.py

Python 3 with pandas, numpy, scipy, statsmodels (test only) and PyMuPDF (05 only).

## Switches

Only out/occ_exposure.csv (the default) is kept. The variants are made by 01 with the switches below, tagged
`--tag unrated_equal`, `equal_weights`, `human_labels` or `soc6`. 02 builds the first three itself. test/run_test.py makes the
made-up stand-in files test/*_stub.csv, which are not kept.

- 01: --weights IM|equal; --unrated drop|equal (occupations with no IM-rated task); --level 8|6;
  --labels gpt4|human. The variants: `--unrated equal --tag unrated_equal`, `--weights equal --tag equal_weights`,
  `--labels human --tag human_labels`, `--level 6 --tag soc6`.
- 03: --backend stub|openai|file; --prompt FILE; --limit N; and --weights, --unrated, --level, --labels as in 01. Give
  01 and 03 the same values.
- 04: --post-start 2022-11|2022-12; --std pairs|occupations; --interaction (Equation (9)); --correction cluster|nonnested|none.

Every choice the paper does not settle is in out/choices.tsv.

## Inputs and how to get them

- inputs/full_labelset.tsv: public task labels of Eloundou et al. (github.com/openai/GPTs-are-GPTs, data/).
- inputs/Task Ratings.txt: O*NET 27.2 (onetcenter.org, db_27_2_text.zip, CC BY 4.0).
- Addresses and sha256 in inputs/SOURCES.tsv.
- Task expertise scores: not published by the authors. Made by calling GPT-4o with the printed prompt on
  19,265 tasks (paid; snapshot and settings not printed), with an OpenAI key.
- Postings by country, O*NET occupation and month (layout in out/layout.md): Revelio Labs, under a licence
  from the vendor. The vendor's free monthly release gives the United States only by 2-digit SOC group, from
  January 2022. Equation (7) absorbs all variation at that level, so it cannot stand in.

## What was checked

- Exposure, real public data: Table 2, 12 of 12 values the same at two decimals; Table 1 Panel B moments
  (out/checks_exposure.txt).
- Pooling code on printed inputs: Figure 2(a) pooled estimate and interval (out/checks_meta.txt).
- Made-up chain: test/RESULT.txt.
- The main output (United States, Figure 2(a)) cannot be checked without the postings.

The search for the authors' materials found no package: see IMPROVEMENT-REPORT.md, section 2.
