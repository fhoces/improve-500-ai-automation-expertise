# Improvement of "AI, Automation, and Expertise" (Klein Teeselink and Carey, working paper of 17 April 2026)

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, for every step behind the main estimate (Figure 2, panel a), with checks on public data and tests on made-up files.
Everything is in `improved/`. It holds none of the authors' materials, no input data and no job postings.

## Where to get the original materials

- **The paper**: working paper dated April 17, 2026, listed at https://sites.google.com/view/boukekleinteeselink/working-papers.
  The authors published no code and no data for it. Section 2 of the report lists the places searched.
- **Prompt for the expertise scores** (Appendix A2, PDF pages 57 and 58): in the paper. It is not copied here. Paste it in
  `improved/code/expertise_prompt.txt`. The script stops with that message until it is filled.
- **Task labels** (Eloundou and others, public): https://raw.githubusercontent.com/openai/GPTs-are-GPTs/main/data/full_labelset.tsv.
  Save as `improved/inputs/full_labelset.tsv`.
- **O*NET 27.2** (public, CC BY 4.0): https://www.onetcenter.org/dl_files/database/db_27_2_text.zip. Take `Task Ratings.txt` from the zip and
  save it in `improved/inputs/`. The checksums are in `improved/inputs/SOURCES.tsv`.
- **Expertise scores**: not published. Making them takes paid calls to GPT-4o on 19,265 tasks, with your own OpenAI key.
- **Job postings by country, occupation and month**: sold under licence by Revelio Labs. Layout expected: `improved/out/layout.md`.

## Running

Python 3 with pandas, numpy and scipy (statsmodels for the test, PyMuPDF for `05_meta_check.py`). From `improved/`, with the two public files in
`inputs/`:

    python3 code/01_exposure.py                      # exposure of each occupation, Equation (5)
    python3 code/02_check_exposure.py                # comparison with the paper's Tables 1 and 2
    python3 code/05_meta_check.py <the paper PDF>    # pooling step on the printed country estimates
    python3 test/run_test.py                         # made-up files, makes the stand-in files in test/

The steps that need the expertise scores and the postings are in `improved/README.md`.
