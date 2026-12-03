"""Plot scalar Bayes factors from the full-cohort pooled-baseline analysis."""

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, NullLocator


ROOT = Path(__file__).resolve().parents[3]
RESULTS = ROOT / "results/pps_replication"
PRIORS = (10, 20, 40)
ROWS = (
    ("observed_near_minus_far", "Grand mean", "Observed endpoints", 0.9),
    ("adjusted_linear_near_minus_far", "Grand mean", "Adjusted five-probe linear fit", 1.9),
    ("observed_near_minus_far", "Condition", "Viscereality vs Control", 4.0),
    ("observed_near_minus_far", "Phase", "Post-inhalation vs post-exhalation", 5.0),
    ("observed_near_minus_far", "Condition × Phase", "Condition × breathing phase", 6.0),
)


def read_values():
    with (RESULTS / "bayes_response.csv").open(newline="", encoding="utf-8-sig") as file:
        rows = [r for r in csv.DictReader(file) if r["cohort"] == "provisional42" and r["reference"] == "pooled"]
    values = {}
    for row in rows:
        key = (row["outcome"], row["effect"], int(row["prior_sd_ms"]))
        if key in values or (int(row["n"]), int(row["clusters"])) != (42, 41):
            raise ValueError(f"Unexpected scalar evidence rows for {key}")
        values[key] = float(row["bf10"])
    return values


def render():
    values = read_values()
    ink, gray = "#25313b", "#4b5964"
    x_label = .035
    with plt.rc_context({"font.family": "DejaVu Sans", "font.size": 10.1,
                         "text.color": ink, "xtick.color": gray, "svg.fonttype": "none",
                         "svg.hashsalt": "study5-bayes-evidence"}):
        fig, axes = plt.subplots(1, 3, figsize=(10.5, 5.6), sharex=True, sharey=True)
        fig.subplots_adjust(left=.352, right=.985, bottom=.30, top=.745, wspace=.125)
        fig.text(x_label, .935, "Bayesian evidence for near–far reaction-time effects",
                 fontsize=17, weight="bold", va="center")
        fig.text(x_label, .858, "Matched tactile-only baseline  ·  42 records, 41 recording clusters",
                 color=gray, fontsize=11, va="center")
        fig.text(x_label, .778, "Prior SD under the alternative", fontsize=10.4, weight="bold")
        for ax, prior in zip(axes, PRIORS):
            ax.set_title(f"{prior} ms", weight="bold", fontsize=12, pad=6)
            ax.set_xscale("log", base=2)
            ax.set_xlim(.16, 11)
            ax.set_ylim(6.7, -.05)
            ax.set_yticks([])
            ax.xaxis.set_major_locator(FixedLocator([.25, 1, 4]))
            ax.set_xticks([.25, 1, 4], ["0.25", "1", "4"])
            ax.xaxis.set_minor_locator(NullLocator())
            ax.tick_params(axis="x", length=3, pad=3)
            ax.spines[["top", "left", "right"]].set_visible(False)
            ax.spines["bottom"].set_color("#9aa5ac")
            ax.grid(axis="x", color="#e1e6e9", linewidth=.7)
            ax.axvline(1, color="#47555e", linewidth=1.2, linestyle=(0, (3, 2)), zorder=2)
            for idx, (outcome, effect, _, y) in enumerate(ROWS):
                val = values[outcome, effect, prior]
                if not ax.get_xlim()[0] < val < ax.get_xlim()[1]:
                    raise ValueError(f"BF outside plot range: {outcome}, {effect}, {prior}, {val}")
                color, marker = ("#006599", "o") if idx < 2 else ("#116d57", "D")
                ax.plot(val, y, marker=marker, markersize=6.2, color=color)
                ax.annotate(f"{val:.2f}", (val, y), xytext=(5, 0), textcoords="offset points",
                            va="center", color=ink, fontsize=9.4,
                            bbox=dict(facecolor="white", edgecolor="none", pad=.35))
        # Labels share the exact vertical data coordinates of all three panels.
        reference = axes[0]
        def left_label(label, y, **style):
            y_figure = fig.transFigure.inverted().transform(reference.transData.transform((1, y)))[1]
            fig.text(x_label, y_figure, label, va="center", **style)

        left_label("Near–far contrast", 0.0, weight="bold")
        left_label("Change in the observed near–far contrast", 3.1, weight="bold")
        for _, _, label, y in ROWS:
            left_label(label, y)
        fig.text(x_label, .195, "Bayes factor for a nonzero contrast (BF₁₀, log₂ scale)", weight="bold")
        fig.text(x_label, .137, "Values above 1 favor a nonzero contrast. Values below 1 favor a zero contrast.")
        overall = [values["overall_AT_minus_Baseline", "Grand mean", prior] for prior in PRIORS]
        fig.text(x_label, .058,
                 "Across all probes, BF₁₀ for mean sound-paired speeding was "
                 + ", ".join(f"{val:,.0f}" for val in overall[:-1])
                 + f" and {overall[-1]:,.0f} at prior SDs of 10, 20 and 40 ms.",
                 fontsize=10.0, color=gray)
        destination = RESULTS / "bayes_evidence.svg"
        fig.savefig(destination, facecolor="white", metadata={
            "Title": "Bayesian evidence for near–far reaction-time effects",
            "Description": ("Bayes factors from bayes_response.csv using a Gaussian summary likelihood, "
                            "a fixed cluster standard error and a zero-centered normal alternative. "
                            "The fitted gradient favors a nonzero contrast at all three prior widths. "
                            "Observed endpoints lie close to equal evidence. All observed endpoint "
                            "moderation estimates favor zero to varying degrees."),
            "Date": None,
        })
        plt.close(fig)
        # Matplotlib leaves a space before each line break in multiline SVG paths.
        lines = destination.read_text(encoding="utf-8").splitlines()
        destination.write_text("\n".join(line.rstrip() for line in lines) + "\n",
                               encoding="utf-8", newline="\n")


if __name__ == "__main__":
    render()
