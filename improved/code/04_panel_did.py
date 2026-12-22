"""Occupation-by-month postings panel per country and Equation (7) (or (9)) per country, then the
random-effects pooling across countries (meta.py). Paper: data section 3.3 and section 4.

Inputs (layout in out/layout.md):
  --postings  csv: country, onet (O*NET-SOC 8-digit code), month (YYYY-MM), new_postings, mean_salary
  --occ       csv: onet, exposure (from 01_exposure.py)
  --expertise csv: onet, delta_expertise (from 03_expertise.py); leave out when --occ holds both columns
Switches:
  --post-start 2022-11|2022-12   first post month (November 2022 in section 3.3, Table 1 and Equation (8);
                                 "after November 2022" below Equation (7) and December 2022 in the figure notes)
  --std pairs|occupations        pooled standardization over occupation-country pairs in the sample
                                 (default) or over distinct occupations
  --interaction                  Equation (9): adds Post x Exposure x Delta Expertise
  --correction cluster|nonnested|none
                                 small-sample factor G/(G-1) * (N-1)/(N-K). cluster (default): K = regressors only.
                                 nonnested: K also counts the 2-digit group by month effects, which are not nested
                                 in the occupation clusters. none: no factor
  --outdir DIR                   default out/
Window: August 2021 to October 2025 (51 months). Balanced: an occupation is kept in a country only if it
has a cell with new_postings > 0 in every month of the window.
What each step leaves out is printed and written to sample_counts.csv; a cell given twice stops the script."""
import argparse
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT  # noqa: E402
from meta import pool  # noqa: E402

WINDOW = pd.period_range("2021-08", "2025-10", freq="M").astype(str).tolist()


def demean(M, groups, tol=1e-13, maxit=100000):
    """Alternating projections: remove the means of every fixed-effect grouping until stable."""
    M = np.array(M, dtype=float, copy=True)
    codes = [pd.factorize(g)[0] for g in groups]
    counts = [np.bincount(c) for c in codes]
    for _ in range(maxit):
        delta = 0.0
        for c, n in zip(codes, counts):
            for j in range(M.shape[1]):
                means = np.bincount(c, weights=M[:, j]) / n
                M[:, j] -= means[c]
                delta = max(delta, np.abs(means).max())
        if delta < tol:
            break
    return M


def within_ols(y, X, groups, cluster, correction="cluster", k_fe=0):
    Z = demean(np.column_stack([y, X]), groups)
    yt, Xt = Z[:, 0], Z[:, 1:]
    XtX_inv = np.linalg.inv(Xt.T @ Xt)
    b = XtX_inv @ Xt.T @ yt
    e = yt - Xt @ b
    cl = pd.factorize(cluster)[0]
    G = cl.max() + 1
    S = np.zeros((G, Xt.shape[1]))
    np.add.at(S, cl, Xt * e[:, None])
    V = XtX_inv @ (S.T @ S) @ XtX_inv
    n, k = Xt.shape
    if correction == "nonnested":
        k += k_fe
    if correction != "none":
        V *= G / (G - 1) * (n - 1) / (n - k)
    return b, np.sqrt(np.diag(V)), n, G


def balanced_panel(p):
    p = p[p["month"].isin(WINDOW) & (p["new_postings"] > 0)]
    full = p.groupby(["country", "onet"])["month"].nunique()
    keep = full[full == len(WINDOW)].index
    return p.set_index(["country", "onet"]).loc[keep].reset_index()


def count(log, step, p):
    log.append({"step": step, "countries": p["country"].nunique(), "country_occupation_pairs":
                len(p[["country", "onet"]].drop_duplicates()), "cells": len(p)})


def prepare(postings, occ, std="pairs", post_start="2022-11", log=None):
    log = [] if log is None else log
    if postings.duplicated(["country", "onet", "month"]).any() or occ["onet"].duplicated().any():
        raise SystemExit("a country, occupation and month cell (or an occupation) is given twice")
    count(log, "postings file", postings)
    count(log, "in the 51 months, postings above zero",
          postings[postings["month"].isin(WINDOW) & (postings["new_postings"] > 0)])
    p = balanced_panel(postings)
    count(log, "occupations with all 51 months", p)
    p = p.merge(occ[["onet", "exposure", "delta_expertise"]], on="onet", how="inner")
    count(log, "occupation found in the occupation file", p)
    p = p.dropna(subset=["exposure", "delta_expertise"])
    count(log, "with exposure and expertise change", p)
    if p.empty:
        raise SystemExit("no occupation left: " + "; ".join(f"{r['step']}: {r['cells']} cells" for r in log))
    base = p.drop_duplicates(["country", "onet"]) if std == "pairs" else p.drop_duplicates("onet")
    for v in ("exposure", "delta_expertise"):
        p[v + "_z"] = (p[v] - base[v].mean()) / base[v].std(ddof=1)
    p["post"] = (p["month"] >= post_start).astype(float)
    p["group_month"] = p["onet"].str[:2] + "_" + p["month"]
    p["log_postings"] = np.log(p["new_postings"])
    p["log_salary"] = np.log(p["mean_salary"])
    return p


def country_regressions(p, interaction=False, correction="cluster"):
    terms = ["post_x_exposure", "post_x_delta_expertise"] + (["post_x_exposure_x_delta"] if interaction else [])
    rows = []
    for c, d in p.groupby("country"):
        X = [d["post"] * d["exposure_z"], d["post"] * d["delta_expertise_z"]]
        if interaction:
            X.append(d["post"] * d["exposure_z"] * d["delta_expertise_z"])
        X = np.column_stack(X)
        for outcome in ("log_postings", "log_salary"):
            dd = d.dropna(subset=[outcome])
            keep = d[outcome].notna().values
            k_fe = dd["group_month"].nunique() - dd["onet"].str[:2].nunique()
            b, se, n, G = within_ols(dd[outcome].values, X[keep], [dd["onet"].values, dd["group_month"].values],
                                     dd["onet"].values, correction, k_fe)
            for t, bi, si in zip(terms, b, se):
                rows.append({"country": c, "outcome": outcome, "term": t, "coef": bi, "se": si,
                             "lower": bi - 1.959964 * si, "upper": bi + 1.959964 * si, "n_obs": n, "n_occ": G})
    return pd.DataFrame(rows)


def pooled(res):
    out = []
    for (o, t), d in res.groupby(["outcome", "term"]):
        r = pool(d["coef"], d["se"])
        out.append({"outcome": o, "term": t, **r})
    return pd.DataFrame(out)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--postings", required=True)
    a.add_argument("--occ", required=True)
    a.add_argument("--expertise")
    a.add_argument("--post-start", default="2022-11", choices=["2022-11", "2022-12"])
    a.add_argument("--std", default="pairs", choices=["pairs", "occupations"])
    a.add_argument("--interaction", action="store_true")
    a.add_argument("--correction", default="cluster", choices=["cluster", "nonnested", "none"])
    a.add_argument("--outdir", default=OUT)
    a = a.parse_args()
    rd = lambda f: pd.read_csv(f, comment=None, skiprows=1 if open(f).readline().startswith("MADE UP") else 0,
                               dtype={"onet": str, "month": str})
    occ = rd(a.occ)
    if a.expertise:
        occ = occ[["onet", "exposure"]].merge(rd(a.expertise)[["onet", "delta_expertise"]], on="onet", how="outer")
    log = []
    p = prepare(rd(a.postings), occ, a.std, a.post_start, log)
    log = pd.DataFrame(log)
    print(log.to_string(index=False))
    res = country_regressions(p, a.interaction, a.correction)
    pr = pooled(res)
    os.makedirs(a.outdir, exist_ok=True)
    log.to_csv(os.path.join(a.outdir, "sample_counts.csv"), index=False)
    res.to_csv(os.path.join(a.outdir, "country_coefficients.csv"), index=False)
    pr.to_csv(os.path.join(a.outdir, "pooled.csv"), index=False)
    print(f"countries {res['country'].nunique()}, rows {len(res)}; files in {a.outdir}")


if __name__ == "__main__":
    main()
