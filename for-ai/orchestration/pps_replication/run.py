"""Run the frozen native Study 5 replication batch from the repository root."""

import argparse
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
import platform
import sys
import traceback

from threadpoolctl import threadpool_limits

from common import FULL_OUTPUT, INPUTS, OUTPUT, ROOT, SOURCE, cohort, json_output, load_trials, sha


def responses(dataset, destination, selected):
    import responses as response
    import regressions

    frame, roster, people, trials, kept, quality, counts, omitted = dataset
    primary = cohort(frame, selected, omitted)
    response.audit(primary, roster, counts, quality, destination)
    response.reproduce(people, trials, kept, omitted, destination, selected)
    values = response.response_effects(frame, omitted, destination, selected)
    response.distributional(primary, destination)
    response.binomial_effects(primary, destination)
    regressions.run(primary, destination)
    response.period_effects(values, primary, destination)
    response.equivalence_and_precision(values, primary.groupby("person").cluster.first(), destination)
    response.questionnaire_links(values, roster, destination)


def boundary(dataset, destination, selected):
    from shape_runs import run

    frame, _, _, _, _, _, _, omitted = dataset
    run(cohort(frame[frame.kept], selected, omitted), destination)


def bayesian(dataset, destination, selected):
    from bayesian_reductions import run

    run(dataset, destination, selected)


def numerical(dataset, destination, selected):
    from shape_runs import numerical_followup

    frame, _, _, _, _, _, _, omitted = dataset
    numerical_followup(cohort(frame[frame.kept], selected, omitted), destination)


def execute(stage, output, selected):
    destination = output/stage
    packages = ["numpy", "scipy", "pandas", "statsmodels", "threadpoolctl"]
    if stage=="bayesian":
        packages.extend(["arviz", "pymc", "pytensor", "nutpie"])
    manifest = dict(stage=stage, cohort=selected, start_utc=datetime.now(timezone.utc).isoformat(),
                    command=sys.argv, python=platform.python_version(), platform=platform.platform(),
                    source={str(p.relative_to(ROOT)): sha(p) for p in SOURCE.iterdir()
                            if p.suffix in (".py", ".md", ".txt")}, inputs={p.name:sha(p) for p in INPUTS},
                    dependencies={p:version(p) for p in packages},
                    status="running")
    manifests = output/"run-manifests"
    name = stage+".json"
    json_output(manifests, name, manifest)
    try:
        with threadpool_limits(limits=1):
            {"responses": responses, "boundary": boundary, "bayesian": bayesian, "numerical": numerical}[stage](
                load_trials(), destination, selected)
    except Exception:
        manifest.update(status="failed", exit_code=1, error=traceback.format_exc())
        raise
    else:
        manifest.update(status="completed", exit_code=0)
    finally:
        manifest["end_utc"] = datetime.now(timezone.utc).isoformat()
        manifest["outputs"] = {p.name:sha(p) for p in sorted(destination.glob("*")) if p.is_file()}
        json_output(manifests, name, manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("responses","boundary","bayesian","numerical"))
    parser.add_argument("--cohort", choices=("primary40","provisional42"), default="provisional42")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    destination = args.output or (FULL_OUTPUT if args.cohort=="provisional42" else OUTPUT)
    execute(args.stage, destination, args.cohort)
    print(f"Completed {args.stage} ({args.cohort}): {destination/args.stage}")


if __name__ == "__main__":
    main()
