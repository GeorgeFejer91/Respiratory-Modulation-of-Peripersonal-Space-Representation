"""Trial-level response models with participant cluster covariance."""

from functools import partial
import warnings

import numpy as np
import pandas as pd
from scipy import special, stats
import statsmodels.api as sm

from common import DISTANCES, EFFECT_WEIGHTS, SOAS, csv_output, json_output

MODELS = (
    ("joint_categorical", True, "categorical", 1, False, False),
    ("joint_quadratic_time", True, "categorical", 2, False, False),
    ("joint_log_latency", True, "categorical", 1, False, True),
    ("AT_numeric_SOA", False, "soa", 1, False, False),
    ("AT_numeric_SOA_history_noise", False, "soa", 1, True, False),
    ("AT_log_distance", False, "log_distance", 1, False, False),
    ("joint_linear_distance", True, "distance", 1, False, False),
)


def design(frame, joint, kind, order=1, history=False):
    condition = np.where(frame.cell.to_numpy() >= 2, .5, -.5)
    phase = np.where(frame.cell.to_numpy() % 2, .5, -.5)
    factorial = np.column_stack((np.ones(len(frame)), condition, phase, condition*phase))
    at = frame.family.eq("AT").to_numpy(dtype=float)
    levels = frame.probe.to_numpy(dtype=int)
    matrices = [factorial * at[:, None]] if joint else [factorial]
    indicators = np.eye(5)[levels, 1:]
    if kind == "categorical":
        distance = indicators
    else:
        source = np.asarray(SOAS) if kind == "soa" else DISTANCES["registered"][::-1]
        source = np.log(source) if kind == "log_distance" else source
        distance = ((source-source.mean())/source.std(ddof=1))[levels, None]
    interactions = (factorial[:, :, None] * distance[:, None, :]).reshape(len(frame), -1)
    matrices.append(interactions * at[:, None])
    if joint:
        matrices.extend((factorial*(1-at[:, None]), indicators*(1-at[:, None])))
    sequence, period, time = [frame[name].to_numpy(dtype=float) for name in ("sequence", "period", "time")]
    matrices.append(np.column_stack((sequence, sequence*phase, period, period*phase, time)))
    if order == 2:
        matrices.append((time**2)[:, None])
    if history:
        categories = {"noise_type": ("blue", "brown", "pink"),
                      "previous_family": ("AT", "Baseline", "Catch"), "previous_response": ("True",)}
        for field, values in categories.items():
            matrices.append(np.column_stack([frame[field].eq(level).to_numpy() for level in values]))
    return np.column_stack(matrices)


def reference_grid(joint):
    return pd.DataFrame([dict(cell=cell, family=family, probe=probe, time=0., sequence=0., period=0.,
                              noise_type="white", previous_family="block_start", previous_response="block_start")
                         for family in (("AT", "Baseline") if joint else ("AT",))
                         for cell in range(4) for probe in range(5)])


def marginal_predictions(params, grid, regression_design, link):
    matrix = regression_design(grid)
    linear = matrix @ params
    if link == "logit":
        mean = special.expit(linear)
        derivative = matrix * (mean*(1-mean))[:, None]
    else:
        mean, derivative = linear, matrix
    count = grid.family.nunique()
    return np.concatenate((mean[:, None], derivative), axis=1).reshape(count, 4, 5, -1)


def summarize_regression(name, result, joint, design_matrix, people, link, unit):
    pred = marginal_predictions(result.params, reference_grid(joint), design_matrix, link)
    at = pred[0]
    descriptions = {"AT_mean": at.mean(axis=1), "AT_near_minus_far": at[:,4]-at[:,0]}
    if joint:
        base = pred[1]
        descriptions.update(Baseline_mean=base.mean(axis=1),
                            Baseline_minus_AT_mean=base.mean(axis=1)-at.mean(axis=1),
                            nominal_Baseline_minus_AT_near_minus_far=(base[:,4]-at[:,4])-(base[:,0]-at[:,0]))
    covariance = result.cov_params()
    rows = []
    for metric, estimates in descriptions.items():
        for effect, w in EFFECT_WEIGHTS.items():
            mean, *gradient = w @ estimates
            negative_variance = np.asarray(gradient) @ covariance @ np.asarray(gradient)
            se = float(np.sqrt(negative_variance)) if negative_variance >= 0 else np.nan
            half = stats.t.ppf(.975, people-1)*se
            p = 2*stats.t.sf(abs(mean/se), people-1) if se > 0 else np.nan
            rows.append(dict(model=name, unit=unit, metric=metric, effect=effect, n=people,
                             mean=mean, se=se, ci_low=mean-half, ci_high=mean+half, p=p))
    return rows


def fit(frame, builder, log_rt, binary=False):
    x = builder(frame)
    n_people = frame.person.nunique()
    clusters = frame.cluster
    n_clusters = clusters.nunique()
    rank = np.linalg.matrix_rank(x)
    if rank != x.shape[1]:
        raise ValueError(f"Rank deficient ({rank} of {x.shape[1]} columns)")
    with warnings.catch_warnings(record=True) as messages:
        warnings.simplefilter("always")
        if binary:
            model = sm.GEE(frame.hit.astype(float), x, groups=clusters, family=sm.families.Binomial())
            result = model.fit(maxiter=120)
            converged = bool(result.converged)
        else:
            weights = 1/frame.groupby(["person", "cell", "family"]).rt.transform("size")
            y = np.log(frame.rt) if log_rt else frame.rt
            result = sm.WLS(y, x, weights=weights).fit(cov_type="cluster", cov_kwds={"groups": clusters, "use_correction": True})
            converged = True
    res = np.asarray(result.resid_response if binary else result.resid)
    diagnostic = dict(rows=len(frame), participants=n_people, clusters=n_clusters, rank=int(rank), design_columns=x.shape[1],
                      condition_number=float(np.linalg.cond(x)), converged=converged,
                      residual_percentiles=np.quantile(res,[.05,.5,.95]).tolist(),
                      min_covariance_eigenvalue=float(np.linalg.eigvalsh(result.cov_params()).min()),
                      warnings=[str(item.message) for item in messages])
    return result, diagnostic


def run(frame, destination):
    rows, diagnostics = [], []
    models = [(spec, False) for spec in MODELS] + [(("target_hit_joint", True, "categorical", 1, False, False), True),
                                                   (("AT_hit_by_probe", False, "categorical", 1, False, False), True)]
    for (name, joint, form, order, history, log_rt), binary in models:
        subset = frame[frame.family.isin(["AT", "Baseline"]) if joint else frame.family.eq("AT")]
        if not binary:
            subset = subset[subset.kept & (subset.rt.gt(0) if log_rt else True)]
        builder = partial(design, joint=joint, kind=form, order=order, history=history)
        try:
            result, diagnostic = fit(subset, builder, log_rt, binary)
            link = "logit" if binary else "identity"
            unit = "probability" if binary else "log_ms" if log_rt else "ms"
            rows.extend(summarize_regression(name, result, joint, builder, diagnostic["clusters"], link, unit))
            diagnostics.append(dict(model=name, status="estimated" if diagnostic["converged"] else "unconverged",
                                    excluded_nonpositive=int((frame.kept & frame.rt.le(0)).sum()) if log_rt else 0,
                                    **diagnostic))
        except (ValueError, ArithmeticError, np.linalg.LinAlgError) as error:
            diagnostics.append(dict(model=name, status="invalid", error=str(error)))
    csv_output(destination, "trial_regression_contrasts.csv", rows)
    json_output(destination, "trial_regression_diagnostics.json", diagnostics)
