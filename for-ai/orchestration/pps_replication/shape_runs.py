"""Finite likelihood, held-probe, profiling and recovery batches."""

from concurrent.futures import ProcessPoolExecutor
import os

import numpy as np
from scipy import optimize, special, stats
from threadpoolctl import threadpool_limits

from common import EFFECT_WEIGHTS, SEED, csv_output, json_output, paired_summary
from mixed import CurveLikelihood, MODELS, adjusted_cells

AXES = ("registered", "trajectory")
SHAPES = MODELS[3:]
TARGETS = ("Condition", "Phase", "Condition × Phase")
PARAMETERS = ("midpoint_cm", "sharpness_per_cm")
WORKERS = min(6, os.cpu_count() or 1)


def fit_record(model, result, attempts):
    return dict(model=model.model, neg_log_likelihood=float(result.fun), params=result.x.tolist(),
                converged=bool(result.success), bound_indices=model.edge_flags(result.x), attempts=attempts,
                gradients_inf=float(np.max(np.abs(result.jac))) if result.jac is not None else None)


def full_fit(job):
    with threadpool_limits(limits=1):
        cells, axis, name = job
        model = CurveLikelihood(cells, axis, name)
        fit, attempts = model.fit()
        record = fit_record(model, fit, attempts)
        if model.has_shape:
            dense = CurveLikelihood(cells,axis,name,nodes=21)
            wide = CurveLikelihood(cells,axis,name,nodes=21,wide=True)
            wide_fit, wide_attempts = wide.fit(starts=[fit.x, wide.initial(.55,1.3,-.25)])
            record.update(dense_same_fit_nll=float(dense.objective(fit.x)),
                          dense_wide=fit_record(wide,wide_fit,wide_attempts))
        return dict(axis=axis, **record)


def held_fit(job):
    with threadpool_limits(limits=1):
        cells, axis, name, held, nodes = job
        model = CurveLikelihood(cells,axis,name,omit=held,nodes=nodes)
        fit, attempts = model.fit()
        score = model.log_density(fit.x,full=True)-model.log_density(fit.x)
        return dict(axis=axis, held_probe=held, held_distance_cm=model.axis_cm[held], people=len(score),
                    nodes=nodes, person_mean_scores=(score/4).tolist(),
                    log_predictive_density=float(score.sum()), per_bin_mean_log_score=float(score.mean()/4),
                    **fit_record(model,fit,attempts))


def projected_start(original, vector, fixed, bounds):
    low, high = np.asarray(bounds).T
    extreme_low = np.where(vector>=0,low,high)
    extreme_high = np.where(vector>=0,high,low)
    current = vector @ original
    extreme = extreme_high if fixed>current else extreme_low
    fraction = (fixed-current)/(vector @ extreme-current) if fixed!=current else 0.
    return np.where(vector!=0, original+fraction*(extreme-original), original)


def profile(job):
    with threadpool_limits(limits=1):
        cells, name, original, original_nll, quantity, effect = job
        model = CurveLikelihood(cells,"registered",name)
        vector = model.effect_vector(quantity,effect)
        if not np.any(vector):
            return [dict(model=name, quantity=quantity, effect=effect, status="fixed_by_model", fixed=0.)]
        bounds = np.asarray(model.bounds)
        lo = float(vector @ np.where(vector>=0,bounds[:,0],bounds[:,1]))
        hi = float(vector @ np.where(vector>=0,bounds[:,1],bounds[:,0]))
        center = float(vector @ original)
        grid = np.unique(np.r_[np.linspace(lo,hi,17),0.,center])
        rows = []
        starts = {-1: original, 1: original}
        for fixed in sorted(grid,key=lambda x:abs(x-center)):
            side = -1 if fixed<center else 1
            guess = projected_start(starts[side],vector,float(fixed),model.bounds)
            constraint = optimize.LinearConstraint(vector[None,:], [fixed], [fixed])
            try:
                best, _ = model.fit(starts=[guess],constraint=constraint,maxiter=110)
                if not best.success:
                    alt = projected_start(original,vector,float(fixed),model.bounds)
                    best,_ = model.fit(starts=[best.x,alt],constraint=constraint,maxiter=180)
                if best.success:
                    starts[side] = best.x
                rows.append(dict(model=name,quantity=quantity,effect=effect,fixed=fixed,fit_center=center,
                                 objective=float(best.fun), original_objective=original_nll,
                                 constraint_error=float(abs(vector@best.x-fixed)), status="estimated" if best.success else "unconverged",
                                 iterations=int(best.nit),bounds=";".join(map(str,model.edge_flags(best.x)))))
            except (ValueError,RuntimeError,ArithmeticError) as error:
                rows.append(dict(model=name,quantity=quantity,effect=effect,fixed=fixed,fit_center=center,
                                 status="failed",message=str(error)))
        objective = min([original_nll]+[r["objective"] for r in rows if r["status"]=="estimated"])
        cutoff = stats.chi2.ppf(.95,1)
        for row in rows:
            if row["status"]=="estimated":
                row["twice_likelihood_loss"] = 2*(row["objective"]-objective)
                row["within_conditional_cutoff"] = bool(row["twice_likelihood_loss"]<=cutoff)
        return rows


def resampled(cells, rng):
    index = rng.integers(len(cells["y"]),size=len(cells["y"]))
    return {key:value[index] for key,value in cells.items()}


def simulate(cells, rng, generator):
    n = len(cells["y"])
    model = CurveLikelihood(cells,"registered","vary_midpoint")
    shape_offset = rng.normal(0,.15,size=(n,1,1))
    m = np.array([.45,.45,.45+10./model.span,.45+10./model.span])[None,:,None]+shape_offset
    q = special.expit((model.x[None,None,:]-m)/.16)-.5
    independent = rng.normal(size=(n,4,5))*np.sqrt(cells["variance"])
    shared = rng.normal(size=(n,4,1))*np.sqrt(cells["shared"]+15.**2)[...,None]
    secular = rng.normal(size=(n,1,1))*np.sqrt(cells["time_variance"])[:,None,None]*cells["time"]
    amplitude = rng.normal(80.,18.,size=(n,4,1)) if generator=="known_transition" else 0.
    return {**cells,"y": -20.+amplitude*q+independent+shared+secular}


def check_refit(job):
    with threadpool_limits(limits=1):
        cells, name, original, generator, draw = job
        code = {"bootstrap": 10, "flat": 20, "known_transition": 30}[generator]
        rng = np.random.default_rng(SEED+code*100+draw)
        sampled = resampled(cells,rng) if generator=="bootstrap" else simulate(cells,rng,generator)
        model = CurveLikelihood(sampled,"registered",name)
        starts = ([original,model.initial(.30,1.2,.30)] if generator=="bootstrap" else
                  [model.initial(.4,1.5,.4),model.initial(.65,.8,.0)])
        best, attempts = model.fit(starts=starts,maxiter=160)
        record = dict(generator=generator,draw=draw,**fit_record(model,best,attempts))
        for quantity in PARAMETERS:
            for effect in TARGETS:
                record[quantity+"_"+effect] = float(model.effect_vector(quantity,effect) @ best.x)
        if generator!="bootstrap":
            references = [CurveLikelihood(sampled,"registered",alternative).fit()[0].fun for alternative in MODELS[:3]]
            record["shape_minus_best_reference_nll"] = float(best.fun-min(references))
            if generator=="known_transition":
                record["midpoint_condition_error_cm"] = record["midpoint_cm_Condition"]-10.
        return record


def run(frame, destination):
    cells = adjusted_cells(frame)
    pieces = {held: adjusted_cells(frame, held=held) for held in range(5)}
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        fits = list(pool.map(full_fit, [(cells,axis,model) for axis in AXES for model in MODELS]))
        json_output(destination,"likelihood_fits.json",fits)
        print("Boundary: completed full likelihood fits",flush=True)
        folds = list(pool.map(held_fit, [(subset,axis,model,held,11) for held,subset in pieces.items()
                                         for axis in AXES for model in MODELS]))
        json_output(destination,"held_probe_fits.json",folds)
        csv_output(destination,"held_probe_scores.csv", [{k:v for k,v in row.items() if k not in
                   ("params","attempts","bound_indices")} for row in folds])
        print("Boundary: completed held-probe likelihoods",flush=True)
        primary = {row["model"]:row for row in fits if row["axis"]=="registered" and row["model"] in SHAPES}
        jobs = [(cells,name,np.array(row["params"]),row["neg_log_likelihood"],quantity,effect)
                for name,row in primary.items() for quantity in PARAMETERS for effect in TARGETS]
        profiles = []
        for returned in pool.map(profile,jobs):
            profiles.extend(returned)
            csv_output(destination,"profile_likelihood.csv",profiles)
        print("Boundary: completed factorial likelihood profiles",flush=True)
        jobs = [(cells,name,np.array(primary[name]["params"]),generator,draw)
                for name in ("vary_midpoint","vary_both")
                for generator,count in (("bootstrap",24),("flat",12),("known_transition",12)) for draw in range(count)]
        checks = list(pool.map(check_refit,jobs))
        json_output(destination,"mixed_recovery_refits.json",checks)
        csv_output(destination,"mixed_recovery_refits.csv",[{k:v for k,v in row.items() if k not in
                   ("params","attempts","bound_indices")} for row in checks])
        print("Boundary: completed participant resampling and recovery",flush=True)


def numerical_followup(frame, destination):
    pieces = {held: adjusted_cells(frame, held=held) for held in range(5)}
    jobs = [(subset,axis,model,held,nodes) for held,subset in pieces.items()
            for axis in AXES for model in MODELS for nodes in (11,21)]
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        folds = list(pool.map(held_fit,jobs))
    json_output(destination,"matched_held_probe_scores.json",folds)
    contrasts = []
    rng = np.random.default_rng(SEED+22)
    for axis in AXES:
        for nodes in (11,21):
            scores = {model:np.asarray([row["person_mean_scores"] for row in folds
                      if row["model"]==model and row["axis"]==axis and row["nodes"]==nodes])
                      for model in MODELS}
            for model in MODELS:
                diff = scores[model]-scores["linear"]
                contrasts.append(dict(axis=axis,nodes=nodes,model=model,reference="linear",unit="nats per AT bin",
                                      fold_mean_differences=diff.mean(axis=1).tolist(),
                                      **paired_summary(diff.mean(axis=0),rng)))
    csv_output(destination,"held_score_paired_contrasts.csv",contrasts)
