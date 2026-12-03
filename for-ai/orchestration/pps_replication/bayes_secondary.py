"""Exploratory Bayesian comparisons for paired spatial-frame ratings and hit RT quantiles.

The sign model conditions on a change in ordinal category. Under H0 the chance
of an upward change is 1/2. Under H1 that probability has a Beta(a,a) prior.
The model counts questionnaire records, with a sensitivity excluding both
records that share a behavioral recording. Ties and incomplete pairs are shown.

Each RT contrast compares upper minus lower percentiles of sound-paired minus
matched tactile-only hit latency. A normal summary likelihood uses the saved
recording-cluster SE as fixed. The sensitivity uses the same fixed scale in a
Student-t likelihood with clusters minus one df. The two-sided alternative is
N(0, prior_sd_ms²).
The six contrasts overlap. Their Bayes factors are marginal and cannot be
multiplied. Posterior intervals and direction probabilities condition on H1.
"""

import argparse
import csv
import math
from itertools import combinations
from pathlib import Path

import pandas as pd
from scipy.special import betaln
from scipy.stats import beta

from bayes_response import PRIORS_MS, normal_summary, student_bf10
from common import COHORTS, INPUTS, ROOT
from questionnaires import score_people
from tail_contrast import QUANTILES


COHORT_LABELS = ("provisional42", "primary40")


def rating_results():
    with INPUTS[0].open(encoding="utf-8-sig", newline="") as stream:
        scored, _ = score_people(list(csv.DictReader(stream)))
    rows = []
    for label in COHORT_LABELS:
        directions = [row["spfrref_change_direction"] for row in scored
                      if row["participant_id"] not in COHORTS[label]]
        higher, lower, ties = (directions.count(direction) for direction in (1, -1, 0))
        changers = higher + lower
        for a in (0.5, 1.0, 2.0):
            posterior = beta(higher + a, lower + a)
            log_bf10 = betaln(higher + a, lower + a) - betaln(a, a) + changers * math.log(2)
            low, high = posterior.interval(0.95)
            rows.append(dict(cohort=label, n_records=len(directions), n_pairs=changers + ties,
                             missing_pairs=directions.count(None), higher=higher, lower=lower,
                             ties=ties, changers=changers, prior_a=a, reference_prior=(a == 1),
                             bf10=math.exp(log_bf10), bf01=math.exp(-log_bf10),
                             posterior_mean=posterior.mean(), posterior_low=low, posterior_high=high,
                             p_more_likely_higher=posterior.sf(0.5)))
    return pd.DataFrame(rows)


def quantile_results(source):
    table = pd.read_csv(source)
    pairs = table.loc[table.contrast.eq("higher_minus_lower")]
    expected = {(cohort, method, lo, hi) for cohort in COHORT_LABELS
                for method in ("observed_counts", "equal_counts")
                for lo, hi in combinations(QUANTILES, 2)}
    keys = list(pairs[["cohort", "method", "lower_quantile", "quantile"]]
                .itertuples(index=False, name=None))
    if len(keys) != len(expected) or set(keys) != expected:
        raise ValueError("Expected one row for each of the six paired quantiles per cohort and method")
    rows = []
    for row in pairs.itertuples(index=False):
        for prior_sd in PRIORS_MS:
            posterior = normal_summary(row.estimate_ms, row.se_ms, prior_sd)
            t_bf = student_bf10(row.estimate_ms, row.se_ms, prior_sd, row.clusters - 1)
            rows.append(dict(cohort=row.cohort, method=row.method, n_records=row.n,
                             clusters=row.clusters, lower_quantile=row.lower_quantile,
                             upper_quantile=row.quantile, estimate_ms=row.estimate_ms,
                             se_ms=row.se_ms, prior_sd_ms=prior_sd, reference_prior=(prior_sd == 20),
                             bf10=posterior["bf10"], bf01=posterior["bf01"],
                             student_df=row.clusters-1, student_bf10=t_bf, student_bf01=1/t_bf,
                             posterior_mean_ms=posterior["posterior_mean"],
                             posterior_low_ms=posterior["posterior_low"],
                             posterior_high_ms=posterior["posterior_high"],
                             p_negative=posterior["p_negative"]))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    folder = ROOT / "results/pps_replication"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tail-source", type=Path, default=folder / "tail_contrast.csv")
    parser.add_argument("--output-dir", type=Path, default=folder)
    args = parser.parse_args()
    ratings = rating_results()
    quantiles = quantile_results(args.tail_source)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    ratings.to_csv(args.output_dir / "bayes_spatial_frame.csv", index=False, lineterminator="\n")
    quantiles.to_csv(args.output_dir / "bayes_quantiles.csv", index=False, lineterminator="\n")
