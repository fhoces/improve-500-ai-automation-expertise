"""Check of the pooling code (meta.py) on printed inputs: the 39 country estimates and 95 percent
intervals of Figure 2 panel (a) (PDF page 29, left panel, read by word position with PyMuPDF), standard
error = (upper - lower) / (2 * 1.959964). Compared with the printed pooled estimate -0.062 [-0.094, -0.029].
Printed inputs, a check of the code only: it adds no level.
Usage: python3 code/05_meta_check.py PATH_TO_THE_PAPER_PDF"""
import hashlib
import os
import re
import sys

import fitz  # PyMuPDF

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT  # noqa: E402
from meta import pool  # noqa: E402

PDF_SHA = "051a69d0dca980fdfa8969f564676929421f61691f30c51ee4948bd263d7d6a8"
PRINTED = (-0.062, -0.094, -0.029)
PAT = re.compile(r"^\s*(-?\d\.\d{3}) \[\s*(-?\d\.\d{3}),\s+(-?\d\.\d{3})\]\s*$")


def read_panel_a(path):
    assert hashlib.sha256(open(path, "rb").read()).hexdigest() == PDF_SHA, "not the scored PDF"
    page = fitz.open(path)[28]
    rows = []
    for b in page.get_text("dict")["blocks"]:
        for ln in b.get("lines", []):
            t = "".join(s["text"] for s in ln["spans"]).replace("−", "-")
            m = PAT.match(t)
            if m and ln["bbox"][0] < page.rect.width / 2:
                rows.append((ln["bbox"][1], *map(float, m.groups())))
    rows.sort()
    pooled = max(rows)  # the pooled line sits lowest on the page
    countries = [r for r in rows if r is not pooled]
    return countries, pooled


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    countries, pooled_line = read_panel_a(sys.argv[1])
    y = [r[1] for r in countries]
    se = [(r[3] - r[2]) / (2 * 1.959964) for r in countries]
    res = pool(y, se)
    neg = sum(v < 0 for v in y)
    below = sum(r[3] < 0 for r in countries)
    above = sum(r[2] > 0 for r in countries)
    L = ["Check of the pooling code on printed inputs (Figure 2 panel (a), PDF page 29). Row 500.",
         f"country lines read: {len(countries)} (paper: 39); pooled line read: {pooled_line[1:]}",
         f"pooled estimate | printed {PRINTED[0]:.3f} | ours {res['estimate']:.4f} | "
         + ("same at 3 decimals" if round(res['estimate'], 3) == PRINTED[0] else
            ("within 0.0015" if abs(res['estimate'] - PRINTED[0]) <= 0.0015 else "differs")),
         f"lower end | printed {PRINTED[1]:.3f} | ours {res['lower']:.4f} | "
         + ("within 0.0015" if abs(res['lower'] - PRINTED[1]) <= 0.0015 else "differs"),
         f"upper end | printed {PRINTED[2]:.3f} | ours {res['upper']:.4f} | "
         + ("within 0.0015" if abs(res['upper'] - PRINTED[2]) <= 0.0015 else "differs"),
         f"tau2 {res['tau2']:.6f}; I2 {res['I2']:.3f} (not printed with this figure)",
         f"negative country estimates | text 28 | ours {neg} | " + ("same" if neg == 28 else "differs"),
         f"intervals below zero | text 15 | ours {below} | " + ("same" if below == 15 else "differs"),
         f"intervals above zero | text 2 | ours {above} | " + ("same" if above == 2 else "differs"),
         "Inputs rounded to 3 decimals: gaps up to about 0.001 are rounding. Printed inputs: no level added."]
    open(os.path.join(OUT, "checks_meta.txt"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
