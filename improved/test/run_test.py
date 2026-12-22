"""Execution test on made-up files (row 500). Writes only 'passed' or 'failed' lines to test/RESULT.txt.
Made-up files carry the header line 'MADE UP, FOR EXECUTION ONLY'. No number from them is written anywhere
outside test/, and the coefficient files of the end-to-end run are deleted after the checks."""
import os
import shutil
import subprocess
import sys

import numpy as np
import pandas as pd
import statsmodels.api as sm

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "code"))
import importlib  # noqa: E402

did = importlib.import_module("04_panel_did")
MADE_UP = "MADE UP, FOR EXECUTION ONLY"
results = []


def check(name, ok):
    results.append(f"{name}: {'passed' if ok else 'failed'}")


def write_made_up(df, path):
    with open(path, "w") as f:
        f.write(MADE_UP + "\n")
        df.to_csv(f, index=False)


rng = np.random.default_rng(500)
PLANT = -0.05  # planted effect of one SD of exposure on log postings, made up

# made-up occupations: 4 two-digit groups x 15 codes
occs = [f"{g}-{1000 + i:04d}.00" for g in ("11", "13", "15", "43") for i in range(15)]
occ = pd.DataFrame({"onet": occs, "exposure": rng.uniform(0, 0.7, len(occs)),
                    "delta_expertise": rng.normal(-2, 8, len(occs))})
months = did.WINDOW
rows = []
gaps = set()
for c in ("A", "B", "C"):
    ofe = rng.normal(5, 1, len(occs))
    for j, o in enumerate(occs):
        for m in months:
            if c == "A" and j < 3 and m == "2023-05":
                gaps.add((c, o))
                continue  # planted gap: these three must be dropped by the balance rule
            post = 1.0 if m >= "2022-11" else 0.0
            z = (occ.loc[j, "exposure"] - occ["exposure"].mean()) / occ["exposure"].std()
            lp = ofe[j] + 0.01 * months.index(m) + PLANT * post * z + rng.normal(0, 0.05)
            rows.append({"country": c, "onet": o, "month": m, "new_postings": np.exp(lp),
                         "mean_salary": np.exp(10.5 + rng.normal(0, 0.05))})
post_df = pd.DataFrame(rows)
tmp = os.path.join(HERE, "tmp")
os.makedirs(tmp, exist_ok=True)
write_made_up(post_df, os.path.join(tmp, "postings_madeup.csv"))
write_made_up(occ, os.path.join(tmp, "occ_madeup.csv"))

# 1. balance rule
bal = did.balanced_panel(post_df)
kept = set(map(tuple, bal[["country", "onet"]].drop_duplicates().values))
check("balance rule drops exactly the planted gaps", kept.isdisjoint(gaps) and len(kept) == 3 * 60 - len(gaps))
check("panel balanced, 51 months per kept occupation", (bal.groupby(["country", "onet"])["month"].nunique() == 51).all())

# 2. regressions and planted effect
p = did.prepare(post_df, occ)
res = did.country_regressions(p)
e = res[(res.outcome == "log_postings") & (res.term == "post_x_exposure")]
check("Equation (7) finishes for 3 countries and 2 outcomes", len(res) == 3 * 2 * 2)
check("planted effect inside the 95 percent interval in every country",
      ((e.lower <= PLANT) & (PLANT <= e.upper)).all())
pr = did.pooled(res)
pe = pr[(pr.outcome == "log_postings") & (pr.term == "post_x_exposure")].iloc[0]
check("pooled estimate: planted effect inside its 95 percent interval", pe.lower <= PLANT <= pe.upper)
res9 = did.country_regressions(p, interaction=True)
check("Equation (9) option finishes with three terms", res9.term.nunique() == 3)

# 3. within estimator against dummy-variable OLS on an unbalanced panel (country B, random drops)
d = p[p.country == "B"].copy()
d = d.drop(d.sample(frac=0.15, random_state=1).index)
check("panel used for the estimator test is unbalanced", d.groupby("onet")["month"].nunique().nunique() > 1)
d["x1"] = d.post * d.exposure_z
d["x2"] = d.post * d.delta_expertise_z
b, se, n, G = did.within_ols(d.log_postings.values, d[["x1", "x2"]].values,
                             [d.onet.values, d.group_month.values], d.onet.values, correction="none")
# dummy matrix of full rank: every occupation dummy, group-by-month dummies without the first month of each
# group (the occupation dummies of a group sum to its group-by-month dummies), no intercept
D_occ = pd.get_dummies(d.onet, prefix="o").astype(float)
first = d.groupby(d.onet.str[:2])["month"].transform("min")
gm = d.group_month.where(d.month != first)
D_gm = pd.get_dummies(gm, prefix="gm").astype(float)
Xd = pd.concat([d[["x1", "x2"]], D_occ, D_gm], axis=1)
m = sm.OLS(d.log_postings, Xd).fit(cov_type="cluster",
                                   cov_kwds={"groups": pd.factorize(d.onet)[0], "use_correction": False})
check("dummy matrix has full column rank", np.linalg.matrix_rank(Xd.values) == Xd.shape[1])
check("within estimator equals dummy-variable OLS: coefficients",
      np.allclose(b, m.params[["x1", "x2"]].values, atol=1e-8))
check("within estimator equals dummy-variable OLS: clustered standard errors (no correction)",
      np.allclose(se, m.bse[["x1", "x2"]].values, rtol=1e-6))

# 4. pooling code: tau2 = 0 case returns the inverse-variance mean
from meta import pool  # noqa: E402
yy, ss = np.array([0.1, 0.1, 0.1]), np.array([0.05, 0.1, 0.2])
r = pool(yy, ss)
check("REML pooling of identical estimates returns that estimate with tau2 zero",
      abs(r["estimate"] - 0.1) < 1e-12 and r["tau2"] < 1e-10)

# 5. stub scorer end to end, then the command-line chain on made-up files
s = subprocess.run([sys.executable, os.path.join(ROOT, "code", "03_expertise.py"), "--backend", "stub"],
                   capture_output=True, text=True)
okstub = s.returncode == 0 and open(os.path.join(HERE, "occ_expertise_stub.csv")).readline().strip() == MADE_UP
check("stub expertise scorer runs on all O*NET 27.2 tasks and writes MADE UP files in test/", okstub)
st = pd.read_csv(os.path.join(HERE, "task_expertise_stub.csv"), skiprows=1)
check("stub scores parsed through the printed JSON key, all in 0 to 100", st.expertise.between(0, 100).all())
s = subprocess.run([sys.executable, os.path.join(ROOT, "code", "04_panel_did.py"),
                    "--postings", os.path.join(tmp, "postings_madeup.csv"),
                    "--occ", os.path.join(tmp, "occ_madeup.csv"), "--outdir", tmp], capture_output=True, text=True)
check("04_panel_did.py command line finishes on made-up files",
      s.returncode == 0 and os.path.exists(os.path.join(tmp, "pooled.csv")))

# 6. added at the second check, 22 December 2026
x3 = importlib.import_module("03_expertise")


def run03(*args):
    return subprocess.run([sys.executable, os.path.join(ROOT, "code", "03_expertise.py"), *args], capture_output=True, text=True)


def run04(*args):
    return subprocess.run([sys.executable, os.path.join(ROOT, "code", "04_panel_did.py"),
                           "--postings", os.path.join(tmp, "postings_madeup.csv"), "--outdir", tmp, *args], capture_output=True, text=True)


stub_file = os.path.join(HERE, "occ_expertise_stub.csv")
base = pd.read_csv(stub_file, skiprows=1)
expo = importlib.import_module("01_exposure")
for args, kw in ((["--unrated", "equal"], {"unrated": "equal"}), (["--weights", "equal"], {"weights": "equal"}),
                 (["--level", "6"], {"level": "6"}), (["--labels", "human"], {"labels": "human"})):
    s = run03(*args)
    ok = s.returncode == 0
    if ok:
        new = pd.read_csv(stub_file, skiprows=1)
        ok = set(new["onet"]) == set(expo.build(**kw)["onet"]) and not new.equals(base)
    check(f"switch {' '.join(args)} reaches the expertise change and covers the occupations of the exposure file", ok)
run03()  # back to the default stub files

made_up_prompt = "Occupation: [OCCUPATION TITLE] Task: [TASK DESCRIPTION]"
try:
    ok = x3.fill_prompt(made_up_prompt, "Title X", "Task Y") == "Occupation: Title X Task: Task Y"
except TypeError:
    ok = False
check("title and task go into the prompt", ok)
placeholder = os.path.join(tmp, "placeholder_prompt.txt")
open(placeholder, "w").write("PASTE HERE the prompt of Appendix A2 of the paper.\n")
try:
    x3.read_prompt(placeholder)
    ok = False
except SystemExit:
    ok = True
except AttributeError:
    ok = False
check("the script stops while the prompt file is the placeholder", ok)
check("both spellings of the reply key are read",
      x3.parse_reply('{"expertise_score": 40}') == 40 and x3.parse_reply('{"expertise score": 40}') == 40)

occ[["onet", "exposure"]].to_csv(os.path.join(tmp, "e.csv"), index=False)
occ[["onet", "delta_expertise"]].to_csv(os.path.join(tmp, "d.csv"), index=False)
one = pd.read_csv(os.path.join(tmp, "country_coefficients.csv"))
os.remove(os.path.join(tmp, "country_coefficients.csv"))
s = run04("--occ", os.path.join(tmp, "e.csv"), "--expertise", os.path.join(tmp, "d.csv"))
f = os.path.join(tmp, "country_coefficients.csv")
check("exposure and expertise given as two files give the same estimates as one file",
      s.returncode == 0 and os.path.exists(f) and np.allclose(pd.read_csv(f)["coef"], one["coef"]))
f = os.path.join(tmp, "sample_counts.csv")
pairs = pd.read_csv(f)["country_occupation_pairs"].tolist() if os.path.exists(f) else []
check("the losses of each sample step are written, the planted gaps among them", pairs[:1] + pairs[-1:] == [180, 180 - len(gaps)])
try:
    did.prepare(pd.concat([post_df, post_df.head(1)]), occ)
    ok = False
except SystemExit:
    ok = True
check("a cell given twice stops the panel script", ok)


def fit(prep=None, reg=None):
    r = did.country_regressions(did.prepare(post_df, occ, **(prep or {})), **(reg or {}))
    return r[r.outcome == "log_postings"].reset_index(drop=True)


one = fit()
check("switch --post-start changes the estimate", not np.allclose(fit({"post_start": "2022-12"})["coef"], one["coef"]))
check("switch --std changes the estimate when countries hold different occupations",
      not np.allclose(fit({"std": "occupations"})["coef"], one["coef"], atol=1e-9))
none, nn = fit(reg={"correction": "none"}), fit(reg={"correction": "nonnested"})
check("switch --correction changes the errors only: none below cluster below nonnested",
      (none["se"] < one["se"]).all() and (one["se"] < nn["se"]).all() and np.allclose(none["coef"], nn["coef"]))
k_fe = d.group_month.nunique() - d.onet.str[:2].nunique()
check("effects counted by nonnested = rank of the dummy matrix less the occupation effects",
      k_fe == np.linalg.matrix_rank(Xd.values) - 2 - d.onet.nunique())
shutil.rmtree(tmp)

with open(os.path.join(HERE, "RESULT.txt"), "w") as f:
    f.write("Execution test on made-up files (row 500). Only passed or failed is recorded.\n")
    f.write("\n".join(results) + "\n")
print("\n".join(results))
