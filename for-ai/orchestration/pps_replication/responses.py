"""Participant-weighted response estimands and data audit."""

import warnings

import numpy as np
import pandas as pd
from scipy import stats

from common import (COHORTS, EFFECT_WEIGHTS, KEYS, SEED, cell_array, cohort, contrast_bounds, csv_output,
                    json_output, paired_rows, paired_summary, probe_array)
from paper_analysis import interaction
from phase_rt import phase_values, summarize
from pps_soa import analyze


def audit(frame, roster, counts, keep_quality, destination):
    keys = ["condition", "phase", "family", "soa_ms", "observed_block", "sequence", "noise_type"]
    counts_by_cell = (frame.groupby(keys, observed=True).agg(
        observed=("trial_id", "size"), people=("person", "nunique"), hits=("hit", "sum"),
        unknown_hit_rt=("missing_hit_rt", "sum"), false_alarms=("false_alarm", "sum"),
        kept=("kept", "sum")).reset_index())
    csv_output(destination, "trial_opportunities.csv", counts_by_cell)
    per_person = frame.groupby("person").trial_index.agg(["size", "nunique", "min", "max"])
    expected_order = frame.person.map(roster.condition_order)
    inferred_order = frame.groupby("person").condition.transform("first") + "-" + frame.groupby("person").condition.transform("last")
    audit_counts = dict(canonical_cleaning=counts, primary_people=int(frame.person.nunique()),
                        unique_trial_ids=int(frame.trial_id.nunique()), retained_counts=frame[frame.kept].family.value_counts().to_dict(),
                        outcome_counts=frame.groupby("family").outcome.value_counts().unstack(fill_value=0).to_dict("index"),
                        roster_order_mismatch_people=int(frame.loc[expected_order.ne(inferred_order), "person"].nunique()),
                        within_person_index_duplicates=int((per_person["size"] - per_person["nunique"]).sum()),
                        missing_chronological_indices=int((per_person["max"] - per_person["min"] + 1 - per_person["nunique"]).sum()),
                        sequence_people=frame[["person", "sequence"]].drop_duplicates().sequence.value_counts().to_dict(),
                        primary_observed_and_planned=frame.person.value_counts().to_frame("observed").join(
                            roster.planned_trials.astype(int)).sum().to_dict(), quality=keep_quality)
    json_output(destination, "source_audit.json", audit_counts)


def reproduce(people, trials, kept, omitted, destination, selected):
    excluded = set(COHORTS[selected]) | omitted
    soa = analyze(people, trials, excluded=tuple(sorted(excluded)))[0]
    primary = [row for row in kept if row["participant_id"] not in excluded]
    registered = [interaction(primary, control=control, categorical=categorical)
                  for control in (False, True) for categorical in (False, True)]
    phases = summarize(phase_values(people, trials))
    json_output(destination, "reproduced_anchors.json", dict(cohort=selected, soa=soa["anova"], endpoint=soa["endpoint_contrast"],
                phase_primary40_reference=phases["contrasts"], registered_numeric_categorical=registered))


def benefit_summary(data):
    at = data[data.family.eq("AT")]
    base = data[data.family.eq("Baseline")]
    base_mean = base.groupby(KEYS).rt.mean()
    a = probe_array(at.groupby(KEYS + ["probe"]).rt.mean())
    b = probe_array(base.groupby(KEYS + ["probe"]).rt.mean())
    definitions = {}
    for label, benefit in (("pooled", a.rsub(base_mean, axis=0)), ("nominal_matched", b - a)):
        definitions[label, "mean_benefit_ms"] = cell_array(benefit.mean(axis=1, skipna=False))
        definitions[label, "near_minus_far_benefit_ms"] = cell_array(benefit[4] - benefit[0])
    exact_far, exact_near = b[1] - a[0], b[4] - a[3]
    definitions["offset_500_exact", "mean_two_probe_benefit_ms"] = cell_array((exact_far + exact_near) / 2)
    definitions["offset_500_exact", "near_minus_far_benefit_ms"] = cell_array(exact_near - exact_far)
    raw_mean = cell_array(a.mean(axis=1, skipna=False))
    definitions["raw_AT", "mean_latency_ms"] = raw_mean
    definitions["raw_AT", "near_minus_far_latency_ms"] = cell_array(a[4] - a[0])
    definitions["raw_Baseline", "mean_latency_ms"] = cell_array(base_mean)
    curves = a.join(b, lsuffix="_at", rsuffix="_nominal_baseline").assign(pooled_baseline_ms=base_mean)
    return definitions, curves.reset_index()


def linked_cluster_rows(values, clusters, rng, **metadata):
    output = []
    for label, weight in EFFECT_WEIGHTS.items():
        series = pd.Series(values.to_numpy() @ weight, index=values.index).dropna()
        group = series.groupby(clusters.reindex(series.index)).agg(["sum","size"])
        n, g = len(series), len(group)
        mean = series.mean()
        cluster_score = group["sum"]-mean*group["size"]
        se = np.sqrt(g/(g-1)*np.square(cluster_score).sum())/n
        d = rng.integers(g,size=(4999,g))
        boot = group["sum"].to_numpy()[d].sum(axis=1)/group["size"].to_numpy()[d].sum(axis=1)
        half = stats.t.ppf(.975,g-1)*se
        output.append(dict(**metadata,effect=label,n=n,clusters=g,mean=mean,ci_low=mean-half,ci_high=mean+half,
                           bootstrap_low=np.quantile(boot,.025),bootstrap_high=np.quantile(boot,.975),
                           p=2*stats.t.sf(abs(mean/se),g-1) if se else float(mean==0)))
    return output


def response_effects(frame, omitted, destination, selected):
    tests, curves = [], []
    linked = []
    rng = np.random.default_rng(SEED)
    primary = {}
    for label in COHORTS:
        subset = cohort(frame[frame.kept], label, omitted)
        metrics, profiles = benefit_summary(subset)
        curves.append(profiles.assign(cohort=label))
        for (reference, metric), values in metrics.items():
            tests.extend(paired_rows(values, cells=True, rng=rng, cohort=label, reference=reference, metric=metric))
            if label == selected and reference == "pooled":
                primary[metric] = values
            if label == "provisional42":
                clusters = subset.groupby("person").cluster.first()
                linked.extend(linked_cluster_rows(values, clusters, rng, reference=reference, metric=metric))
    csv_output(destination, "paired_response_contrasts.csv", tests)
    csv_output(destination, "participant_curves.csv", pd.concat(curves, ignore_index=True))
    csv_output(destination, "linked_cluster_contrasts.csv", linked)
    return primary


def distributional(frame, destination):
    at = frame[frame.kept & frame.family.eq("AT")]
    base = frame[frame.kept & frame.family.eq("Baseline")]
    results = []
    rng = np.random.default_rng(SEED + 1)
    for quantile in (.25, .50, .75, .90):
        at_probe = probe_array(at.groupby(KEYS + ["probe"]).rt.quantile(quantile))
        base_cell = base.groupby(KEYS).rt.quantile(quantile)
        benefit = at_probe.rsub(base_cell, axis=0)
        estimates = {"mean_quantile_benefit_ms": benefit.mean(axis=1, skipna=False),
                     "quantile_benefit_near_minus_far_ms": benefit[4] - benefit[0],
                     "AT_mean_quantile_ms": at_probe.mean(axis=1, skipna=False), "Baseline_quantile_ms": base_cell}
        for metric, values in estimates.items():
            results.extend(paired_rows(cell_array(values), cells=True, rng=rng, quantile=quantile, metric=metric))
    csv_output(destination, "rt_quantile_contrasts.csv", results)


def binomial_effects(frame, destination):
    rng = np.random.default_rng(SEED + 2)
    results, bounds, profile = [], [], []
    catch = frame[frame.family.eq("Catch")].groupby(KEYS).false_alarm.agg(["sum", "size"])
    fa = (catch["sum"] + .5)/(catch["size"]+1)
    results.extend(paired_rows(cell_array(catch["sum"]/catch["size"]), cells=True, rng=rng, metric="catch_false_alarm_rate"))
    by_family = {}
    for label in ("AT", "Baseline"):
        trial = frame[frame.family.eq(label)].copy()
        hit_counts = trial.groupby(KEYS).hit.agg(["sum", "size"])
        for metric in ("hit", "missing_hit_rt"):
            denom = trial if metric == "hit" else trial[trial.hit]
            by_probe = probe_array(denom.groupby(KEYS + ["probe"])[metric].mean())
            measure = by_probe.mean(axis=1, skipna=False) if label == "AT" else denom.groupby(KEYS)[metric].mean()
            results.extend(paired_rows(cell_array(measure), cells=True, rng=rng, metric=label+"_"+metric+"_rate"))
            if label == "AT":
                results.extend(paired_rows(cell_array(by_probe[4]-by_probe[0]), cells=True, rng=rng,
                                           metric=label+"_"+metric+"_rate_near_minus_far"))
            if metric == "hit":
                by_family[label] = measure
            profile.append(by_probe.reset_index().assign(family=label, metric=metric))
        adjusted_hit = (hit_counts["sum"]+.5)/(hit_counts["size"]+1)
        zh, zf = stats.norm.ppf(adjusted_hit), stats.norm.ppf(fa.reindex(adjusted_hit.index))
        for metric, values in (("operational_dprime", zh-zf), ("operational_criterion", -.5*(zh+zf))):
            results.extend(paired_rows(cell_array(pd.Series(values, index=adjusted_hit.index)), cells=True, rng=rng,
                                       metric=f"{label}_{metric}"))
        for threshold in (400, 600, 800):
            base_adverse = ~trial.hit | trial.rt.gt(threshold)
            trial = trial.assign(lower=base_adverse, upper=base_adverse | trial.missing_hit_rt)
            grouped = trial.groupby(KEYS + ["probe"])[["lower", "upper"]].mean()
            pooled = grouped.groupby(KEYS).mean() if label == "AT" else trial.groupby(KEYS)[["lower", "upper"]].mean()
            analyses = {"overall": (pooled.lower, pooled.upper)}
            if label == "AT":
                lo, hi = probe_array(grouped.lower), probe_array(grouped.upper)
                analyses["near_minus_far"] = lo[4]-hi[0], hi[4]-lo[0]
            for scope, (lower, upper) in analyses.items():
                l, u = cell_array(lower).to_numpy(), cell_array(upper).to_numpy()
                for effect, weight in EFFECT_WEIGHTS.items():
                    lo, hi = contrast_bounds(l, u, weight)
                    left, right = paired_summary(lo), paired_summary(hi)
                    bounds.append(dict(family=label, scope=scope, threshold_ms=threshold, effect=effect, n=left["n"],
                                       identified_low=left["mean"], identified_high=right["mean"],
                                       sampling_outer_low=left["ci_low"], sampling_outer_high=right["ci_high"]))
    results.extend(paired_rows(cell_array(by_family["AT"]-by_family["Baseline"]), cells=True, rng=rng,
                               metric="AT_minus_Baseline_hit_rate"))
    csv_output(destination, "binary_and_sdt_contrasts.csv", results)
    csv_output(destination, "recorded_response_bounds.csv", bounds)
    csv_output(destination, "binary_probe_profiles.csv", pd.concat(profile, ignore_index=True))


def equivalence_and_precision(primary, clusters, destination):
    bounds, simulations = [], []
    rng = np.random.default_rng(SEED + 3)
    for metric, cells in primary.items():
        for effect, weight in list(EFFECT_WEIGHTS.items())[:4]:
            values = pd.Series(cells.to_numpy() @ weight,index=cells.index).dropna()
            grouped = values.groupby(clusters.reindex(values.index)).agg(["sum","size"])
            n, g, mean = len(values), len(grouped), values.mean()
            score = grouped["sum"].to_numpy()-mean*grouped["size"].to_numpy()
            se = np.sqrt(g/(g-1)*np.square(score).sum())/n
            half = stats.t.ppf(.95, g-1)*se
            for margin in (5, 10, 15, 20):
                p = max(stats.t.sf((mean + margin)/se, g-1), stats.t.cdf((mean-margin)/se, g-1))
                bounds.append(dict(metric=metric, effect=effect, n=n, clusters=g,bound_ms=margin, mean=mean, low90=mean-half,
                                   high90=mean+half, minimum_symmetric_bound=abs(mean)+half, p_tost=p, passes=p<.05))
            samples = rng.integers(g,size=(2000,g))
            sampled_scores, sampled_n = score[samples],grouped["size"].to_numpy()[samples]
            totals = sampled_n.sum(axis=1)
            draw_mean = sampled_scores.sum(axis=1)/totals
            resampled_scores = sampled_scores-draw_mean[:,None]*sampled_n
            boot_se = np.sqrt(g/(g-1)*np.square(resampled_scores).sum(axis=1))/totals
            half95 = stats.t.ppf(.975, g-1)*boot_se
            for shift in (0, 5, 10, 20):
                est = draw_mean + shift
                simulations.append(dict(metric=metric, effect=effect, hypothetical_shift_ms=shift,
                                        n=n, clusters=g, simulations=len(samples), interval_coverage=np.mean(abs(est-shift)<=half95),
                                        detects_vs_zero=np.mean(abs(est)>half95)))
    csv_output(destination, "equivalence_bound_sensitivity.csv", bounds)
    csv_output(destination, "empirical_precision_simulation.csv", simulations)


def questionnaire_links(primary, roster, destination):
    rng = np.random.default_rng(SEED + 4)
    frame = roster.replace("", np.nan)
    source = frame.filter(regex="^maia2_(?!item)").apply(pd.to_numeric)
    source["spatial_frame_code_change"] = (pd.to_numeric(frame.spfrref_viscereality_ordinal)
                                          - pd.to_numeric(frame.spfrref_control_ordinal))
    results = []
    for metric, cells in primary.items():
        interaction = pd.Series(cells.to_numpy() @ EFFECT_WEIGHTS["Condition × Phase"], index=cells.index, name="interaction")
        for covariate in source:
            pairs = source[[covariate]].join(interaction, how="inner").dropna().to_numpy()
            n = len(pairs)
            sample = pairs[rng.integers(n, size=(4999, n))]
            ranks = stats.rankdata(sample, axis=1)
            ranks -= ranks.mean(axis=1, keepdims=True)
            denominator = np.sqrt((ranks[...,0]**2).sum(1)*(ranks[...,1]**2).sum(1))
            boot = np.divide((ranks[...,0]*ranks[...,1]).sum(1), denominator,
                             out=np.full(len(ranks), np.nan), where=denominator>0)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", stats.ConstantInputWarning)
                test = stats.spearmanr(pairs[:,0], pairs[:,1])
            results.append(dict(metric=metric, covariate=covariate, n=n, rho=test.statistic,
                                ci_low=np.nanquantile(boot,.025), ci_high=np.nanquantile(boot,.975),
                                p=test.pvalue, undefined_refits=int(np.isnan(boot).sum())))
    csv_output(destination, "questionnaire_response_correlations.csv", results)


def period_effects(primary, frame, destination):
    rows = []
    seq = frame.groupby("person").sequence.first()
    for metric, cells in primary.items():
        conditions = seq.reindex(cells.index).to_numpy() > 0
        for scope, weight in (("phase", np.array([-1., 1.])), ("mean", np.array([.5, .5]))):
            control, visc = cells.to_numpy()[:, :2] @ weight, cells.to_numpy()[:, 2:] @ weight
            difference = visc - control
            first = np.where(conditions, visc, control)
            second = np.where(conditions, control, visc)
            for name, vector in (("condition_effect_control_first", difference[~conditions]),
                                 ("condition_effect_viscereality_first", difference[conditions]),
                                 ("period2_minus_period1", second-first)):
                rows.append(dict(metric=metric, summary=scope, comparison=name, **paired_summary(vector)))
            for label, a, b in (("first_period_viscereality_minus_control", first[conditions], first[~conditions]),
                                ("sequence_difference_in_treatment_effect", difference[conditions], difference[~conditions])):
                test = stats.ttest_ind(a, b, equal_var=False)
                low, high = test.confidence_interval()
                rows.append(dict(metric=metric, summary=scope, comparison=label, n=len(a)+len(b), n_a=len(a), n_b=len(b),
                                 mean=a.mean()-b.mean(), ci_low=low, ci_high=high, p=test.pvalue))
    csv_output(destination, "period_sequence_sensitivities.csv", rows)
