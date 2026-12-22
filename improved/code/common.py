"""Shared helpers for row 500 (AI, Automation, and Expertise; Klein Teeselink and Carey, 2026).
Paths are relative to the working folder (the parent of code/)."""
import os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUTS = os.path.join(ROOT, "inputs")
OUT = os.path.join(ROOT, "out")


LABELS = {"E0": 0.0, "E1": 1.0, "E2": 0.5}


def task_table(weights="IM", unrated="drop", labels="gpt4", level="8"):
    """O*NET 27.2 tasks with the Eloundou et al. beta and an importance weight.

    weights: "IM" (O*NET importance rating, paper equation (5)) or "equal".
    Tasks with no IM rating get weight NaN under "IM" (dropped later, a choice in choices.tsv).
    unrated: occupations with no rated task at all: "drop", or "equal" (weight 1 for each of their tasks).
    labels: "gpt4" (the beta column of the public file, which equals its GPT-4 labels) or "human".
    level: "8" keeps the O*NET-SOC code; "6" cuts onet to the 6-digit SOC code."""
    e = pd.read_csv(os.path.join(INPUTS, "full_labelset.tsv"), sep="\t")
    e = e.rename(columns={"O*NET-SOC Code": "onet", "Task ID": "task_id", "Task": "task", "Title": "title"})
    e["task_id"] = e["task_id"].astype(int)
    if labels == "human":
        e["beta"] = e["human_exposure_agg"].map(LABELS)
        assert e["beta"].notna().all()
    e = e[["onet", "task_id", "task", "title", "beta"]]
    if weights == "IM":
        r = pd.read_csv(os.path.join(INPUTS, "Task Ratings.txt"), sep="\t")
        r = r[r["Scale ID"] == "IM"].rename(columns={"O*NET-SOC Code": "onet", "Task ID": "task_id", "Data Value": "w"})
        e = e.merge(r[["onet", "task_id", "w"]], on=["onet", "task_id"], how="left")
    elif weights == "equal":
        e["w"] = 1.0
    else:
        raise ValueError(weights)
    if unrated == "equal":
        e.loc[e.groupby("onet")["w"].transform(lambda s: s.isna().all()), "w"] = 1.0
    if level == "6":
        e["onet"] = e["onet"].str[:7]
    return e


def weighted_mean(df, value, weight="w", by="onet"):
    d = df.dropna(subset=[value, weight])
    g = d.assign(_wv=d[value] * d[weight]).groupby(by)
    return g["_wv"].sum() / g[weight].sum()
