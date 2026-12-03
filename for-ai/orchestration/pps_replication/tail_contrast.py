"""Exploratory Study 5 distribution check using retained hit RTs and paired quantiles.

The four quantiles are those of R03 in SPECIFICATION.md. The upper-versus-lower
comparison was selected after seeing the four marginal estimates. Report every
pair, with Holm p-values and Bonferroni simultaneous 95% intervals per cohort
and method. Quantile-matched tactile baselines define a distribution diagnostic
distinct from the mean-baseline correction of the main RT analysis.

The observed-count estimate averages AT probe quantiles minus the matched
participant × condition × phase Baseline quantile. The equal-count sensitivity
sets both samples to the smaller retained hit count within each comparison.
Exact expected subsample quantiles avoid Monte Carlo noise. These two analyses
target finite-sample quantile summaries conditional on timed, retained hits.
They cannot identify a causal effect on an individual's slow trials.
"""

import argparse
from functools import lru_cache
from itertools import combinations
from math import comb
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

from common import KEYS, ROOT, cohort, load_trials

QUANTILES = (.25, .50, .75, .90)
PAIR_COUNT = len(tuple(combinations(QUANTILES, 2)))


@lru_cache(maxsize=None)
def expected_weights(n, m):
    """Linear-interpolation quantile weights averaged over all size-m subsamples."""
    # Rank j (one-based) of a subsample is population rank i when the draw
    # contains that value, j-1 values below it and m-j values above it.
    ranks = np.arange(n)
    weights = np.zeros((len(QUANTILES), n))
    for row, q in enumerate(QUANTILES):
        rank = (m - 1) * q
        left = int(np.floor(rank))
        frac = rank - left
        for j, fraction in ((left, 1-frac), (left+1, frac)):
            if fraction:
                weights[row] += fraction * np.array([
                    comb(i, j) * comb(n-1-i, m-1-j) / comb(n, m)
                    for i in ranks
                ])
    if not np.allclose(weights.sum(axis=1), 1):
        raise ValueError("Invalid expected order-statistic weights")
    return weights


def participant_quantiles(frame):
    """Weight AT probes, then Condition × Phase cells equally within a record."""
    data = frame.loc[frame.kept]
    baselines = {key: np.sort(group.rt.to_numpy())
                 for key, group in data[data.family.eq("Baseline")].groupby(KEYS)}
    by_probe = []
    for (person, cell, probe), group in data[data.family.eq("AT")].groupby(KEYS + ["probe"]):
        at = np.sort(group.rt.to_numpy())
        baseline = baselines[person, cell]
        m = min(len(at), len(baseline))
        differences = {
            "observed_counts": np.quantile(at, QUANTILES) - np.quantile(baseline, QUANTILES),
            "equal_counts": expected_weights(len(at), m) @ at - expected_weights(len(baseline), m) @ baseline,
        }
        for method, difference in differences.items():
            by_probe.append(dict(person=person, cell=cell, probe=probe, method=method,
                                 **dict(zip(map(str, QUANTILES), difference))))
    probes = pd.DataFrame(by_probe)
    if not probes.groupby(["person", "method", "cell"]).probe.nunique().eq(5).all():
        raise ValueError("Missing AT probe for the five-probe contrast")
    if not probes.groupby(["person", "method"]).cell.nunique().eq(4).all():
        raise ValueError("Missing condition by phase cell")
    if set(probes.person) != set(frame.person):
        raise ValueError("Missing retained data for a selected participant")
    return probes.groupby(["method", "person"])[list(map(str, QUANTILES))].mean()


def cluster_estimate(values, clusters):
    """Equal-record mean, recording-cluster sandwich SE and t interval."""
    n = len(values)
    mean = values.mean()
    scores = (values - mean).groupby(clusters.loc[values.index]).sum()
    g = len(scores)
    se = np.sqrt(g/(g-1) * np.square(scores).sum()) / n
    half = stats.t.ppf(.975, g-1) * se
    return dict(n=n, clusters=g, estimate_ms=mean, se_ms=se, ci_low_ms=mean-half,
                ci_high_ms=mean+half, p=2 * stats.t.sf(abs(mean/se), g-1) if se else float(mean == 0))


def summarize(values, clusters):
    rows = [dict(contrast="AT_minus_Baseline_quantile", lower_quantile=np.nan, quantile=q,
                 **cluster_estimate(values[str(q)], clusters)) for q in QUANTILES]
    pairs = []
    for lower, upper in combinations(QUANTILES, 2):
        difference = values[str(upper)] - values[str(lower)]
        result = cluster_estimate(difference, clusters)
        half = stats.t.ppf(1 - .025/PAIR_COUNT, result["clusters"]-1) * result["se_ms"]
        pairs.append(dict(contrast="higher_minus_lower", lower_quantile=lower, quantile=upper,
                          **result, simultaneous_low_ms=result["estimate_ms"]-half,
                          simultaneous_high_ms=result["estimate_ms"]+half))
    adjusted = multipletests([r["p"] for r in pairs], method="holm")[1]
    for row, p in zip(pairs, adjusted):
        row["p_holm"] = p
    return rows + pairs


def main(output):
    frame, _, _, _, _, _, _, omitted = load_trials()
    rows = []
    for label in ("provisional42", "primary40"):
        sample = cohort(frame, label, omitted)
        clusters = sample.groupby("person").cluster.first()
        for method, values in participant_quantiles(sample).groupby(level="method", sort=False):
            estimates = summarize(values.droplevel("method"), clusters)
            rows.extend(dict(cohort=label, method=method, **row) for row in estimates)
    output.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(output, index=False, lineterminator="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results/pps_replication/tail_contrast.csv")
    main(parser.parse_args().output)
