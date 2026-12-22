"""Equation (5) of the paper: occupation exposure = importance-weighted mean of the task beta
(Eloundou et al. 2024) over the occupation's O*NET 27.2 tasks, weights normalized within the occupation.

Switches:
  --weights IM|equal        IM = O*NET Task Ratings, scale IM (default); equal = every task the same weight
  --unrated drop|equal      occupations with no IM-rated task: drop (default) or fall back to equal weights
  --level 8|6               8-digit O*NET-SOC codes (default) or 6-digit SOC (mean over the 8-digit codes'
                            tasks pooled, IM weights kept)
  --labels gpt4|human       GPT-4 labels (default) or human labels of Eloundou et al.
Give the same switches to 03_expertise.py, so that both measures cover the same occupations.
Output: out/occ_exposure[_<tag>].csv with onet, title, exposure, n_tasks, n_weighted."""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT, task_table, weighted_mean  # noqa: E402


def build(weights="IM", unrated="drop", level="8", labels="gpt4"):
    t = task_table(weights, unrated, labels, level)
    expo = weighted_mean(t, "beta").rename("exposure")
    out = t.groupby("onet").agg(title=("title", "first"), n_tasks=("task_id", "size"),
                             n_weighted=("w", lambda s: s.notna().sum())).join(expo, how="inner")
    return out.reset_index()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--weights", default="IM", choices=["IM", "equal"])
    p.add_argument("--unrated", default="drop", choices=["drop", "equal"])
    p.add_argument("--level", default="8", choices=["8", "6"])
    p.add_argument("--labels", default="gpt4", choices=["gpt4", "human"])
    p.add_argument("--tag", default="")
    a = p.parse_args()
    out = build(a.weights, a.unrated, a.level, a.labels)
    assert out["exposure"].between(0, 1).all()
    assert out["onet"].is_unique
    os.makedirs(OUT, exist_ok=True)
    name = "occ_exposure" + (f"_{a.tag}" if a.tag else "") + ".csv"
    out.to_csv(os.path.join(OUT, name), index=False)
    print(f"{name}: {len(out)} occupations")


if __name__ == "__main__":
    main()
