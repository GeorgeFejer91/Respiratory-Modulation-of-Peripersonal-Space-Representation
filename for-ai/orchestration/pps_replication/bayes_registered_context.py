"""Retrospective BIC approximations for the registered *questions* on raw AT RT.

Run: python -X utf8 -B for-ai/orchestration/pps_replication/bayes_registered_context.py
Use the native environment documented in the replication README. The released
data, canonical cleaning and workbook/paper_analysis.interaction recreate each
pair of Gaussian ML fits with record-level random intercepts. Numeric SOA is the
registered-question operationalization in workbook/ANALYSIS_PLAN.md.

The null drops one fixed interaction and retains its lower-order terms; both
models estimate residual and random-intercept variance. The same marginal log
likelihoods enter two retrospective penalties. Trial count is the conventional
observation count; recording count is a heuristic sensitivity for repeated RTs.
Changing this penalty does not correct the likelihood's treatment of the two
provisional linked records. No unique effective sample size or mixed-model
prior follows from this calculation. The Cauchy width .707 in the registration
does not specify all relevant mixed-model priors. Keep these raw-RT approximate
model comparisons separate from the primary matched-baseline corrected evidence.
"""

import argparse
import csv
import math
from pathlib import Path

from common import ROOT, cohort, load_trials
from paper_analysis import interaction


def main(output):
    frame, _, _, _, kept, _, _, omitted = load_trials()
    rows = []
    for label, expected in (("provisional42", (42, 41)), ("primary40", (40, 40))):
        sample = cohort(frame[frame.kept & frame.family.eq("AT")], label, omitted)
        for control in (False, True):
            trial_frame = sample[sample.condition.eq("Control")] if control else sample
            n = len(trial_frame)
            records = trial_frame.person.nunique()
            clusters = trial_frame.cluster.nunique()
            selected = set(trial_frame.trial_id)
            trials = [r for r in kept if r["trial_id"] in selected]
            name = "Control-only numeric interaction" if control else "primary numeric interaction"
            result = interaction(trials, control=control, categorical=False, label=name)
            if (not result["converged"] or result["df"] != 1 or result["n"] != n
                    or result["participants"] != records or (records, clusters) != expected):
                raise ValueError(f"Unexpected fit or sample in {label}, {name}")
            full = len(result["coefficients"]) + 2
            reduced = full - result["df"]
            if full != (6 if control else 10):
                raise ValueError(f"Unexpected ML parameter count for {name}")
            for penalty, denominator in (("trial_count", n), ("recording_count_heuristic", clusters)):
                bic1 = -2 * result["ll_full"] + full * math.log(denominator)
                bic0 = -2 * result["ll_reduced"] + reduced * math.log(denominator)
                bf10 = math.exp((bic0 - bic1)/2)
                by_ratio = math.exp(result["lr"]/2) / denominator**(result["df"]/2)
                if not math.isclose(by_ratio, bf10, rel_tol=1e-10):
                    raise ArithmeticError("BIC and likelihood-ratio formulations disagree")
                rows.append(dict(cohort=label, outcome="raw_AT_RT_ms", contrast=result["coefficients"][-1]["term"],
                                 subset="Control" if control else "both_conditions", n_trials=n, records=records,
                                 recording_clusters=clusters, penalty=penalty, penalty_n=denominator,
                                 full_k=full, reduced_k=reduced, delta_k=result["df"],
                                 soa_mean_ms=result["soa_mean_ms"], soa_sd_ms=result["soa_sd_ms"],
                                 ll_full=result["ll_full"], ll_reduced=result["ll_reduced"],
                                 lr=result["lr"], lr_p=result["p"], bic_full=bic1, bic_reduced=bic0,
                                 bic_approx_bf10=bf10, bic_approx_bf01=1/bf10))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Refit four nested ML comparisons, verified both BIC formulations, wrote {len(rows)} rows.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results/pps_replication/bayes_registered_context.csv")
    main(parser.parse_args().output)
