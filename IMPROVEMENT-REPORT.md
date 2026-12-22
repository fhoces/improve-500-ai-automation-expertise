# Improvement report: AI, Automation, and Expertise

| | |
|---|---|
| Study | AI, Automation, and Expertise |
| Authors | Bouke Klein Teeselink and Daniel Carey, 2026 |
| Version used | Working paper dated April 17, 2026. Listed at https://sites.google.com/view/boukekleinteeselink/working-papers |
| Census score before | 3 of 7: method described in detail; no code or data published |
| Census score after | 4 of 7: code written by the census project, not run on the authors' data; marks "our code", "occupation exposure built by us from public labels" and "expertise scores not computed (paid calls)" |
| Date | 18 December 2026 (searches, plan, code, checks); 22 December 2026 (second check, corrections, this report) |
| Done by | Claude Opus 5.5 (searches, plan, code and checks) and Claude Opus 5.6 (second check, corrections, report), under the census project's improvement protocol |
| Cost | 10.28 dollars at API list prices: 8.20 for the plan, code and checks of 18 December and 2.08 for the second check of 22 December |

## 1. Summary
The paper compares job postings in occupations more and less exposed to AI, before and after the release of ChatGPT, in
39 countries. In the United States, one standard deviation more exposure goes with a change of -0.024 in log postings
(95 percent interval -0.064 to 0.016, Figure 2, panel a). The authors published no code and no data. This work adds
Python code from the raw inputs to that estimate, which moves the study from 3 to 4 of 7: code now exists, though
it cannot be run to the end without the vendor's job postings and paid calls to a language model.

## 2. What the authors published
The paper only. Places searched on 18 December 2026:

- GitHub: searches on the title, on the authors' names and on the first line of the paper's prompt, and every repository
  of the first author's two accounts. Nothing for this paper. No account was identified for the second author. The
  repositories of the second author's institute hold nothing for it.
- The first author's web pages: the paper is listed, with no link to code or data. The institute's home page does not
  name the paper.
- OSF, Harvard Dataverse and Zenodo: no deposit for this paper.
- openICPSR: not searched. The site answered with an error.
- SSRN: the abstract page was read by the project lead on 15 December 2026. It has no data or code link.
- ResearchGate: refused the script. It was not read.

## 3. What was improved
- `code/01_exposure.py` computes the AI exposure of each occupation (Equation 5) from two public files. It runs on the
  real files and scores 873 occupations. The scores are in `out/occ_exposure.csv`. The four variants are made by the switches of section 8 and are not kept.
- `code/03_expertise.py` scores the expertise of each task with the paper's prompt, then computes how the average changes
  when the exposed tasks are removed (Equation 6). The scoring needs paid calls to GPT-4o and was not run. A stand-in
  that returns made-up scores tests the steps.
- `code/04_panel_did.py` builds the table of occupations by month for each country, estimates Equation 7 (or Equation 9),
  and pools the countries.
- `code/meta.py` is the pooling step, a random-effects average of the country estimates.
- `code/02_check_exposure.py` and `code/05_meta_check.py` make the checks in section 4.
- `out/layout.md` states the postings file the code expects.

## 4. How it was checked
The checks were run by the census project's agents on 18 December and again on 22 December 2026. Before any change, the
second run gave the same files, byte for byte.

- **Main output (United States, -0.024): not run.** The postings are sold under licence.
- **Exposure against Table 2, on real data: agrees.** All 12 printed values are the same at two decimals.
- **Exposure against Table 1: agrees in part.** The table below shows it. The counts differ.
- **Pooling step, on the 39 printed country estimates of Figure 2(a): agrees within rounding.** Ours is -0.0615
  [-0.0936, -0.0293]. The paper prints -0.062 [-0.094, -0.029]. This tests the pooling code only.
- **Test on made-up files: passed, 28 of 28 checks.** The planted effect falls inside its 95 percent interval. The
  estimate and its clustered error equal those of a standard statistics library. No estimate from made-up files is kept.

| Table 1, Panel B | Ours, default | Ours, unrated occupations kept | Printed |
|---|---|---|---|
| Occupations with exposure | 873 | 923 | 889 |
| Mean | 0.3386 | 0.3440 | 0.34 |
| Standard deviation | 0.2196 | 0.2199 | 0.22 |
| 10th percentile | 0.0450 | 0.0473 | 0.05 |
| Median | 0.3531 | 0.3590 | 0.36 |
| 90th percentile | 0.5966 | 0.6042 | 0.60 |
| Occupations with an expertise change | 797 | 836 | 781 |

The second check corrected these points. None changes the exposure scores or the default estimates on made-up files. The
main output has no value of ours to move.

- The prompt file had two reply labels with spaces. The paper prints them with underscores (PDF page 58).
- The switches for weights and unrated occupations changed the exposure but not the expertise change. The occupations
  they added were then dropped before the regression. Both scripts now take the same switches.
- No script joined the exposure and expertise files, so the listed commands did not connect. The panel script now does it.
- Occupations lost at each sample step were dropped in silence. They are now counted. A cell given twice stops the script.
- Three choices were not on the list, and the reasons for four others were wrong or incomplete (`out/choices.tsv`).

Of the 14 checks added, 10 fail on the earlier code, one of them only because a function now takes the prompt as an input.

## 5. What it does not do
- It does not reproduce the -0.024, nor the 39-country average of -0.062. The steps from the postings onward were run on
  made-up files only.
- It gives no expertise scores. The paper's average expertise change (-2.73, Table 1) was not checked.
- The option that calls GPT-4o has never been tried. It saves its scores only at the end, so a failed call loses them.
- It does not cover the month-by-month model (Equation 8), the country correlates (Section 5.1) or the robustness tables.

## 6. Choices the paper does not state
All 18 are in `out/choices.tsv`, with the page and the reason. The ones that matter most:

- Occupations with no importance rating (50 of 923): dropped. This default gives 873 occupations, and the paper prints
  889. So the authors kept some of them, if they used the same O*NET files. Switch: `--unrated equal`, in both scripts.
  The choice is open for the project lead.
- Labels: those given by GPT-4. They match all 12 values of Table 2. The human labels match 2. Switch: `--labels human`.
- First month after the release: November 2022, as in Table 1, Section 3.3 and Equation 8. The text under Equation 7 and
  the note to Figure 1 point to December. Switch: `--post-start 2022-12`.
- Balanced table: an occupation stays if it has postings in all 51 months. The counts in Table 1 are close to that rule
  but do not fit it exactly.
- Standard errors: the small-sample factor does not count the group by month effects. Switch: `--correction nonnested`.

## 7. How to get the data
- Task labels of Eloundou et al.: public, at
  https://raw.githubusercontent.com/openai/GPTs-are-GPTs/main/data/full_labelset.tsv. Save as `inputs/full_labelset.tsv`.
- O*NET 27.2: public (CC BY 4.0), at https://www.onetcenter.org/dl_files/database/db_27_2_text.zip. Take
  `Task Ratings.txt` from the zip and save it in `inputs/`. The checksums of both are in `inputs/SOURCES.tsv`.
- Expertise scores: not published. Making them takes paid calls to GPT-4o for 19,265 tasks. The prompt is in the paper's
  Appendix A2 (PDF pages 57 and 58). Paste it in `code/expertise_prompt.txt`.
- Job postings: sold under licence by Revelio Labs. Nothing was obtained. The vendor's free monthly file has only broad
  occupation groups for the United States, and the method removes all differences between those groups.

Whoever runs the code on the postings can compare with Figure 2(a). The main output matches if the United States
estimate rounds to -0.024, with an interval of -0.064 to 0.016.

## 8. How to run it
Python 3 with pandas, numpy and scipy (statsmodels for the test, PyMuPDF for `05_meta_check.py`). Run with Python
3.11.11, pandas 2.2.3, numpy 1.26.4, scipy 1.13.1, statsmodels 0.14.6 and PyMuPDF 1.27.2.

From the folder `improved/`, with the two public files in `inputs/` (section 7):

```
python3 code/01_exposure.py
python3 code/01_exposure.py --unrated equal --tag unrated_equal
python3 code/01_exposure.py --weights equal --tag equal_weights
python3 code/01_exposure.py --labels human --tag human_labels
python3 code/01_exposure.py --level 6 --tag soc6
python3 code/02_check_exposure.py
python3 code/05_meta_check.py PAPER.pdf
python3 test/run_test.py
python3 code/03_expertise.py --backend file --scores SCORES.csv
python3 code/04_panel_did.py --postings POSTINGS.csv --occ out/occ_exposure.csv --expertise out/occ_expertise_file.csv
```

All but the last two run with the two public files and the paper. The last two need the expertise scores and the postings.
`02_check_exposure.py` makes the variants itself. `test/run_test.py` makes the made-up files it needs. The two stand-in files
it leaves in `test/` (`*_stub.csv`) are not kept. Its result is `test/RESULT.txt`.

## 9. Files
- The authors published no code or data, so there are no original materials to point to but the paper.
- improved/ (the files of this work): `README.md`; `code/`, the scripts, two helper files and a
  placeholder for the prompt; `out/`, the default exposure scores, the checks, the choices and the input layout; `test/`,
  the test and its result; `inputs/SOURCES.tsv`, the addresses and checksums of the public files.
