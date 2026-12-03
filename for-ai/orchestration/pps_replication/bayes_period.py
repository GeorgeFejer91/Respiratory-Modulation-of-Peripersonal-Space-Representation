"""Exploratory Viscereality-minus-Control differences between first-period groups.

Each record contributes one corrected RT summary. The group difference uses a
recording-cluster sandwich SE (CR1, including the two fitted group means). This
allows the same recording to contribute to both groups. The Bayesian summary
model holds the SE fixed. Posterior intervals and direction probabilities
condition on the zero-centered Normal alternative; its prior SD is 20 ms in
the reference analysis. The sensitivity uses a t likelihood with G-1 df.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

from bayes_response import BOUND_MS, PRIORS_MS, normal_summary, student_bf10
from common import ROOT, cohort, load_trials
from responses import benefit_summary


def period_estimates():
    frame, _, _, _, _, _, _, omitted = load_trials()
    retained = frame.loc[frame.kept & frame.part_number.eq(1)]
    for label, expected in (("provisional42", (42, 41)), ("primary40", (40, 40))):
        first = cohort(retained, label, omitted)
        person = first.groupby("person")
        if not person.condition.nunique().eq(1).all():
            raise ValueError("A first-period record has multiple intervention labels")
        group = person.condition.first().eq("Viscereality")
        if not group.eq(person.sequence.first().gt(0)).all():
            raise ValueError("First-period intervention and released sequence disagree")
        clusters = person.cluster.first()
        n, g = len(group), clusters.nunique()
        if (n, g) != expected:
            raise ValueError(f"{label} has {(n, g)} records and recording clusters")
        cells, _ = benefit_summary(first)
        design = sm.add_constant(group.astype(float))
        for metric, outcome in (("mean_benefit_ms", "overall_AT_minus_Baseline"),
                                ("near_minus_far_benefit_ms", "observed_near_minus_far")):
            # Convert pooled baseline benefit to corrected latency (AT - baseline).
            corrected = -cells["pooled", metric].reindex(group.index)
            for scope, weights in (("phase_average", [.5, .5]), ("post_inhale_minus_post_exhale", [-1, 1])):
                values = np.where(group, corrected[[2, 3]] @ weights, corrected[[0, 1]] @ weights)
                if not np.isfinite(values).all():
                    raise ValueError(f"Incomplete first-period {outcome}, {scope}, {label}")
                fit = sm.OLS(values, design).fit(cov_type="cluster", cov_kwds={
                    "groups": clusters, "use_correction": True})
                yield dict(cohort=label, n=n, clusters=g, n_control=int((~group).sum()),
                           n_viscereality=int(group.sum()), reference="pooled", outcome=outcome,
                           effect=scope, mean_control_ms=values[~group].mean(),
                           mean_viscereality_ms=values[group].mean(),
                           estimate_ms=fit.params.iloc[1], se_ms=fit.bse.iloc[1])


def main(output):
    rows = []
    for summary in period_estimates():
        estimate, se, df = summary["estimate_ms"], summary["se_ms"], summary["clusters"]-1
        for prior_sd in PRIORS_MS:
            posterior = normal_summary(estimate, se, prior_sd, BOUND_MS)
            bf_t = student_bf10(estimate, se, prior_sd, df)
            rows.append(dict(**summary, prior_sd_ms=prior_sd, illustrative_bound_ms=BOUND_MS,
                             **posterior, student_df=df, student_bf10=bf_t, student_bf01=1/bf_t))
    output.parent.mkdir(exist_ok=True, parents=True)
    pd.DataFrame(rows).to_csv(output, index=False, lineterminator="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results/pps_replication/bayes_period.csv")
    main(parser.parse_args().output)
