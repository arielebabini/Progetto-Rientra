#!/usr/bin/env python3
"""
experiments/rq2/scripts/generate_rq2_plots.py
─────────────────────────────────────
Generates publication-quality figures for Research Question 2 (RQ2):
  1. Main Mandatory Figure: Execution Time (ETL vs Pellet Reasoning) with Median ± IQR.
     Marks N_fail = 27 as OOM non-completion without assigning artificial timings.
  2. Recommended Additional Figure: Knowledge Base Size (Pre- vs Post-Reasoning Triples)
     demonstrating linear ETL scaling vs Pellet combinatorial saturation.

Outputs saved in:
  - experiments/rq2/results/figures/fig_rq2_execution_time.png (and .pdf)
  - experiments/rq2/results/figures/fig_rq2_kb_growth.png (and .pdf)
"""

from __future__ import annotations

import csv
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

# Set academic font and style
plt.rcParams.update({
    "font.family": "serif",
    "font.size": 11,
    "axes.labelsize": 12,
    "axes.titlesize": 13,
    "legend.fontsize": 10.5,
    "xtick.labelsize": 10.5,
    "ytick.labelsize": 10.5,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})

RQ2_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = RQ2_DIR / "results"
FIGURES_DIR = RESULTS_DIR / "figures"
FIGURES_DIR.mkdir(parents=True, exist_ok=True)
SCALABILITY_CSV = RESULTS_DIR / "rq2_scalability.csv"
REPS_26_27_CSV = RESULTS_DIR / "rq2_n26_n27_5runs.csv"

# ── 1. Gather & Compute Data ──────────────────────────────────────────────────
# Workload data structures: N -> list of run dicts
data_by_n: dict[int, list[dict]] = {1: [], 5: [], 10: [], 20: [], 26: [], 27: [], 50: [], 100: []}

# Load standard scalability CSV (N = 1, 5, 10, 20, 50, 100)
with open(SCALABILITY_CSV, mode="r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for raw_r in reader:
        r = {k.strip(): (v.strip() if v else "") for k, v in raw_r.items()}
        n = int(r["dimension_N"])
        if n in data_by_n:
            t_morph = float(r["t_morph_s"]) if r.get("t_morph_s") else None
            t_pellet = float(r["t_pellet_s"]) if r.get("t_pellet_s") else None
            pre_triples = int(r["triples_pre_pellet"]) if r.get("triples_pre_pellet") else None
            post_triples = int(r["triples_post_pellet"]) if r.get("triples_post_pellet") else None
            status = r.get("status", "")

            data_by_n[n].append({
                "t_morph": t_morph,
                "t_pellet": t_pellet,
                "pre_triples": pre_triples,
                "post_triples": post_triples,
                "status": status,
            })

# Load exact 5 runs for N=26 and N=27
if REPS_26_27_CSV.exists():
    with open(REPS_26_27_CSV, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for raw_r in reader:
            r = {k.strip(): (v.strip() if v else "") for k, v in raw_r.items()}
            n = int(r["dimension_N"])
            t_morph = float(r["t_morph"]) if r.get("t_morph") else None
            t_pellet = float(r["t_pellet"]) if r.get("t_pellet") else None
            pre_triples = int(r["triples_pre"]) if r.get("triples_pre") else None
            post_triples = int(r["triples_post"]) if r.get("triples_post") else None
            status = r.get("status", "")

            data_by_n[n].append({
                "t_morph": t_morph,
                "t_pellet": t_pellet,
                "pre_triples": pre_triples,
                "post_triples": post_triples,
                "status": status,
            })


# Compute statistics (Median, Q1, Q3, IQR)
def calc_stats(values: list[float]) -> tuple[float, float, float]:
    """Returns (median, q1, q3)"""
    if not values:
        return 0.0, 0.0, 0.0
    arr = np.array(values)
    med = float(np.median(arr))
    q1 = float(np.percentile(arr, 25))
    q3 = float(np.percentile(arr, 75))
    return med, q1, q3


# ── Figure 1: Execution Time (ETL vs Pellet Reasoning) ────────────────────────
fig, ax = plt.subplots(figsize=(9, 5.4))

# ETL data points (all N up to 100)
n_etl = [1, 5, 10, 20, 26, 50, 100]
etl_medians, etl_q1, etl_q3 = [], [], []
for n in n_etl:
    vals = [d["t_morph"] for d in data_by_n[n] if d["t_morph"] is not None]
    m, q1, q3 = calc_stats(vals)
    etl_medians.append(m)
    etl_q1.append(q1)
    etl_q3.append(q3)

# Pellet data points (only up to N=26; N >= 27 is OOM)
n_pellet = [1, 5, 10, 20, 26]
pellet_medians, pellet_q1, pellet_q3 = [], [], []
for n in n_pellet:
    vals = [d["t_pellet"] for d in data_by_n[n] if d["t_pellet"] is not None and "SUCCESS" in d["status"]]
    m, q1, q3 = calc_stats(vals)
    pellet_medians.append(m)
    pellet_q1.append(q1)
    pellet_q3.append(q3)

# Error bar formatting (asymmetrical [med - q1, q3 - med])
etl_err = np.array([[m - q1 for m, q1 in zip(etl_medians, etl_q1)],
                    [q3 - m for m, q3 in zip(etl_medians, etl_q3)]])
pellet_err = np.array([[m - q1 for m, q1 in zip(pellet_medians, pellet_q1)],
                       [q3 - m for m, q3 in zip(pellet_medians, pellet_q3)]])

# Plot Series 1: ETL (Morph-KGC)
ax.errorbar(
    n_etl, etl_medians, yerr=etl_err,
    fmt="-o", color="#1d4ed8", ecolor="#93c5fd", elinewidth=2, capsize=4, capthick=1.5,
    markersize=6, linewidth=2, label="ETL Materialization (Morph-KGC, Median ± IQR)",
    zorder=4
)

# Plot Series 2: Pellet Reasoning
ax.errorbar(
    n_pellet, pellet_medians, yerr=pellet_err,
    fmt="-s", color="#b91c1c", ecolor="#fca5a5", elinewidth=2, capsize=4, capthick=1.5,
    markersize=6, linewidth=2, label=r"Pellet DL Reasoner (Median ± IQR, $N \leq 26$)",
    zorder=4
)

# Critical Boundary Line: N = 27
ax.axvline(x=27, color="#dc2626", linestyle="--", linewidth=1.8, zorder=3,
           label="OOM Boundary ($N_{fail}=27$, Heap Limit: 10 GB)")

# Shaded OOM Region for N >= 27 (indicating non-completion without assigning an artificial time)
ax.axvspan(27, 105, color="#fee2e2", alpha=0.35, hatch="//", zorder=1,
           label=r"Reasoning Non-Completion Zone ($N \geq 27$)")

# Annotate N = 26 (N_max) positioned with balanced margins between y-axis and x=27 line
ax.annotate(
    f"$N_{{max}} = 26$\n({pellet_medians[-1]:.1f}s)",
    xy=(26, pellet_medians[-1]),
    xytext=(13.5, 72),
    ha="center",
    va="center",
    arrowprops=dict(arrowstyle="->", color="#b91c1c", lw=1.5),
    fontweight="bold",
    color="#991b1b",
    bbox=dict(boxstyle="round,pad=0.35", fc="#fee2e2", ec="#b91c1c", lw=1),
    zorder=5
)

# Text box inside the OOM region placed cleanly in the mid-right
ax.text(66, 32, "REASONING NON-COMPLETION\n• SWRL RETE Join Explosion\n• JVM Heap Exhaustion (>10,240 MB)\n• Runs at N = 27, 50, 100 failed",
        ha="center", va="center", color="#991b1b", fontsize=9.5, fontweight="bold",
        bbox=dict(boxstyle="square,pad=0.6", fc="#ffffff", ec="#f87171", lw=1.2, ls="--"),
        zorder=5)

ax.set_xlabel("Number of Ingested Workers ($N$)")
ax.set_ylabel("Execution Time (seconds)")
ax.set_title("RQ2: Scalability and Reasoning Saturation Boundary (ETL vs. Pellet)", pad=12, fontweight="bold")
ax.set_xlim(0, 105)
ax.set_ylim(-2, 88)
ax.grid(True, linestyle=":", alpha=0.6, zorder=0)
# Place legend in upper-right to leave plenty of room on the left
ax.legend(loc="upper right", framealpha=0.95, facecolor="#ffffff", edgecolor="#cbd5e1")

fig1_png = FIGURES_DIR / "fig_rq2_execution_time.png"
fig1_pdf = FIGURES_DIR / "fig_rq2_execution_time.pdf"
plt.savefig(fig1_png)
plt.savefig(fig1_pdf)
plt.close(fig)
print(f"✓ Generated Main Figure 1:\n  • {fig1_png}\n  • {fig1_pdf}")


# ── Figure 2: Knowledge Base Size (Pre- vs Post-Reasoning Triples) ─────────────
fig, ax = plt.subplots(figsize=(9, 5.2))

# Pre-triples data
n_kb = [1, 5, 10, 20, 26, 27, 50, 100]
pre_triples = [data_by_n[n][0]["pre_triples"] for n in n_kb]

# Post-triples data (only valid for N <= 26)
n_post = [1, 5, 10, 20, 26]
post_triples = [data_by_n[n][0]["post_triples"] for n in n_post]

# Plot Pre-reasoning line (linear growth)
ax.plot(n_kb, pre_triples, "-o", color="#047857", linewidth=2.2, markersize=6,
        label=r"Pre-Reasoning Triples (Materialized by ETL, Linear $\mathcal{O}(N)$)", zorder=4)

# Plot Post-reasoning line
ax.plot(n_post, post_triples, "--s", color="#7c3aed", linewidth=2, markersize=6,
        label=r"Post-Reasoning Triples (Pellet DL Closure, $N \leq 26$)", zorder=4)

# Boundary line and shaded area
ax.axvline(x=27, color="#dc2626", linestyle="--", linewidth=1.8, zorder=3,
           label="OOM Barrier ($N_{fail} = 27$)")
ax.axvspan(27, 105, color="#fee2e2", alpha=0.25, hatch="//", zorder=1)

# Annotate N = 100 point above the line in the top space
ax.annotate(
    f"Linear ETL: 91,174 triples\n(completed in 2.84s total)",
    xy=(100, pre_triples[-1]),
    xytext=(72, 98000),
    ha="center",
    va="center",
    arrowprops=dict(arrowstyle="->", color="#047857", lw=1.5),
    fontweight="bold",
    color="#065f46",
    bbox=dict(boxstyle="round,pad=0.35", fc="#d1fae5", ec="#059669", lw=1),
    zorder=5
)

# Annotate N = 26 point with balanced margins between y-axis and x=27 line
ax.annotate(
    f"$N_{{max}} = 26$\n(46,594 triples)",
    xy=(26, post_triples[-1]),
    xytext=(13.5, 62000),
    ha="center",
    va="center",
    arrowprops=dict(arrowstyle="->", color="#7c3aed", lw=1.5),
    fontweight="bold",
    color="#6d28d9",
    bbox=dict(boxstyle="round,pad=0.35", fc="#ede9fe", ec="#7c3aed", lw=1),
    zorder=5
)

ax.set_xlabel("Number of Ingested Workers ($N$)")
ax.set_ylabel("Knowledge Base Size (Number of RDF Triples)")
ax.set_title("RQ2: Knowledge Base Growth vs. Reasoning Feasibility Boundary", pad=12, fontweight="bold")
ax.set_xlim(0, 105)
ax.set_ylim(25000, 106000)
ax.grid(True, linestyle=":", alpha=0.6, zorder=0)

# Legend placed in lower-right where there is huge empty space below the linear curve
ax.legend(loc="lower right", framealpha=0.95, facecolor="#ffffff", edgecolor="#cbd5e1")

fig2_png = FIGURES_DIR / "fig_rq2_kb_growth.png"
fig2_pdf = FIGURES_DIR / "fig_rq2_kb_growth.pdf"
plt.savefig(fig2_png)
plt.savefig(fig2_pdf)
plt.close(fig)
print(f"✓ Generated Additional Figure 2:\n  • {fig2_png}\n  • {fig2_pdf}")
