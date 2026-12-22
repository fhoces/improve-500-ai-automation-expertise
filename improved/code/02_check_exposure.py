"""Diagnostic: our Equation (5) exposure against the paper's printed values.
Table 2 (PDF page 22): beta of twelve named occupations, two decimals.
Table 1 Panel B (PDF page 21): N 889, mean 0.34, SD 0.22, P10 0.05, P50 0.36, P90 0.60.
Also the number of occupations that can have an expertise change (Equation (6)): it needs an unexposed task with a
weight, which the public files settle without any expertise score. Table 1 Panel B prints 781.
Diagnostic only: no switch is chosen by closeness to these numbers. Writes out/checks_exposure.txt."""
import importlib
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT, task_table  # noqa: E402

build = importlib.import_module("01_exposure").build  # the variants are made here, as 01_exposure.py makes them

TABLE2 = [  # title as printed, beta printed, Delta E printed (Delta E kept for the expertise tier)
    ("Industrial Truck and Tractor Operators", 0.05, 2.1),
    ("Hairdressers, Hairstylists, and Cosmetologists", 0.07, 2.9),
    ("Locker Room, Coatroom, and Dressing Room Attendants", 0.04, 0.0),
    ("Marketing Managers", 0.50, 8.6),
    ("Human Resources Specialists", 0.64, 13.8),
    ("Public Relations Specialists", 0.59, 7.8),
    ("Fast Food and Counter Workers", 0.08, -0.9),
    ("Welders, Cutters, Solderers, and Brazers", 0.07, -1.3),
    ("Surgical Assistants", 0.04, -0.2),
    ("First-Line Supervisors of Retail Sales Workers", 0.50, -17.9),
    ("Executive Secretaries and Executive Administrative Assistants", 0.63, -8.0),
    ("Computer User Support Specialists", 0.60, -6.3),
]
TABLE1 = {"N": 889, "mean": 0.34, "SD": 0.22, "P10": 0.05, "P50": 0.36, "P90": 0.60}


def stats(x):
    x = np.asarray(x)
    return {"N": len(x), "mean": x.mean(), "SD": x.std(ddof=1), "P10": np.percentile(x, 10),
            "P50": np.percentile(x, 50), "P90": np.percentile(x, 90)}


def main():
    variants = {"default (IM weights, unrated occupations dropped)": "occ_exposure.csv",
                "unrated occupations on equal weights": "occ_exposure_unrated_equal.csv",
                "equal weights": "occ_exposure_equal_weights.csv",
                "human labels instead of GPT-4 labels": "occ_exposure_human_labels.csv"}
    options = [{}, {"unrated": "equal"}, {"weights": "equal"}, {"labels": "human"}]
    lines = ["Diagnostic: Equation (5) exposure from public data against printed values (row 500).",
             "Verdict words: 'same at 2 decimals' or 'differs'. Diagnostic only; no switch chosen by these.", ""]
    for (label, f), opt in zip(variants.items(), options):
        d = build(**opt)
        lines.append(f"== {label} ({f})")
        same = 0
        for title, b, _ in TABLE2:
            row = d[d["title"] == title]
            if row.empty:
                lines.append(f"Table 2 | {title} | printed {b:.2f} | ours: title not found | differs")
                continue
            ours = row["exposure"].iloc[0]
            ok = round(ours, 2) == b
            same += ok
            lines.append(f"Table 2 | {title} ({row['onet'].iloc[0]}) | printed {b:.2f} | ours {ours:.4f} | "
                         + ("same at 2 decimals" if ok else "differs"))
        lines.append(f"Table 2: {same} of {len(TABLE2)} same at 2 decimals")
        s = stats(d["exposure"])
        for k, v in TABLE1.items():
            ov = s[k]
            fmt = "{:d}" if k == "N" else "{:.2f}"
            ok = (ov == v) if k == "N" else round(ov, 2) == v
            lines.append(f"Table 1 Panel B | {k} | printed {fmt.format(v)} | ours "
                         + (f"{ov:d}" if k == "N" else f"{ov:.4f}") + " | "
                         + ("same" if ok else "differs"))
        t = task_table(**opt)
        n = t[(t["beta"] == 0) & t["w"].notna()]["onet"].nunique()
        lines.append(f"Table 1 Panel B | N with an expertise change | printed 781 | ours {n} | "
                     + ("same" if n == 781 else "differs"))
        lines.append("")
    open(os.path.join(OUT, "checks_exposure.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
