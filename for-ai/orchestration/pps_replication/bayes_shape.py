"""Exploratory evidence for a change in a corrected RT contrast across five probes.

Each tested effect is a paired linear combination of the four experimental
cells. Its common response level is removed. H0 fixes the remaining four
orthonormal coefficients to zero. H1 gives each an independent N(0, tau²)
prior. Tau is in ms; the SD for any pairwise probe difference is sqrt(2)*tau.
These comparisons concern mean probe profiles, not sigmoid parameters.
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import linalg, special, stats

from common import EFFECT_WEIGHTS, ROOT, SOAS, cohort, load_trials
from responses import benefit_summary

EFFECTS = ("Grand mean", "Condition", "Phase", "Condition × Phase", "Phase within Control")
SCALES = (10., 20., 40.)
BASIS = linalg.helmert(len(SOAS))


def corrected_profiles(sample):
    """Return one complete participant × cell × probe tensor in canonical order."""
    _, profiles = benefit_summary(sample[sample.kept])
    people = sorted(sample.person.unique())
    index = pd.MultiIndex.from_product([people, range(4)], names=["person", "cell"])
    profiles = profiles.set_index(["person", "cell"]).reindex(index)
    at = profiles[[f"{probe}_at" for probe in range(len(SOAS))]]
    corrected = at.sub(profiles.pooled_baseline_ms, axis=0).to_numpy()
    if not np.isfinite(corrected).all():
        raise ValueError("A required person, cell, probe, or matched baseline is unavailable")
    return corrected.reshape(len(people), 4, len(SOAS)), sample.groupby("person").cluster.first().loc[people]


def cluster_covariance(scores, clusters):
    """Sandwich covariance of an equal-record mean, allowing linked records."""
    centered = scores - scores.mean(axis=0)
    grouped = pd.DataFrame(centered).groupby(clusters.to_numpy()).sum().to_numpy()
    n, g = len(scores), len(grouped)
    return (g / (g-1)) * (grouped.T @ grouped) / n**2


def profile_bf(mean, covariance, tau, independent_n=None, nodes=64):
    """Log BF01 from the summary likelihood under zero and the proper H1 prior."""
    prior = np.eye(len(mean)) * tau**2
    if independent_n is None:
        # Full cohort: the estimated covariance is treated as known.
        return (stats.multivariate_normal.logpdf(mean, cov=covariance)
                - stats.multivariate_normal.logpdf(mean, cov=covariance + prior))

    # For independent MVN records, integrate the same nuisance covariance
    # prior |Sigma|^(-(p+1)/2) in both models. Its arbitrary constant cancels.
    # The likelihood as a function of theta is proportional to a t density.
    dof = independent_n - len(mean)
    scale = ((independent_n-1) / dof) * covariance
    log_null = stats.multivariate_t.logpdf(mean, shape=scale, df=dof)
    # Under H1 the t likelihood is convolved with the Gaussian prior. Integrate
    # its gamma mixture over precision after the Gaussian convolution.
    points, weights = special.roots_genlaguerre(nodes, dof/2 - 1)
    log_density = [stats.multivariate_normal.logpdf(mean, cov=scale*(dof/(2*x)) + prior)
                   for x in points]
    log_alternative = special.logsumexp(log_density, b=weights) - special.gammaln(dof/2)
    return log_null - log_alternative


def run(output):
    frame, _, _, _, _, _, _, omitted = load_trials()
    rows = []
    for label in ("provisional42", "primary40"):
        sample = cohort(frame, label, omitted)
        tensor, clusters = corrected_profiles(sample)
        for effect in EFFECTS:
            response = np.einsum("ncp,c->np", tensor, EFFECT_WEIGHTS[effect])
            scores = response @ BASIS.T
            mean = scores.mean(axis=0)
            covariance = cluster_covariance(scores, clusters)
            # A singular sample estimate does not define the plug-in likelihood.
            np.linalg.cholesky(covariance)
            methods = [("cluster_normal_plugin", None)]
            if len(clusters) == clusters.nunique():
                methods.append(("independent_unknown_covariance", len(clusters)))
            for likelihood, independent_n in methods:
                for tau in SCALES:
                    log_bf = profile_bf(mean, covariance, tau, independent_n)
                    if independent_n is not None:
                        rough = profile_bf(mean, covariance, tau, independent_n, nodes=32)
                        if not np.isclose(rough, log_bf, rtol=0, atol=1e-8):
                            raise ValueError("Convolution quadrature did not stabilize")
                    rows.append(dict(cohort=label, effect=effect, likelihood=likelihood,
                                     n=len(tensor), clusters=clusters.nunique(), prior_sd_ms=tau,
                                     pair_difference_prior_sd_ms=np.sqrt(2)*tau,
                                     bf01=np.exp(log_bf), bf10=np.exp(-log_bf), log_bf01=log_bf,
                                     estimate_by_probe_ms=json.dumps(response.mean(axis=0).tolist()),
                                     helmert_mean_ms=json.dumps(mean.tolist()),
                                     helmert_cov_upper_ms2=json.dumps(covariance[np.triu_indices(4)].tolist())))
    output.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(output, index=False, lineterminator="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results/pps_replication/bayes_shape.csv")
    run(parser.parse_args().output)
