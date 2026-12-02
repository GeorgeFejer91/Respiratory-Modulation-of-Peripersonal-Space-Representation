"""Reuse the archived waveform-agnostic joint session likelihood with shared geometry."""

import sys
import time

import arviz as az
import numpy as np
import pymc as pm
import pytensor.tensor as pt

from common import COHORTS, EFFECTS, ROOT, SEED, W, csv_output, json_output

sys.path.insert(0,str(ROOT/"analysis/trial_cleaning"))
import session_time as archived

FIELDS = {"log_width": "sharpness_per_cm", "midpoint": "midpoint_cm"}


def reduce_model(model, shared, people):
    with model:
        beta = pm.Normal("shared_beta_"+shared, np.log(1/6) if shared=="log_width" else .5,
                         .7 if shared=="log_width" else .5)
        tau = pm.HalfNormal("shared_tau_"+shared,.5 if shared=="log_width" else .35)
        z = pm.Normal("shared_z_"+shared,0.,1.,dims="participant")
    zero = pt.zeros(3)
    return pm.do(model,{"beta_"+shared:pt.concatenate((beta[None],zero)),
                        "tau_"+shared:pt.concatenate((tau[None],zero)),
                        "z_"+shared:pt.concatenate((z[:,None],pt.zeros((people,3))),axis=1)},
                 make_interventions_shared=False)


def diagnostics(trace, model, remaining):
    data = trace["posterior"].dataset
    variables = [rv.name for rv in model.free_RVs] + [remaining+"_effect","mean_RT_effect_ms","far_minus_near_effect_ms"]
    if remaining=="midpoint_cm":
        variables.append("population_midpoint_effect_cm")
    else:
        variables.append("population_log_sharpness_effect")
    stats = az.summary(data, var_names=variables, kind="diagnostics", round_to="none")
    names = ["r_hat","ess_bulk","ess_tail"]
    if not np.isfinite(stats[names].to_numpy(dtype=float)).all():
        return dict(gate=False, diagnostic_missing_or_nonfinite=True),stats
    info = dict(max_rhat=float(stats.r_hat.max()),min_bulk_ess=float(stats.ess_bulk.min()),
                min_tail_ess=float(stats.ess_tail.min()),divergences=int(trace["sample_stats"].dataset.diverging.sum()))
    info["gate"] = info["divergences"]==0 and info["max_rhat"]<=1.01 and min(info["min_bulk_ess"],info["min_tail_ess"])>=400
    return info,stats


def predictive(arrays, at, base, times_at, times_base, rng):
    keys = ("baseline_mean","corrected_curve","time_trend","sigma_at","sigma_baseline")
    samples = arrays["baseline_mean"].shape[0]*arrays["baseline_mean"].shape[1]
    index = np.linspace(0,samples-1,600,dtype=int)
    draw = {k:arrays[k].reshape((samples,)+arrays[k].shape[2:])[index] for k in keys}
    rows = []
    for kind, trials, timing in (("AT",at,times_at),("Baseline",base,times_base)):
        counts, actual, _, average_time, _, _ = archived.moments(trials/1000.,timing,1)
        mean = draw["baseline_mean"][...,None] + np.einsum("sik,icdk->sicd",draw["time_trend"],average_time)
        if kind=="AT":
            mean += draw["corrected_curve"]
        sigma = draw["sigma_at" if kind=="AT" else "sigma_baseline"]
        sd = sigma[:,:,None,None]/np.sqrt(counts)
        se = np.sqrt((sd**2).sum(axis=1))/len(counts)
        simulated = mean + rng.normal(size=mean.shape)*sd
        obs = np.sum(((actual.mean(axis=0)-mean.mean(axis=1))/se)**2,axis=(1,2))
        rep = np.sum(((simulated.mean(axis=1)-mean.mean(axis=1))/se)**2,axis=(1,2))
        rows.append(dict(trial_type=kind,draws=len(index),replicated_ge_observed=int(np.sum(rep>=obs)),
                         tail_probability=float(np.mean(rep>=obs))))
    return rows


def run(dataset,destination,selected):
    _,_,people,_,retained,_,_,omitted = dataset
    ids = sorted({r["participant_id"] for r in retained}-set(omitted)-set(COHORTS[selected]))
    rows = [r for r in retained if r["participant_id"] in ids]
    at,base = archived.tensors(rows,ids)
    ta,tb = archived.time_arrays(rows,ids,people)
    assert np.isfinite(at).sum()==sum(r["trial_type"]=="Audio-Tactile" for r in rows)
    assert np.isfinite(base).sum()==sum(r["trial_type"]=="Baseline" for r in rows)
    destination.mkdir(parents=True,exist_ok=True)
    all_effects,predictions = [],[]
    for i,(shared,frozen) in enumerate(FIELDS.items()):
        other = next(x for x in FIELDS.values() if x!=frozen)
        model = reduce_model(archived.make_model(ids,at,base,ta,tb,shape="broad",rolling=False,order=1),shared,len(ids))
        attempts = []
        for j,(tune,draws) in enumerate(((1000,1200),(1800,2000))):
            clock = time.monotonic()
            with model:
                trace = pm.sample(tune=tune,draws=draws,chains=4,cores=4,random_seed=SEED+500+i*10+j,
                                  nuts_sampler="nutpie",nuts={"target_accept":.99,"adaptation":"diag"},
                                  progressbar=False,compute_convergence_checks=False)
            trace = archived.directional.complete_trace(trace,True,SEED+510+i*10+j)
            info,diag = diagnostics(trace,model,other)
            attempts.append(dict(tune=tune,draws_per_chain=draws,chains=4,seconds=time.monotonic()-clock,**info))
            json_output(destination,shared+"_attempts.json",attempts)
            diag.to_csv(destination/(shared+"_diagnostics_"+str(j+1)+".csv"))
            if info["gate"]:
                break
        post = trace["posterior"].dataset
        keep = ("midpoint_cm","sharpness_per_cm","amplitude","corrected_curve","baseline_mean","time_trend",
                "sigma_at","sigma_baseline","beta_time")
        arrays = {key:post[key].values for key in keep}
        assert np.allclose(np.diff(arrays[frozen],axis=-1),0,atol=1e-10)
        assert np.all(arrays["amplitude"]>0)
        np.savez(destination/(shared+"_posterior.npz"),**arrays)
        estimates = {q:arrays[q].mean(axis=2) for q in FIELDS.values()}
        estimates["corrected_mean_RT_ms"] = 1000*arrays["corrected_curve"].mean(axis=(2,4))
        estimates["corrected_far_minus_near_RT_ms"] = 1000*(arrays["corrected_curve"][...,-1]-arrays["corrected_curve"][...,0]).mean(axis=2)
        for q,a in estimates.items():
            a = a @ W.T if q!=frozen else np.zeros(a.shape[:2]+(len(EFFECTS),))
            effects = archived.directional.summarize_draws(a,shared,q,EFFECTS)
            all_effects.extend(dict(**effect,status="fixed_by_model" if q==frozen else "estimated",
                                    convergence_gate=info["gate"]) for effect in effects)
        predictions.extend(dict(model=shared, convergence_gate=info["gate"],**row)
                           for row in predictive(arrays,at,base,ta,tb,np.random.default_rng(SEED+540+i)))
        csv_output(destination,"bayesian_reduced_effects.csv",all_effects)
        csv_output(destination,"bayesian_reduced_predictive_checks.csv",predictions)
        print(f"Bayesian reduction {shared}: gate={info['gate']}",flush=True)
