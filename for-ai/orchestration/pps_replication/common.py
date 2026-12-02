"""Shared definitions for the finite Study 5 replication batch."""

import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "workbook"))
sys.path.insert(0, str(ROOT / "analysis/baseline_effects"))

from baseline_effects import CELL_NAMES, COHORTS, DISTANCES, EFFECTS, W
from paper_analysis import CONDITIONS, PHASES, SOAS, clean
from preparation import FILES, load_pair

SOURCE = Path(__file__).resolve().parent
OUTPUT = ROOT / ".for-ai-local/pps-replication-run"
FULL_OUTPUT = ROOT / ".for-ai-local/pps-replication-full"
INPUTS = [ROOT / "data/raw" / name for name in FILES]
SEED = 20261202
EFFECT_WEIGHTS = {"Grand mean": np.full(4, .25), **dict(zip(EFFECTS, W))}
CELL_WEIGHTS = dict(zip(CELL_NAMES, np.eye(4)))
KEYS = ["person", "cell"]


def load_trials():
    people, trials = load_pair(*[path.read_bytes() for path in INPUTS])
    kept, quality, counts = clean(people, trials)
    if counts["participants_excluded_catch"]:
        excluded = {row["participant_id"] for row in quality if row["excluded_catch"]}
    else:
        excluded = set()
    frame = pd.DataFrame(trials).rename(columns={"participant_id": "person", "reaction_time_ms": "rt"})
    frame["cluster"] = frame.person.replace({"P011":"linked_recording","P033":"linked_recording"})
    for column in ("trial_index", "part_number", "block_number", "soa_ms", "rt"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame["cell"] = (frame.condition.map(dict(zip(CONDITIONS, (0, 2))))
                     + frame.phase.map(dict(zip(PHASES, (0, 1)))))
    frame["probe"] = frame.soa_ms.map(dict(zip(SOAS, range(5))))
    frame["family"] = frame.trial_type.replace({"Audio-Tactile": "AT"})
    frame["kept"] = frame.trial_id.isin({row["trial_id"] for row in kept})
    frame["hit"] = frame.outcome.eq("hit")
    frame["missing_hit_rt"] = frame.hit & frame.rt.isna()
    frame["false_alarm"] = frame.outcome.eq("false_alarm")
    roster = pd.DataFrame(people).rename(columns={"participant_id": "person"}).set_index("person")
    frame["time"] = (frame.trial_index - 1) / (frame.person.map(roster.planned_trials.astype(int)) - 1) - .5
    frame["sequence"] = (frame.person.map(roster.condition_order).eq("Viscereality-Control").astype(float) - .5)
    frame["period"] = frame.part_number - 1.5
    frame["observed_block"] = frame.part_number.sub(1).mul(6).add(frame.block_number)
    frame = frame.sort_values(["person", "trial_index"])
    group = frame.groupby(["person", "observed_block"], sort=False)
    frame["previous_family"] = group.family.shift().fillna("block_start")
    frame["previous_response"] = group.response_given.shift().fillna("block_start")
    return frame, roster, people, trials, kept, quality, counts, excluded


def cohort(frame, label, quality_excluded=()):
    return frame.loc[~frame.person.isin(set(COHORTS[label]) | set(quality_excluded))]


def cell_array(values):
    return values.unstack("cell").reindex(columns=range(4)).sort_index()


def probe_array(values):
    return values.unstack("probe").reindex(columns=range(5)).sort_index()


def paired_summary(values, rng=None, resamples=4999):
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    if len(values) < 3:
        return {"n": len(values), "status": "insufficient_complete_people"}
    n = len(values)
    mean, sd = float(values.mean()), float(values.std(ddof=1))
    se = sd / np.sqrt(n)
    half = stats.t.ppf(.975, n - 1) * se
    p = float(2 * stats.t.sf(abs(mean / se), n - 1)) if se else float(mean == 0)
    result = dict(n=n, mean=mean, sd=sd, se=se, ci_low=mean-half, ci_high=mean+half, p=p, status="estimated")
    if rng is not None:
        boot = values[rng.integers(n, size=(resamples, n))].mean(axis=1)
        result.update(zip(("bootstrap_low", "bootstrap_high"), np.quantile(boot, [.025, .975])))
    return result


def paired_rows(values, *, cells=False, rng=None, **labels):
    weights = EFFECT_WEIGHTS | CELL_WEIGHTS if cells else EFFECT_WEIGHTS
    return [dict(**labels, effect=effect, **paired_summary(values.to_numpy() @ weight, rng))
            for effect, weight in weights.items()]


def contrast_bounds(lower, upper, weights):
    weights = np.asarray(weights)
    return (np.where(weights >= 0, lower, upper) @ weights,
            np.where(weights >= 0, upper, lower) @ weights)


def json_output(directory, name, data):
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / name
    destination.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def csv_output(directory, name, data):
    directory.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(data).to_csv(directory / name, index=False, encoding="utf-8-sig", lineterminator="\n")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
