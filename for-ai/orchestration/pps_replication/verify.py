"""Independent numerical references and archived-evidence verification."""

import argparse
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import subprocess

import numpy as np
import pandas as pd
from scipy import stats

from common import COHORTS, FULL_OUTPUT, INPUTS, OUTPUT, ROOT, json_output, sha


def archive_receipts():
    verified = []
    historical = []
    missing_local_traces = []
    mismatches = []
    receipts = list((ROOT/"results/boundary_methods").glob("*.json"))
    receipts.append(ROOT/"results/trial_cleaning/manifest.json")
    for path in receipts:
        record = json.loads(path.read_text(encoding="utf-8-sig"))
        groups = [record[k] for k in ("sha256", "input", "input_sha256", "source_sha256",
                                     "reference_sha256", "artifacts_sha256") if isinstance(record.get(k),dict)]
        for paths in groups:
            for name, value in paths.items():
                if not isinstance(value,str) or len(value)!=64 or any(c not in "0123456789abcdef" for c in value):
                    continue
                candidates = [ROOT/name,path.parent/name,ROOT/"data/raw"/name]
                asset = next((p for p in candidates if p.is_file()),None)
                if asset is None:
                    mismatches.append((path.name,name,"missing"))
                    continue
                if sha(asset)!=value:
                    relative = asset.relative_to(ROOT).as_posix()
                    git = subprocess.run(["git","show",f"HEAD:{relative}"],cwd=ROOT,capture_output=True,check=False)
                    if git.returncode or hashlib.sha256(git.stdout).hexdigest()!=value:
                        history = subprocess.check_output(["git","log","--all","--format=%H","--",relative],
                                                          cwd=ROOT,text=True).splitlines()
                        for revision in history:
                            blob = subprocess.run(["git","show",f"{revision}:{relative}"],cwd=ROOT,capture_output=True,check=False)
                            if not blob.returncode and hashlib.sha256(blob.stdout).hexdigest()==value:
                                historical.append(dict(receipt=path.name,path=relative,commit=revision))
                                break
                        else:
                            mismatches.append((path.name,relative,"digest"))
                            continue
                verified.append((path.name,asset.relative_to(ROOT).as_posix()))
        for name,value in record.get("local_trace_sha256",{}).items():
            local = ROOT/".for-ai-local/trial_cleaning"/name
            if not local.is_file():
                missing_local_traces.append(name)
            elif sha(local)!=value:
                mismatches.append((path.name,name,"local_trace_digest"))
    return dict(receipts=len(receipts), verified_hashes=len(verified), historical_sources=historical,
                missing_local_traces=missing_local_traces,
                mismatches=mismatches)


def independent_primary(output, selected):
    trials = pd.read_csv(INPUTS[1])
    trials = trials[~trials.participant_id.isin(COHORTS[selected])].copy()
    trials["hit"] = trials.outcome.eq("hit")
    candidates = trials[trials.hit & trials.response_given & trials.reaction_time_ms.notna()].copy()
    g = candidates.groupby("participant_id").reaction_time_ms
    score = (candidates.reaction_time_ms-g.transform("mean")).abs()/g.transform("std")
    kept = candidates[score<=2.5].copy()
    counts = kept.trial_type.value_counts().to_dict()
    if selected=="primary40":
        assert counts=={"Audio-Tactile":8478,"Baseline":4192}
    else:
        assert counts["Audio-Tactile"]==8916 and trials.participant_id.nunique()==42
    keys = ["participant_id","condition","phase"]
    rt = kept.pivot_table(index=keys, columns=["trial_type","soa_ms"],values="reaction_time_ms",aggfunc="mean")
    base = kept[kept.trial_type.eq("Baseline")].groupby(keys).reaction_time_ms.mean()
    raw_at = rt["Audio-Tactile"]
    nominal = rt["Baseline"]-raw_at
    pooled = raw_at.rsub(base,axis=0)
    offset_far = rt["Baseline"][800]-raw_at[300]
    offset_near = rt["Baseline"][2700]-raw_at[2200]
    values = {("pooled","mean_benefit_ms"):pooled.mean(axis=1),
              ("pooled","near_minus_far_benefit_ms"):pooled[2700]-pooled[300],
              ("nominal_matched","near_minus_far_benefit_ms"):nominal[2700]-nominal[300],
              ("offset_500_exact","near_minus_far_benefit_ms"):offset_near-offset_far,
              ("raw_AT","mean_latency_ms"):raw_at.mean(axis=1),("raw_Baseline","mean_latency_ms"):base}
    contrasts = pd.read_csv(output/"responses/paired_response_contrasts.csv").query("cohort==@selected").set_index(
        ["reference","metric","effect"])
    matches = 0
    for (reference,metric),vector in values.items():
        ce,ci,ve,vi = (vector.xs((c,p),level=("condition","phase")).sort_index().to_numpy()
                       for c,p in (("Control","Exhale"),("Control","Inhale"),("Viscereality","Exhale"),("Viscereality","Inhale")))
        effects = {"Grand mean":(ce+ci+ve+vi)/4,"Condition":(ve+vi-ce-ci)/2,"Phase":(ci+vi-ce-ve)/2,
                   "Condition × Phase":(vi-ve)-(ci-ce)}
        for effect,x in effects.items():
            row = contrasts.loc[(reference,metric,effect)]
            test = stats.ttest_1samp(x,0.)
            np.testing.assert_allclose(row[["mean","ci_low","ci_high","p"]].to_numpy(dtype=float),
                                       (x.mean(),*test.confidence_interval(),test.pvalue),atol=2e-10)
            assert row["n"]==len(x)
            matches += 1
    return dict(contrast_references=matches, retained_trial_counts=counts, observed=len(trials))


def validate_run(output):
    statuses = {}
    for stage,used in (("responses",["responses.py","regressions.py"]),("boundary",["mixed.py"]),
                       ("bayesian",["bayesian_reductions.py"]),("numerical",["shape_runs.py","mixed.py"])):
        receipt = json.loads((output/"run-manifests"/(stage+".json")).read_text(encoding="utf-8"))
        assert receipt["exit_code"]==0 and receipt["status"]=="completed",stage
        for name,value in receipt["outputs"].items():
            assert sha(output/stage/name)==value,(stage,name)
        for key in used+["common.py"]:
            path = next(p for p in receipt["source"] if p.endswith(key))
            assert sha(ROOT/path)==receipt["source"][path],(stage,key)
        for path in INPUTS:
            assert sha(path)==receipt["inputs"][path.name],(stage,path)
        statuses[stage] = len(receipt["outputs"])
    return statuses


def verify_shape(output,selected):
    boundary = output/"boundary"
    fits = pd.DataFrame(json.loads((boundary/"likelihood_fits.json").read_text(encoding="utf-8")))
    assert len(fits)==12 and fits.converged.all()
    profiles = pd.read_csv(boundary/"profile_likelihood.csv")
    fixed = profiles.status.eq("fixed_by_model")
    assert fixed.sum()==6
    zero = profiles[~fixed & np.isclose(profiles.fixed,0.)]
    assert len(zero)==12 and zero.status.eq("estimated").all()
    for _,group in profiles[~fixed].groupby(["model","quantity","effect"]):
        success = group[group.status.eq("estimated")]
        optimum = min(success.objective.min(),success.original_objective.iloc[0])
        np.testing.assert_allclose(success.twice_likelihood_loss, 2*(success.objective-optimum),atol=1e-10)
        assert (success.constraint_error<1e-5).all()
    refits = pd.read_csv(boundary/"mixed_recovery_refits.csv")
    assert len(refits)==96
    assert refits.groupby(["model","generator"]).size().sort_values().tolist()==[12]*4+[24]*2
    paired = pd.read_csv(output/"numerical/held_score_paired_contrasts.csv")
    rows = json.loads((output/"numerical/matched_held_probe_scores.json").read_text(encoding="utf-8"))
    n = 42-len(COHORTS[selected])
    assert len(rows)==120 and len(paired)==24 and all(len(r["person_mean_scores"])==n for r in rows)
    for row in paired.itertuples():
        q = pd.DataFrame(r for r in rows if r["axis"]==row.axis and r["nodes"]==row.nodes)
        a = np.asarray(list(q[q.model.eq(row.model)].sort_values("held_probe").person_mean_scores))
        b = np.asarray(list(q[q.model.eq("linear")].sort_values("held_probe").person_mean_scores))
        np.testing.assert_allclose(row.mean,(a-b).mean(),atol=1e-12)
    return dict(fitted_full=len(fits),profile_points=len(profiles),check_refits=len(refits),matched_folds=len(rows))


def verify_bayesian(output):
    folder = output/"bayesian"
    effects = pd.read_csv(folder/"bayesian_reduced_effects.csv")
    assert len(effects)==56
    w = np.array([1.,-1.,-1.,1.])
    actual = []
    for model, shared, estimated in (("log_width","sharpness_per_cm","midpoint_cm"),("midpoint","midpoint_cm","sharpness_per_cm")):
        with np.load(folder/(model+"_posterior.npz")) as arrays:
            np.testing.assert_allclose(np.diff(arrays[shared],axis=-1),0,atol=1e-10)
            assert np.all(arrays["amplitude"]>0)
            samples = arrays[estimated].mean(axis=2) @ w
            row = effects[(effects.model==model)&(effects.quantity==estimated)&(effects.term=="Condition × Phase")].iloc[0]
            np.testing.assert_allclose(row[["ci_low","posterior_median","ci_high"]].to_numpy(dtype=float),
                                       np.quantile(samples,[.025,.5,.975]),atol=1e-12)
        actual.append(model)
    return dict(reductions=actual,effects=len(effects))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cohort", choices=("primary40","provisional42"), default="provisional42")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or (FULL_OUTPUT if args.cohort=="provisional42" else OUTPUT)
    runtime = {name:version(name) for name in ("numpy","scipy","pandas","statsmodels","pymc","pytensor","nutpie","arviz","matplotlib")}
    bundle = dict(archived=archive_receipts(), response_reference=independent_primary(output,args.cohort), runtime=runtime,
                  recorded_outputs=validate_run(output), shape=verify_shape(output,args.cohort), bayesian=verify_bayesian(output))
    json_output(output,"verification.json",bundle)
    print(json.dumps(bundle,indent=2,ensure_ascii=False))


if __name__ == "__main__":
    main()
