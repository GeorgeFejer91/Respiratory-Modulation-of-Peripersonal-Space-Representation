# Native Study 5 replication completion batch

Use the [frozen specification](SPECIFICATION.md) for estimands, cohorts, numerical
budgets, eligibility, and source-dependent limits. This native batch uses the
released CSV pair. The default retains all 42 released records at the owner's
request. `--cohort primary40` runs the same analyses with the unresolved linked
pair excluded. The paired response table also retains each one-record exclusion.

From the repository root in an isolated Python 3.12 environment, install
`analysis/baseline_effects/requirements.txt`. Run each stage with the same cohort
and output path. The default destinations are ignored by Git.

```powershell
python -X utf8 -B for-ai/orchestration/pps_replication/run.py responses
python -X utf8 -B for-ai/orchestration/pps_replication/run.py boundary
python -X utf8 -B for-ai/orchestration/pps_replication/run.py numerical
python -X utf8 -B for-ai/orchestration/pps_replication/run.py bayesian
python -X utf8 -B -m unittest discover -s for-ai/orchestration/pps_replication -p 'test_*.py'
python -X utf8 -B for-ai/orchestration/pps_replication/verify.py
```

The run manifests record source, dependency, input and output hashes and retain
stage failures. Bayesian diagnostics and attempts are written separately. A
convergence flag applies to sampling and the held-probe or predictive checks
address distinct scientific requirements. The analysis does not read the private
master catalog or write results into the website or manuscript.

The living paper uses aggregate figure tables derived from the native batch.
For its exploratory distribution check, reproduce all four percentiles and six
paired differences in each cohort using
`python for-ai/orchestration/pps_replication/tail_contrast.py`.
The observed-count and equal-count estimators are defined in the script.
After running the response and numerical stages, run
`python workbook/paper_results/build_figures.py --source-dir .for-ai-local/pps-replication-full`
to regenerate the published aggregate tables and vector figures from the native
outputs. The site builds its inline figures directly from those tables.

The [Bayesian supplement](../../../results/pps_replication/BAYESIAN.md) uses the
same matched-baseline contrasts and both cohorts. From this directory, run
`bayes_response.py`, `bayes_shape.py`, `bayes_period.py` and `bayes_secondary.py`
with native Python. The last reads the checked aggregate `tail_contrast.csv`.
`bayes_registered_context.py` refits the historical raw-RT comparisons.
Run `plot_bayes_evidence.py` after `bayes_response.py` to reproduce the figure.
Each script defaults to the public aggregate output directory
`results/pps_replication/` and can be invoked from the repository root using its
full relative path.
