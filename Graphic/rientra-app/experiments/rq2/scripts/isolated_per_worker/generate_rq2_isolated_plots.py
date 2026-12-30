#!/usr/bin/env python3
"""
experiments/rq2/scripts/isolated_per_worker/generate_rq2_isolated_plots.py
──────────────────────────────────────────────────────
Generates publication-quality figures for the RQ2 integrative experiment
(Isolated Per-Worker ETL & Pellet Reasoning), matching the style of
`generate_rq2_plots.py`:
  1. `results/isolated_per_worker/figures/fig_rq2_isolated_execution_time.png` / `.pdf`:
     - Panel (a): Cumulative execution time comparison (Monolithic OOM at N=27
       vs. Isolated per-worker linear scaling up to N=100, 0 failures).
     - Panel (b): Constant per-worker runtime breakdown (Median ± IQR across
       N=4, N=50, N=100).
  2. `results/isolated_per_worker/figures/fig_rq2_isolated_kb_growth.png` / `.pdf`:
     - Active RDF graph size per reasoning step: Monolithic cumulative growth
       (46,594 triples at N=26 -> 91,174 pre-Pellet at N=100) vs. Isolated
       bounded footprint (~29,101 pre / ~29,114 post triples per worker).
"""

from __future__ import annotations

import csv
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 10.5,
    "axes.labelsize": 11.5,
    "axes.titlesize": 12,
    "legend.fontsize": 9.5,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})

RQ2_DIR = Path(__file__).resolve().parent.parent.parent
RESULTS_DIR = RQ2_DIR / "results"
ISOLATED_DIR = RESULTS_DIR / "isolated_per_worker"
ISOLATED_FIGURES_DIR = ISOLATED_DIR / "figures"
ISOLATED_FIGURES_DIR.mkdir(parents=True, exist_ok=True)

MONOLITHIC_CSV = RESULTS_DIR / "rq2_scalability.csv"
REPS_26_27_CSV = RESULTS_DIR / "rq2_n26_n27_5runs.csv"
ISOLATED_RUNS_CSV = ISOLATED_DIR / "rq2_isolated_per_worker_runs.csv"
ISOLATED_SUMMARY_CSV = ISOLATED_DIR / "rq2_isolated_summary.csv"


def calc_stats(values: list[float]) -> tuple[float, float, float]:
    """Returns (median, q1, q3)."""
    if not values:
        return 0.0, 0.0, 0.0
    arr = np.array(values, dtype=float)
    return (
        float(np.median(arr)),
        float(np.percentile(arr, 25)),
        float(np.percentile(arr, 75)),
    )


def load_monolithic_data() -> dict[int, list[dict]]:
    data: dict[int, list[dict]] = {1: [], 5: [], 10: [], 20: [], 26: [], 27: [], 50: [], 100: []}
    with open(MONOLITHIC_CSV, mode="r", encoding="utf-8") as f:
        for raw_r in csv.DictReader(f):
            r = {k.strip(): (v.strip() if v else "") for k, v in raw_r.items()}
            n = int(r["dimension_N"])
            if n in data:
                data[n].append({
                    "t_pellet": float(r["t_pellet_s"]) if r.get("t_pellet_s") else None,
                    "t_total": float(r["t_total_s"]) if r.get("t_total_s") else None,
                    "pre_triples": int(r["triples_pre_pellet"]) if r.get("triples_pre_pellet") else None,
                    "post_triples": int(r["triples_post_pellet"]) if r.get("triples_post_pellet") else None,
                    "status": r.get("status", ""),
                })

    if REPS_26_27_CSV.exists():
        with open(REPS_26_27_CSV, mode="r", encoding="utf-8") as f:
            for raw_r in csv.DictReader(f):
                r = {k.strip(): (v.strip() if v else "") for k, v in raw_r.items()}
                n = int(r["dimension_N"])
                data[n].append({
                    "t_pellet": float(r["t_pellet"]) if r.get("t_pellet") else None,
                    "t_total": float(r["t_total"]) if r.get("t_total") else None,
                    "pre_triples": int(r["triples_pre"]) if r.get("triples_pre") else None,
                    "post_triples": int(r["triples_post"]) if r.get("triples_post") else None,
                    "status": r.get("status", ""),
                })
    return data


def load_isolated_data() -> tuple[dict[str, dict], dict[str, list[dict]]]:
    summary: dict[str, dict] = {}
    with open(ISOLATED_SUMMARY_CSV, mode="r", encoding="utf-8") as f:
        for raw_r in csv.DictReader(f):
            r = {k.strip(): (v.strip() if v else "") for k, v in raw_r.items()}
            summary[r["workload"]] = r

    runs: dict[str, list[dict]] = {
        "4_original": [],
        "N_1": [],
        "N_5": [],
        "N_10": [],
        "N_20": [],
        "N_50": [],
        "N_100": [],
    }
    with open(ISOLATED_RUNS_CSV, mode="r", encoding="utf-8") as f:
        for raw_r in csv.DictReader(f):
            r = {k.strip(): (v.strip() if v else "") for k, v in raw_r.items()}
            w = r["workload"]
            if w in runs:
                runs[w].append({
                    "pre": int(r["triples_pre_pellet"]),
                    "post": int(r["triples_post_pellet"]),
                    "t_etl": float(r["t_etl_s"]),
                    "t_pellet": float(r["t_pellet_s"]),
                    "t_query": float(r["t_query_s"]),
                    "t_total": float(r["t_worker_total_s"]),
                })
    return summary, runs


def main() -> None:
    mono_data = load_monolithic_data()
    iso_summary, iso_runs = load_isolated_data()

    # ── Figure 1: Execution Time (Monolithic vs Isolated + Per-Worker Breakdown) ──
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.2))
    fig.subplots_adjust(wspace=0.26)

    # Panel (a): Cumulative wall-clock time
    n_mono = [1, 5, 10, 20, 26]
    mono_med, mono_q1, mono_q3 = [], [], []
    for n in n_mono:
        vals = [d["t_total"] for d in mono_data[n] if d["t_total"] is not None and "SUCCESS" in d["status"]]
        m, q1, q3 = calc_stats(vals)
        mono_med.append(m)
        mono_q1.append(q1)
        mono_q3.append(q3)

    mono_err = np.array([
        [m - q1 for m, q1 in zip(mono_med, mono_q1)],
        [q3 - m for m, q3 in zip(mono_med, mono_q3)],
    ])

    iso_workloads = [
        ("N_1", 1),
        ("N_5", 5),
        ("N_10", 10),
        ("N_20", 20),
        ("N_50", 50),
        ("N_100", 100),
    ]
    n_iso = [n for _, n in iso_workloads]
    iso_wall = [float(iso_summary[w]["wall_clock_total_s"]) for w, _ in iso_workloads]

    ax1.errorbar(
        n_mono, mono_med, yerr=mono_err,
        fmt="-s", color="#b91c1c", ecolor="#fca5a5", elinewidth=2, capsize=4, capthick=1.5,
        markersize=6, linewidth=2, label=r"Monolithic Pipeline (Median ± IQR, $N \leq 26$)", zorder=4
    )
    ax1.plot(
        n_iso, iso_wall, "-o", color="#047857", linewidth=2.3, markersize=6.5,
        label=r"Isolated Per-Worker (Linear $\mathcal{O}(N)$, $N \leq 100$, 0 fail)", zorder=5
    )

    ax1.axvline(x=27, color="#dc2626", linestyle="--", linewidth=1.6, zorder=3,
                label="Monolithic OOM Boundary ($N_{fail}=27$)")
    ax1.axvspan(27, 106, color="#fee2e2", alpha=0.25, hatch="//", zorder=1)

    ax1.annotate(
        f"$N_{{max}} = 26$\n({mono_med[-1]:.1f}s)",
        xy=(26, mono_med[-1]), xytext=(48, 105),
        ha="center", va="center",
        arrowprops=dict(arrowstyle="->", color="#b91c1c", lw=1.4),
        fontweight="bold", color="#991b1b", fontsize=9,
        bbox=dict(boxstyle="round,pad=0.3", fc="#fee2e2", ec="#b91c1c", lw=1),
        zorder=6,
    )
    for n_val, t_val, label_txt, offset_xy in [
        (20, iso_wall[3], "N=20\n131.0s", (13.5, 295)),
        (50, iso_wall[4], "N=50 (50/50 OK)\n347.7s (~5m 48s)", (52, 485)),
        (100, iso_wall[5], "N=100 (100/100 OK)\n705.2s (~11m 45s)", (73, 625)),
    ]:
        ax1.annotate(
            label_txt,
            xy=(n_val, t_val), xytext=offset_xy,
            ha="center", va="center",
            arrowprops=dict(arrowstyle="->", color="#047857", lw=1.4),
            fontweight="bold", color="#065f46", fontsize=8.8,
            bbox=dict(boxstyle="round,pad=0.3", fc="#d1fae5", ec="#059669", lw=1),
            zorder=6,
        )

    ax1.set_title("(a) End-to-End Execution Time: Monolithic vs. Isolated", fontweight="bold", pad=10)
    ax1.set_xlabel("Number of Ingested Workers ($N$)")
    ax1.set_ylabel("Cumulative Wall-Clock Time (seconds)")
    ax1.set_xlim(0, 106)
    ax1.set_ylim(-20, 810)
    ax1.grid(True, linestyle=":", alpha=0.6, zorder=0)
    ax1.legend(loc="upper left", framealpha=0.95, facecolor="#ffffff", edgecolor="#cbd5e1")

    # Panel (b): Constant per-worker runtime breakdown
    x = np.arange(len(iso_workloads))
    x_labels = [f"N={n}" for _, n in iso_workloads]
    series_specs = [
        ("t_total", "Worker Total (Median ± IQR)", "-o", "#047857", "#6ee7b7"),
        ("t_pellet", "Pellet Reasoner (Median ± IQR)", "-s", "#b91c1c", "#fca5a5"),
        ("t_etl", "ETL Materialization (Median ± IQR)", "-^", "#1d4ed8", "#93c5fd"),
        ("t_query", "DSS SPARQL Query (Median ± IQR)", "-d", "#7c3aed", "#c4b5fd"),
    ]
    for key, label, fmt, color, ecolor in series_specs:
        meds, q1s, q3s = [], [], []
        for w, _ in iso_workloads:
            m, q1, q3 = calc_stats([d[key] for d in iso_runs[w]])
            meds.append(m)
            q1s.append(q1)
            q3s.append(q3)
        yerr = np.array([[m - q1 for m, q1 in zip(meds, q1s)], [q3 - m for m, q3 in zip(meds, q3s)]])
        ax2.errorbar(
            x, meds, yerr=yerr,
            fmt=fmt, color=color, ecolor=ecolor, elinewidth=2, capsize=4, capthick=1.5,
            markersize=6, linewidth=2, label=label, zorder=4
        )
        if key == "t_total":
            for xi, mi in zip(x, meds):
                ax2.text(xi, mi + 0.48, f"{mi:.2f}s", ha="center", va="bottom",
                         fontsize=8.3, fontweight="bold", color="#065f46")
        elif key == "t_pellet":
            for xi, mi in zip(x, meds):
                ax2.text(xi, mi + 0.36, f"{mi:.2f}s", ha="center", va="bottom",
                         fontsize=7.8, fontweight="bold", color="#991b1b")

    ax2.set_title("(b) Constant Per-Worker Phase Latency (Isolated Mode)", fontweight="bold", pad=10)
    ax2.set_xlabel("Isolated Benchmark Workload ($N$)")
    ax2.set_ylabel("Per-Worker Time (seconds)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(x_labels)
    ax2.set_xlim(-0.45, len(iso_workloads) - 0.55)
    ax2.set_ylim(-0.3, 10.6)
    ax2.grid(True, linestyle=":", alpha=0.6, zorder=0)
    ax2.legend(loc="upper right", framealpha=0.95, facecolor="#ffffff", edgecolor="#cbd5e1")

    fig1_png = ISOLATED_FIGURES_DIR / "fig_rq2_isolated_execution_time.png"
    fig1_pdf = ISOLATED_FIGURES_DIR / "fig_rq2_isolated_execution_time.pdf"
    plt.savefig(fig1_png)
    plt.savefig(fig1_pdf)
    plt.close(fig)
    print(f"✓ Generated Isolated Figure 1:\n  • {fig1_png}\n  • {fig1_pdf}")

    # ── Figure 2: Knowledge Base Footprint per Reasoning Step ─────────────────
    fig, ax = plt.subplots(figsize=(9.2, 5.2))

    n_kb_mono = [1, 5, 10, 20, 26, 27, 50, 100]
    mono_pre = [mono_data[n][0]["pre_triples"] for n in n_kb_mono]
    n_post_mono = [1, 5, 10, 20, 26]
    mono_post = [mono_data[n][0]["post_triples"] for n in n_post_mono]

    iso_pre_med = [int(iso_summary[w]["median_triples_pre"]) for w, _ in iso_workloads]
    iso_post_med = [int(iso_summary[w]["median_triples_post"]) for w, _ in iso_workloads]
    iso_post_min = [min(d["post"] for d in iso_runs[w]) for w, _ in iso_workloads]
    iso_post_max = [max(d["post"] for d in iso_runs[w]) for w, _ in iso_workloads]

    ax.plot(n_kb_mono, mono_pre, "-o", color="#1d4ed8", linewidth=2.1, markersize=5.5,
            label=r"Monolithic Graph Pre-Pellet (Cumulative $\mathcal{O}(N)$)", zorder=3)
    ax.plot(n_post_mono, mono_post, "--s", color="#7c3aed", linewidth=2, markersize=5.5,
            label=r"Monolithic Graph Post-Pellet ($N \leq 26$)", zorder=3)

    ax.plot(n_iso, iso_post_med, "-D", color="#047857", linewidth=2.4, markersize=6.5,
            label=r"Isolated Active Graph per Step (Bounded $\mathcal{O}(1)$ ~29.1k triples)", zorder=5)
    ax.fill_between(n_iso, iso_post_min, iso_post_max, color="#10b981", alpha=0.18,
                    label="Isolated Post-Pellet Min–Max Range (29,054–29,145)", zorder=2)

    ax.axvline(x=27, color="#dc2626", linestyle="--", linewidth=1.8, zorder=3,
               label="Monolithic OOM Barrier ($N_{fail} = 27$)")
    ax.axvspan(27, 105, color="#fee2e2", alpha=0.22, hatch="//", zorder=1)

    ax.annotate(
        "Monolithic N=100 pre-Pellet:\n91,174 triples (Pellet OOM)",
        xy=(100, mono_pre[-1]), xytext=(78, 56000),
        ha="center", va="center",
        arrowprops=dict(arrowstyle="->", color="#1d4ed8", lw=1.5),
        fontweight="bold", color="#1e40af", fontsize=9.2,
        bbox=dict(boxstyle="round,pad=0.35", fc="#dbeafe", ec="#1d4ed8", lw=1),
        zorder=6,
    )
    ax.annotate(
        "Monolithic $N_{max}=26$:\n46,594 triples",
        xy=(26, mono_post[-1]), xytext=(14, 61000),
        ha="center", va="center",
        arrowprops=dict(arrowstyle="->", color="#7c3aed", lw=1.5),
        fontweight="bold", color="#6d28d9", fontsize=9.2,
        bbox=dict(boxstyle="round,pad=0.35", fc="#ede9fe", ec="#7c3aed", lw=1),
        zorder=6,
    )
    ax.annotate(
        "Isolated Footprint at N=100:\n29,114 median triples (0 OOM)",
        xy=(100, iso_post_med[-1]), xytext=(72, 37500),
        ha="center", va="center",
        arrowprops=dict(arrowstyle="->", color="#047857", lw=1.5),
        fontweight="bold", color="#065f46", fontsize=9.2,
        bbox=dict(boxstyle="round,pad=0.35", fc="#d1fae5", ec="#059669", lw=1),
        zorder=6,
    )

    ax.set_xlabel("Number of Ingested Workers ($N$)")
    ax.set_ylabel("Active Knowledge Base Size (RDF Triples)")
    ax.set_title("RQ2: Active Graph Size per Reasoning Step (Monolithic vs. Isolated)", pad=12, fontweight="bold")
    ax.set_xlim(0, 105)
    ax.set_ylim(22000, 106000)
    ax.grid(True, linestyle=":", alpha=0.6, zorder=0)
    ax.legend(loc="upper left", framealpha=0.95, facecolor="#ffffff", edgecolor="#cbd5e1", fontsize=8.8)

    fig2_png = ISOLATED_FIGURES_DIR / "fig_rq2_isolated_kb_growth.png"
    fig2_pdf = ISOLATED_FIGURES_DIR / "fig_rq2_isolated_kb_growth.pdf"
    plt.savefig(fig2_png)
    plt.savefig(fig2_pdf)
    plt.close(fig)
    print(f"✓ Generated Isolated Figure 2:\n  • {fig2_png}\n  • {fig2_pdf}")


if __name__ == "__main__":
    main()
