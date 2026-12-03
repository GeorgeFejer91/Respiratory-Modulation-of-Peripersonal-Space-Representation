"""Exploratory marginal Bayes factors and posterior estimates for Study 5 RT.

Run with the native replication environment (analysis/baseline_effects/requirements.txt):
    python -X utf8 -B for-ai/orchestration/pps_replication/bayes_response.py

Each corrected effect estimate and its recording-cluster standard error approximate
a Normal sampling distribution with the standard error held fixed. H0 fixes the
effect at zero. H1 gives it a zero-centred Normal prior of SD 10, 20 (reference),
or 40 ms. Positive BF10 values above one favor H1. Credible intervals and
probabilities condition on H1. The illustrative ±10-ms band has no validated
biological threshold. These are separate analyses of overlapping contrasts;
their evidence ratios cannot be multiplied. This is a retrospective sensitivity
analysis using the same data as the frequentist summaries.
The BF10_t sensitivity replaces only the summary likelihood with a Student-t
location distribution using clusters minus one degrees of freedom and the
same native SE as its scale. Neither summary likelihood is a trial-level fit.
"""

import argparse
import csv
import math
from functools import partial
from pathlib import Path
from statistics import NormalDist

from scipy.integrate import quad


ROOT = Path(__file__).resolve().parents[3]
EFFECTS = ("Grand mean", "Condition", "Phase", "Condition × Phase")
PRIORS_MS = (10, 20, 40)
BOUND_MS = 10
STANDARD_NORMAL = NormalDist()


def normal_summary(estimate, se, prior_sd, practical_bound=None):
    """Conjugate normal summary; all dimensional arguments share one unit."""
    if not all(math.isfinite(v) for v in (estimate, se, prior_sd)) or min(se, prior_sd) <= 0:
        raise ValueError("A finite estimate and positive, finite SDs are required")
    if practical_bound is not None and (not math.isfinite(practical_bound) or practical_bound <= 0):
        raise ValueError("The practical bound must be positive and finite")
    total_var = se**2 + prior_sd**2
    shrinkage = prior_sd**2 / total_var
    log_bf10 = math.log(se / math.sqrt(total_var)) + .5 * (estimate/se)**2 * shrinkage
    posterior = NormalDist(estimate * shrinkage, se * math.sqrt(shrinkage))
    probability = None if practical_bound is None else (
        posterior.cdf(practical_bound) - posterior.cdf(-practical_bound))
    return dict(bf10=math.exp(log_bf10), bf01=math.exp(-log_bf10),
                posterior_mean=posterior.mean, posterior_sd=posterior.stdev,
                posterior_low=posterior.inv_cdf(.025), posterior_high=posterior.inv_cdf(.975),
                p_negative=posterior.cdf(0), p_within_bound=probability)


def verify_integral(estimate, se, prior_sd, bound, result):
    """Independently integrate evidence and posterior mass in standardized prior units."""
    def integrand(z):
        return STANDARD_NORMAL.pdf(z) * STANDARD_NORMAL.pdf((estimate - prior_sd*z)/se) / se
    def mass(low=-math.inf, high=math.inf):
        return quad(integrand, low, high, epsabs=1e-14, epsrel=1e-10, limit=150)[0]
    marginal = mass()
    targets = [
        (marginal / (STANDARD_NORMAL.pdf(estimate / se) / se), result["bf10"]),
        (mass(high=result["posterior_low"]/prior_sd)/marginal, .025),
        (mass(high=result["posterior_high"]/prior_sd)/marginal, .975),
        (mass(high=0)/marginal, result["p_negative"]),
        (mass(-bound/prior_sd, bound/prior_sd)/marginal, result["p_within_bound"]),
    ]
    if any(not math.isclose(a, b, rel_tol=1e-8, abs_tol=1e-10) for a, b in targets):
        raise ArithmeticError(f"Bayesian quadrature check failed for estimate {estimate}, SE {se}, prior SD {prior_sd}")


def student_bf10(estimate, se, prior_sd, df):
    """Finite-cluster robustness BF10 for a t location likelihood with fixed SE scale."""
    if not all(math.isfinite(v) for v in (estimate, se, prior_sd, df)) or min(se, prior_sd, df) <= 0:
        raise ValueError("A finite estimate and positive, finite SDs and df are required")
    # Integrate the likelihood ratio against the standard Normal prior.
    # The t density's scale and normalizing constant cancel in the ratio.
    null_term = math.log1p((estimate / se)**2 / df)
    def integrand(z):
        alt_term = math.log1p(((estimate - prior_sd*z) / se)**2 / df)
        return STANDARD_NORMAL.pdf(z) * math.exp((df + 1) / 2 * (null_term - alt_term))
    return quad(integrand, -math.inf, math.inf, epsabs=1e-12, epsrel=1e-10, limit=150)[0]


def verify_student(estimate, se, prior_sd, df, bf):
    """Independent finite-range integration of normalized t densities on the ms scale."""
    from scipy.stats import t
    scale = math.exp(math.lgamma((df+1)/2) - math.lgamma(df/2)) / (math.sqrt(df*math.pi)*se)
    def integrand(theta):
        density = scale * (1 + ((theta-estimate)/se)**2/df)**(-(df+1)/2)
        return density * STANDARD_NORMAL.pdf(theta/prior_sd) / prior_sd
    limit = 12 * prior_sd
    points = [estimate] if abs(estimate) < limit else []
    marginal = quad(integrand, -limit, limit, points=points, epsabs=1e-14, epsrel=1e-11)[0]
    reference = marginal / t.pdf(estimate, df=df, scale=se)
    if not math.isclose(bf, reference, rel_tol=1e-8, abs_tol=1e-10):
        raise ArithmeticError(f"Student-t evidence check failed for {estimate}, {se}, {df}, {prior_sd}")


def response_estimates():
    from common import EFFECT_WEIGHTS, cohort, load_trials
    from regressions import design, fit, summarize_regression
    from responses import benefit_summary
    from tail_contrast import cluster_estimate

    frame, _, _, _, _, _, _, omitted = load_trials()
    for label, expected in (("provisional42", (42, 41)), ("primary40", (40, 40))):
        sample = cohort(frame[frame.kept], label, omitted)
        clusters = sample.groupby("person").cluster.first()
        n, g = sample.person.nunique(), sample.cluster.nunique()
        if (n, g) != expected:
            raise ValueError(f"{label} gives {(n, g)} records and recording clusters, expected {expected}")
        values, _ = benefit_summary(sample)
        comparisons = (
            ("pooled", "mean_benefit_ms", "overall_AT_minus_Baseline"),
            ("pooled", "near_minus_far_benefit_ms", "observed_near_minus_far"),
            ("nominal_matched", "near_minus_far_benefit_ms", "observed_near_minus_far"),
            ("offset_500_exact", "near_minus_far_benefit_ms", "observed_near_minus_far"),
        )
        for reference, metric, outcome in comparisons:
            for effect in EFFECTS:
                # The native cell summaries use the Baseline-minus-AT benefit.
                participant_values = -(values[reference, metric] @ EFFECT_WEIGHTS[effect])
                estimate = cluster_estimate(participant_values, clusters)
                if (estimate["n"], estimate["clusters"]) != expected:
                    raise ValueError(f"Incomplete participant contrast for {label}, {reference}, {effect}")
                yield dict(cohort=label, n=n, clusters=g, reference=reference, outcome=outcome, effect=effect,
                           estimate_ms=estimate["estimate_ms"], se_ms=estimate["se_ms"])

        model = partial(design, joint=True, kind="distance", order=1, history=False)
        observations = sample[sample.family.isin(["AT", "Baseline"])]
        fitted, diagnostics = fit(observations, model, log_rt=False)
        if not diagnostics["converged"] or (diagnostics["participants"], diagnostics["clusters"]) != expected:
            raise ValueError(f"Invalid joint regression for {label}")
        predictions = summarize_regression("joint_linear_distance", fitted, True, model, g, "identity", "ms")
        for row in predictions:
            if row["metric"] == "AT_near_minus_far" and row["effect"] in EFFECTS:
                # The shared matched baseline cancels in each predicted near–far difference.
                yield dict(cohort=label, n=n, clusters=g, reference="pooled",
                           outcome="adjusted_linear_near_minus_far", effect=row["effect"],
                           estimate_ms=row["mean"], se_ms=row["se"])


def main(output):
    rows = []
    for row in response_estimates():
        for prior_sd in PRIORS_MS:
            estimate, se, df = row["estimate_ms"], row["se_ms"], row["clusters"]-1
            result = normal_summary(estimate, se, prior_sd, BOUND_MS)
            verify_integral(estimate, se, prior_sd, BOUND_MS, result)
            bf_t = student_bf10(estimate, se, prior_sd, df)
            verify_student(estimate, se, prior_sd, df, bf_t)
            rows.append(dict(**row, prior_sd_ms=prior_sd, illustrative_bound_ms=BOUND_MS, **result,
                             t_df=df, bf10_t=bf_t))
    keys = [(r["cohort"], r["reference"], r["outcome"], r["effect"], r["prior_sd_ms"]) for r in rows]
    if len(set(keys)) != 120 or len(rows) != 120:
        raise ValueError("Expected 120 unique cohort, contrast and prior combinations")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Verified conjugate summaries by quadrature and wrote {len(rows)} rows to {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results/pps_replication/bayes_response.csv")
    main(parser.parse_args().output)
