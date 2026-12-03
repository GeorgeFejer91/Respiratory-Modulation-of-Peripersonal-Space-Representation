"""Reproduce the live paper's full-cohort SVG figures and downloadable values.

Run `python workbook/paper_results/build_figures.py` to render from the tracked CSVs
using only Python's standard library. To regenerate the CSVs, first run the
replication batch's responses and numerical stages on the released data (see
for-ai/orchestration/pps_replication/README.md), then run this script with
`--source-dir .for-ai-local/pps-replication-full`. The quantile analysis source
is results/pps_replication/tail_contrast.csv. No private data are inputs.
"""

import argparse
import csv
import json
import math
import statistics
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIGURES = ("trajectories", "contrasts", "boundary", "quantiles")
DISTANCES = (100, 73, 50, 27, 10)
DELAYS = (300, 800, 1500, 2200, 2700)
INK, MUTED, GRID = "#202b35", "#42505f", "#d4dbe0"
BLUE, RUST = "#175d80", "#9b462e"


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def cluster_summary(values):
    # Same equal-record mean and linked-record sandwich as responses.linked_cluster_rows.
    mean = statistics.mean(values.values())
    score = defaultdict(float)
    for person, value in values.items():
        cluster = "shared" if person in ("P011", "P033") else person
        score[cluster] += value - mean
    n, g = len(values), len(score)
    if (n, g) != (42, 41):
        raise ValueError(f"Expected 42 complete records in 41 recording clusters, got {n}, {g}")
    se = math.sqrt(g / (g - 1) * sum(v * v for v in score.values())) / n
    half = 2.0210753903062733 * se  # t(40), two-sided pointwise 95% interval
    return dict(n=n, clusters=g, estimate=mean, ci_low=mean-half, ci_high=mean+half)


def trajectory_rows(source):
    cells = defaultdict(dict)
    for row in read_csv(source / "responses" / "participant_curves.csv"):
        if row["cohort"] != "provisional42":
            continue
        cell = int(row["cell"])
        for i in range(len(DISTANCES)):
            cells[cell, i][row["person"]] = float(row[f"{i}_at"]) - float(row["pooled_baseline_ms"])
    rows = []
    for (cell, i), values in sorted(cells.items()):
        rows.append(dict(condition=("Control", "Viscereality")[cell // 2],
                         hold=("Post-exhale", "Post-inhale")[cell % 2],
                         distance_cm=DISTANCES[i], delay_ms=DELAYS[i],
                         **cluster_summary(values), unit="ms"))
    return rows


def contrast_rows(source):
    summary = read_csv(source / "responses" / "linked_cluster_contrasts.csv")
    pooled = {(r["metric"], r["effect"]): r for r in summary if r["reference"] == "pooled"}
    model = next(r for r in read_csv(source / "responses" / "trial_regression_contrasts.csv")
                 if (r["model"], r["metric"], r["effect"]) ==
                 ("joint_linear_distance", "AT_near_minus_far", "Grand mean"))
    gap = "near_minus_far_benefit_ms"
    definitions = [
        ("Overall AT minus baseline", pooled["mean_benefit_ms", "Grand mean"], -1),
        ("Near minus far", pooled[gap, "Grand mean"], -1),
        # Under a common baseline, the corrected gap equals the AT gap exactly.
        ("Near minus far, linear model", model, 1),
        ("Viscereality minus Control", pooled[gap, "Condition"], -1),
        ("Post-inhale minus post-exhale", pooled[gap, "Phase"], -1),
        ("Condition × hold", pooled[gap, "Condition × Phase"], -1),
    ]
    rows = []
    for label, r, sign in definitions:
        lower, upper = sorted([sign*float(r["ci_low"]), sign*float(r["ci_high"])])
        rows.append(dict(label=label, n=42, clusters=r.get("clusters", r["n"]),
                         estimate=sign*float(r["mean"]), ci_low=lower, ci_high=upper, p=r["p"], unit="ms"))
    return rows


def boundary_rows(source):
    rows = []
    for r in read_csv(source / "numerical" / "held_score_paired_contrasts.csv"):
        if r["nodes"] == "21" and r["reference"] == "linear" and r["model"].startswith("vary_"):
            rows.append(dict(axis=r["axis"], model=r["model"], nodes=r["nodes"], n=r["n"],
                             estimate=r["mean"], ci_low=r["ci_low"], ci_high=r["ci_high"],
                             p=r["p"], unit=r["unit"]))
    return rows


def quantile_rows(source):
    rows = []
    for r in read_csv(source):
        paired = r["contrast"] == "higher_minus_lower"
        if r["cohort"] != "provisional42":
            continue
        if paired and (float(r["lower_quantile"]), float(r["quantile"])) != (.25, .90):
            continue
        label = "90th minus 25th" if paired else f"{round(float(r['quantile'])*100)}th percentile"
        rows.append(dict(label=label, method=r["method"], n=r["n"], clusters=r["clusters"],
                         estimate=r["estimate_ms"], ci_low=r["ci_low_ms"], ci_high=r["ci_high_ms"],
                         p=r["p"], p_holm=r["p_holm"], unit="ms"))
    return rows


def element(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {k.replace("_", "-"):str(v) for k, v in attrs.items()})


def label(parent, x, y, value, *, size=15, color=INK, bold=False, anchor="start"):
    element(parent, "text", x=x, y=y, font_size=size, font_weight=700 if bold else 400,
            fill=color, text_anchor=anchor).text = value


def segment(parent, x1, y1, x2, y2, color, width=1, **attrs):
    element(parent, "line", x1=x1, y1=y1, x2=x2, y2=y2, stroke=color, stroke_width=width, **attrs)


def symbol(parent, x, y, color, diamond=False):
    if diamond:
        element(parent, "polygon", points=f"{x},{y-4.8} {x+4.8},{y} {x},{y+4.8} {x-4.8},{y}",
                fill="white", stroke=color, stroke_width=1.8)
    else:
        element(parent, "circle", cx=x, cy=y, r=4, fill=color, stroke="white", stroke_width=1)


def canvas(name, height, title, description):
    prefix = f"study5-{name}"
    svg = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg", "viewBox":f"0 0 360 {height}",
        "width":"360", "height":str(height), "role":"img", "aria-labelledby":f"{prefix}-title {prefix}-desc",
        "font-family":"Arial, Helvetica, sans-serif"})
    element(svg, "title", id=prefix+"-title").text = title
    element(svg, "desc", id=prefix+"-desc").text = description
    element(svg, "rect", x=0, y=0, width=360, height=height, fill="white")
    return svg


def interval_mark(parent, row, scale, fixed, color, *, vertical=False, diamond=False):
    lo, est, hi = (scale(float(row[k])) for k in ("ci_low", "estimate", "ci_high"))
    unit = row["unit"]
    if "distance_cm" in row:
        detail = {"Condition":row["condition"], "Scheduled hold":row["hold"],
                  "Nominal distance (cm)":row["distance_cm"], "Scheduled delay (ms)":row["delay_ms"],
                  "Measure":"Audio–tactile minus matched tactile-only mean RT"}
    elif "axis" in row:
        geometry = {"vary_midpoint":"Varying midpoint", "vary_sharpness":"Varying sharpness",
                    "vary_both":"Varying midpoint and sharpness"}
        detail = {"Nominal axis":row["axis"].capitalize(), "Sigmoid":geometry[row["model"]],
                  "Measure":"Held-out log-score difference versus linear", "Quadrature nodes":row["nodes"]}
    elif "method" in row:
        detail = {"Quantile":row["label"], "Trial counts":row["method"].replace("_", " "),
                  "Measure":"Audio–tactile minus matched tactile-only quantile"}
    else:
        detail = {"Contrast":row["label"]}
        if row["label"] in ("Viscereality minus Control", "Post-inhale minus post-exhale", "Condition × hold"):
            detail["Outcome"] = "Near minus far corrected RT"
    detail.update({f"Estimate ({unit})":row["estimate"], f"95% CI low ({unit})":row["ci_low"],
                   f"95% CI high ({unit})":row["ci_high"], "Records":row["n"]})
    if "clusters" in row:
        detail["Recording clusters"] = row["clusters"]
    else:
        detail["Interval"] = "Paired across provisional records treated as separate"
    if row.get("p"):
        detail["p"] = row["p"]
    if row.get("p_holm"):
        detail["Holm-adjusted p"] = row["p_holm"]
    mark = element(parent, "g", data_estimate=row["estimate"], data_ci_low=row["ci_low"],
                   data_ci_high=row["ci_high"], data_point_detail=json.dumps(detail, ensure_ascii=False))
    element(mark, "title").text = (f"{float(row['estimate']):.3g} {row['unit']}, 95% CI "
                                   f"{float(row['ci_low']):.3g} to {float(row['ci_high']):.3g}")
    if vertical:
        segment(mark, fixed, lo, fixed, hi, color, 1.6)
        for limit in (lo, hi):
            segment(mark, fixed-3, limit, fixed+3, limit, color, 1.6)
        symbol(mark, fixed, est, color, diamond)
    else:
        segment(mark, lo, fixed, hi, fixed, color, 2)
        for limit in (lo, hi):
            segment(mark, limit, fixed-3.5, limit, fixed+3.5, color, 1.5)
        symbol(mark, est, fixed, color, diamond)


def legend(svg, y, entries):
    for x, text, color, diamond in entries:
        symbol(svg, x, y-4, color, diamond)
        label(svg, x+12, y, text, size=15)


def axis_text(value):
    return f"{value:g}".replace("-", "−")


def trajectories(rows):
    svg = canvas("trajectories", 469, "Baseline-corrected tactile reaction times",
                 "Five nominal distances within Control and Viscereality. Solid circles denote the "
                 "post-exhale hold and open diamonds denote the post-inhale hold. Negative means faster "
                 "responses with sound. Marks are offset slightly for visibility. Intervals are pointwise "
                 "95% recording-cluster intervals for 42 records in 41 clusters.")
    label(svg, 6, 21, "Corrected reaction time (ms)", bold=True)
    legend(svg, 46, [(14, "Post-exhale hold", BLUE, False), (184, "Post-inhale hold", RUST, True)])
    for index, condition in enumerate(("Control", "Viscereality")):
        top = 81 + index*182
        label(svg, 6, top-6, condition, bold=True)
        def y(v):
            return top + (28-v)*132/88
        def x(d):
            return 45 + (100-d)*292/90
        for tick in (-60, -40, -20, 0, 20):
            segment(svg, 39, y(tick), 348, y(tick), MUTED if tick == 0 else GRID,
                    1 if tick == 0 else .7)
            label(svg, 34, y(tick)+5, axis_text(tick), color=MUTED, anchor="end")
        for hold, color, diamond, offset in [("Post-exhale", BLUE, False, -2.5), ("Post-inhale", RUST, True, 2.5)]:
            subset = [r for r in rows if r["condition"] == condition and r["hold"] == hold]
            pts = " ".join(f"{x(float(r['distance_cm']))+offset:.3f},{y(float(r['estimate'])):.3f}" for r in subset)
            element(svg, "polyline", points=pts, fill="none", stroke=color, stroke_width=1.7,
                    stroke_dasharray="4 3" if diamond else "none")
            for r in subset:
                interval_mark(svg, r, y, x(float(r["distance_cm"]))+offset, color, vertical=True, diamond=diamond)
        for d in DISTANCES:
            label(svg, x(d), top+157, str(d), color=MUTED, anchor="middle")
    label(svg, 192, 442, "Nominal distance from the body (cm)", anchor="middle")
    label(svg, 192, 464, "Far / early  →  near / late", color=MUTED, anchor="middle")
    return svg


def forest_axes(svg, rows, ticks, top, bottom, unit):
    left, right = 18, 344
    start, end = ticks[0], ticks[-1]
    if any(float(r["ci_low"]) < start or float(r["ci_high"]) > end for r in rows):
        raise ValueError("A confidence interval would be clipped")
    def x(v):
        return left+(v-start)*(right-left)/(end-start)
    for tick in ticks:
        segment(svg, x(tick), top, x(tick), bottom, MUTED if tick == 0 else GRID,
                1.1 if tick == 0 else .7)
        label(svg, x(tick), bottom+19, axis_text(tick), size=14, color=MUTED, anchor="middle")
    label(svg, 180, bottom+43, unit, anchor="middle")
    return x


def row_label(svg, y, text):
    # A white backing keeps the vertical reference lines out of the label.
    element(svg, "rect", x=5, y=y-16, width=346, height=20, fill="white")
    label(svg, 8, y, text)


def contrasts(rows):
    svg = canvas("contrasts", 400, "Main response and near–far contrasts",
                 "Effects on corrected reaction times in milliseconds with pointwise 95% "
                 "recording-cluster intervals. The first three rows describe overall response and "
                 "the near–far trajectory. The last three are differences in the observed near–far gap.")
    x = forest_axes(svg, rows, (-40,-20,0,20,40), 30, 349, "Difference in corrected RT (ms)")
    label(svg, 8, 21, "Response and trajectory", bold=True)
    for i, r in enumerate(rows):
        y = 44+i*49+(23 if i >= 3 else 0)
        if i == 3:
            row_label(svg, y-26, "Effects on the observed near–far gap")
        row_label(svg, y, r["label"])
        interval_mark(svg, r, x, y+17, RUST if i >= 3 else BLUE)
    return svg


def boundary(rows):
    svg = canvas("boundary", 299, "Held-out prediction of sigmoid models relative to a linear model",
                 "Three sigmoid models were compared against a linear trajectory on each of two "
                 "nominal distance axes. Positive log-score differences favor the sigmoid. All six "
                 "paired 95% intervals include zero. They treat 42 records as separate.")
    legend(svg, 24, [(12,"Registered axis",BLUE,False),(181,"Trajectory axis",RUST,True)])
    x = forest_axes(svg, rows, (-.04,-.02,0,.02,.04), 42, 242, "Sigmoid minus linear (nats per AT bin)")
    for i, (model, text) in enumerate([("vary_midpoint","Varying midpoint"), ("vary_sharpness","Varying sharpness"),
                                       ("vary_both","Varying midpoint and sharpness")]):
        y = 55+i*64
        row_label(svg, y, text)
        for r in rows:
            if r["model"] == model:
                second = r["axis"] == "trajectory"
                interval_mark(svg, r, x, y+17+13*second, RUST if second else BLUE, diamond=second)
    return svg


def quantiles(rows):
    svg = canvas("quantiles", 390, "Tactile RT differences across response quantiles",
                 "Audio–tactile minus tactile-only latency at four within-record quantiles, plus a "
                 "paired contrast of the 90th minus 25th percentile difference. Filled circles use "
                 "observed trial counts. Open diamonds equalize counts. Pointwise 95% recording-cluster intervals.")
    legend(svg, 23, [(12,"Observed counts",BLUE,False),(182,"Equal counts",RUST,True)])
    # Use one common axis including zero and all data intervals.
    lower = math.floor(min(0, *(float(r["ci_low"]) for r in rows)) / 20) * 20
    upper = math.ceil(max(0, *(float(r["ci_high"]) for r in rows)) / 20) * 20
    x = forest_axes(svg, rows, list(range(lower, upper+1, 20)), 36, 335, "AT minus baseline quantile (ms)")
    for i, text in enumerate(["25th percentile", "50th percentile", "75th percentile", "90th percentile", "90th minus 25th"]):
        y = 52+i*56
        row_label(svg, y, text)
        for r in rows:
            if r["label"] == text:
                second = r["method"] == "equal_counts"
                interval_mark(svg, r, x, y+15+13*second, RUST if second else BLUE, diamond=second)
    return svg


PLOTS = {"trajectories":(trajectory_rows, trajectories, 20), "contrasts":(contrast_rows, contrasts, 6),
         "boundary":(boundary_rows, boundary, 6), "quantiles":(quantile_rows, quantiles, 10)}


def render_figure(stem, csv_path):
    """Render a native, standalone SVG from the same public CSV used for download."""
    name = stem.removeprefix("full_cohort_")
    _, render, count = PLOTS[name]
    rows = read_csv(Path(csv_path))
    if len(rows) != count or any(int(r["n"]) != 42 for r in rows):
        raise ValueError(f"Incomplete full-cohort values for {name}")
    if name != "boundary" and any(int(r["clusters"]) != 41 for r in rows):
        raise ValueError(f"Incorrect cluster counts for {name}")
    svg = render(rows)
    if len(svg.findall(".//g[@data-estimate]")) != count:
        raise ValueError(f"Missing plotted data for {name}")
    ET.indent(svg, space="  ")
    return ET.tostring(svg, encoding="unicode")+"\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, help="Full-cohort replication output root; regenerate figure CSVs.")
    parser.add_argument("--tail-source", type=Path, default=ROOT / "results/pps_replication/tail_contrast.csv")
    parser.add_argument("--out", type=Path, default=HERE)
    parser.add_argument("--only", nargs="+", choices=FIGURES, default=FIGURES)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for name in args.only:
        stem = f"full_cohort_{name}"
        if args.source_dir:
            source = args.tail_source if name == "quantiles" else args.source_dir
            rows = PLOTS[name][0](source)
        else:
            rows = read_csv(HERE / (stem+".csv"))
        write_csv(args.out / (stem+".csv"), rows)
        (args.out / (stem+".svg")).write_text(render_figure(stem, args.out / (stem+".csv")),
                                               encoding="utf-8", newline="\n")
        print(f"{stem}: {len(rows)} estimates.")


if __name__ == "__main__":
    main()
