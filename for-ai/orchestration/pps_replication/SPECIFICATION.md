# Remaining Study 5 replication analyses

Frozen on 2026-12-02 before inspecting new effect estimates. The requested
execution covers distinct tests that address the existing replication review and
the unfinished scientific questions in `ANALYSIS_ROADMAP.md`. The tests use the
released dataset and canonical cleaning. They extend an already analyzed dataset
and are exploratory. Use participants as independent units. Use the four existing
linkage cohorts where specified. Keep raw and corrected signs explicit. The
registered analyses and native reference reports retain their original definitions.

## Response, measurement, and nuisance analyses

| ID | Analysis fixed before execution | Target and limits |
| --- | --- | --- |
| R01 | Audit all observed trial opportunities, by four cells, trial family, five nominal labels where available, chronological block, intervention period/order and noise type. Reconcile planned, observed, hit, timed-hit, trimmed and retained rows. Recompute the established SOA ANOVA, registered raw models and phase contrasts on the canonical primary cohort. | Detect measurement or reporting discrepancies and reproduce anchors. No new exclusions. |
| R02 | Form each participant's four equal-probe means and near-minus-far contrasts in baseline-minus-AT benefit units. Show each cell, marginal intercept, factorial and simple contrasts. Run all four linkage cohorts with the pooled reference, same nominal labels and the documented 500 ms offset at the two exact matches. Report bootstrap and paired-t intervals with 4,999 fixed whole-person draws. | A marginal trajectory effect, within-cell reproducibility, or heterogeneity. The offset is observed in an unmapped subset and is a sensitivity. Comparing two matched endpoints does not estimate a curve. |
| R03 | Reuse the R02 pooled contrast for conditional hit RT quantiles .25, .50, .75 and .90, in ms, averaging separate probe quantiles equally. Contrast AT and Baseline quantiles, with Baseline pooled within each person-cell. Also fit new log-RT joint regressions in R05. | Changes in the conditional RT distribution. Five-probe quantiles are noisy. Quantile differences are between distributions, not by-trial individual causal effects. |
| R04 | Estimate factorial effects for hit rate, unknown hit RT rate, catch false alarms, and pooled operational d′ and criterion (half-count adjustment, common catch reference per person-cell). For each tactile family, include hit proportions and the two missing-latency endpoints for recorded adverse responses at 400, 600, and 800 ms, with a sign-aware contrast identified set. Fit logit independence GEE with cluster-robust variance for target hits, with separate trial-family and AT-only probe formulations. | Detect speed–accuracy patterns and assess missingness. No catch distance and no validated common censoring deadline. Summarize misses/false alarms on the recorded outcome scale. |
| R05 | Compare seven declared trial-level models using cluster inference with participants as clusters and one unit of total weight per participant × cell × family. Use signed C/P effect coding. The joint AT/Baseline models include a C × P × trial family surface with a five-level AT term and Baseline nuisance probe terms, sequence by phase, intervention period by phase, and a common linear trial-index trend. Sensitivities use (1) quadratic time, (2) log positive RT, (3) AT-only registered-axis standardized numeric SOA with time covariates, (4) AT-only preceding trial family, preceding response, noise and global time, (5) AT-only log-distance slope with time covariates, and (6) trial-level corrected registered-axis linear distance with time covariates and joint reference recovered from the comparable AT/Baseline model. Standardize predictions at equal probe and period weights and balanced sequences. For phase heterogeneity by sequence and first-period-only treatment use separate participant summaries. | Estimate whether period, scheduling, noise or distributional assumptions change the response contrasts. A two-period crossover cannot separately identify effect modification by sequence and differential carryover. Noise labels differ by family and do not establish matched sound. Test model rank and residual diagnostics, retain any failure. [CONSORT crossover extension](https://www.bmj.com/content/366/bmj.l4378.long) |
| R06 | Report the smallest symmetric bound encompassing each paired 90% interval and TOST for illustrative ±5, 10, 15, and 20 ms bounds on pooled R02 grand and factorial mean/endpoint terms. Resample centered participant contrasts at the observed roster to check finite-sample power/coverage at imposed 0, 5, 10 and 20 ms shifts, 2,000 replicates. | Quantify which response effects the design could constrain. These bounds are a scale sensitivity, with no established smallest meaningful physiological effect. [Lakens (2017)](https://doi.org/10.1177/1948550617697177) |
| R07 | Run cross-sectional associations of the two exploratory response-level C × P contrasts (overall benefit and endpoint) with eight baseline MAIA-2 scores and paired coded spatial-frame change. Use pairwise complete Spearman rho and 4,999 participant bootstrap draws. | Describe convergence on the response scale. Existing boundary-proxy associations and paired ordinal ratings remain the reference. No mediated or causal claims. |

The seven terms use the existing contrast weight matrix and the grand marginal
uses equal weights. Report complete-case denominators per estimate. Existing
estimates were published with unadjusted p values and the same convention applies
here. Intervals are pointwise unless labeled otherwise. Show the complete family
and use joint interpretation rather than selecting favorable specifications.

## Full-cohort amendment

After the owner requested the full cohort, use all 42 released records for the
main analyses and keep the original 40-independent-record run as a linkage
sensitivity. Keep alternate one-record exclusions in R02. P011 and P033 share
the same behavioral recording with reversed intervention labels and unresolved
provenance. For trial regressions, treat them as one dependence cluster. For the
main R02 paired means, additionally report a cluster sandwich and whole-cluster
resampling with the same equal-record estimand. Frequentist nonlinear likelihood
and Bayesian model intervals are conditional on provisional separate records.
Account for the linkage when contrasting these results with the 40-record runs.
Apply the identical fitting settings to the two cohorts. The full-cohort request
supersedes the requested last-30 sensitivity for this run.

## Boundary and nonlinear mixed effects

| ID | Analysis fixed before execution | Target and limits |
| --- | --- | --- |
| B01 | Verify and reconcile archived signed/raw, robust, time-adjusted, prior-constrained, width-sharing, location-sharing, midpoint-profile, ordinal, threshold, knot, adjacent and distributional analyses and their held-probe/recovery checks. | Distinguish a missing method from an existing method with weak identification. Preserve failed diagnostics. |
| B02 | Fit a frequentist Gaussian nonlinear mixed likelihood with a participant-shared normal random midpoint. Use actual AT and Baseline observations. Within each participant, estimate the common linear trial-index slope from within design-bin variation. Apply an orthogonal correction for that slope to AT and Baseline bin means and carry its uncertainty as a within-person covariance. Marginalize baseline level by fitting the vector of AT bin means minus its pooled matched Baseline mean, with shared Baseline covariance; integrate signed Gaussian cell amplitudes and offsets. Profile three models with four cell midpoint and common width, common midpoint and four cell widths, or both varying. Use an AT noise scale and a Baseline noise scale estimated from each person's within-bin residuals, a common midpoint dispersion, and both nominal axes. Use Gaussian quadrature, optimize with bounded multi-start likelihood, compare constant/linear/log-distance and shape references on the same held AT probes. Check fits at wider bounds and denser quadrature. | Frequentist counterpart to the saved finite-lattice raw-log analysis, with actual Baseline uncertainty and linear session-time adjustment. Assess every factorial effect in cm or normalized sharpness, with explicit support at limits or invalid numerical fits. |
| B03 | Compute profile-likelihood support by fixing each midpoint or normalized sharpness factorial contrast and re-optimizing nuisance parameters in the corresponding restricted model. Use whole-person resampling of the same likelihood for stability and a parametric fixed-seed recovery check under flat and known-transition generators. Report held-probe prediction as the shape gate. Calibrate no universal χ² reference for the nonregular flat-versus-transition comparison. | Distinguish an interval conditional on a sigmoid from evidence that the data resolve a transition. A flat generator has no true midpoint. Report precision and budget for each check. |
| B04 | Refit the two reductions of the original joint linear session-time Bayesian model, sharing either width or midpoint across all four cells of each person while allowing between-person variation. Retain the original likelihood, positive-amplitude prior and proper broad priors for the unshared parameter. Use canonical RT cleaning in this new comparator and state the archived additional local trim separately. | Close the time-adjusted shared-parameter comparison. The signed likelihood in B02 is a complementary check of forced direction. |
| B05 | Numerical follow-up added after observing nearly tied aggregate B02 scores. Repeat every held-probe fit using 21 quadrature nodes and export per-person paired held log-density contrasts against the linear reference. Compare the 11- and 21-node results, and report fold and participant variability. | Check whether any predictive advantage survives integration resolution and paired sampling uncertainty. This follow-up is exploratory and does not change model-selection criteria. |

For B02, express physical distance as the proportion of its sampled span.
Baseline means are weighted by their actual retained counts. Covariance includes
the raw AT mean variances, pooled Baseline mean variance, and the rank-one
contribution from uncertainty about a person's common secular slope. Discard a held
AT bin entirely when estimating nuisance time/noise terms for predictive folds.
Widths range from .04 to 1.5 of the spatial span. Locations range from −.8 to 1.8;
expanded bounds are −1.5 to 2.5. Midpoint SD ranges from 0 to .55. Use 11 Gauss–Hermite
nodes and 21 for verification. Signed amplitude is free around a fitted population
mean with common Gaussian dispersion, and the offset has its own mean and dispersion.
A separate person-level bootstrap preserves the four cells. For B03, budget 24
participant resamples and 12 simulations per generator. For the known transition use
midpoint `.45`, width `.16`, amplitude `80 ms`, and midpoint SD `.15`, with a `10 cm`
condition shift. Under flat, set both mean amplitude and its dispersion to zero.
These are stability and recovery checks at nominated signals, with finite-seed error.
Use the ordinary 95% χ²(1) loss cutoff only to describe *conditional* shape support.
Retain an open interval where that cutoff is not crossed within the tested domain.
Trace primary-axis profile grids at 17 equally spaced values across the feasible
factorial contrast range and include zero and the fitted value. Trace the active
factorial contrast for each of the three effects in both reduced fits and each
of the six effects in the full fit. Use the same likelihood for all grid values,
keep convergence and constraint checks, and report supported grid bounds without
interpolating across failed or disconnected values. Run resampling and recovery
on the full primary-axis model and the corresponding varying-midpoint reduction.
[Nonlinear mixed-effects reference](https://pubmed.ncbi.nlm.nih.gov/2242409/)

B04 reuses the archived session-time likelihood without changing its code or
outputs. Retain the original population and between-person intercept priors for
the shared parameter and fix its three factorial coefficients to zero at both
levels. Verify equality across four cells. Run four chains with 1,000 tune and
1,200 draws at target .99. If the full stochastic-parameter gate fails, perform
one extension to 1,800 tune and 2,000 draws. Keep attempts, posterior means and
95% equal-tail intervals, all main/simple effects, and the 600-draw mean-profile
posterior predictive check. Compare the paired withheld-probe tests in B02 and
the archived full Bayesian benchmark on their own likelihood scales. A zero
under shared geometry is a model restriction. The convergence gate is zero
divergences, rank \(\hat R \le 1.01\), and bulk/tail ESS at least 400 for every
sampled free coefficient and the estimated participant and population contrasts.

## Data-dependent gates

| ID | Genuinely missing information |
| --- | --- |
| X01 | Independent physical or perceived distance versus foreperiod, loudness/contact expectancy, approach versus recession, static/flat control, body-site or direction outcomes. The released single trajectory does not supply these contrasts. |
| X02 | Verified public-record linkage for the two ambiguous records, the acquisition versions and the 15 calibrated sessions. No arbitrary relabeling or imputation of record identity or nominal timing as measured timing. |
| X03 | Actual respiratory physiology and display compliance need trial-linked belt phase, lung-volume, cue, and display logs. Scheduled post-inhalation/exhalation holds are the available exposure. A yoked visual control is needed to isolate synchrony. |
| X04 | The last-30 refit requires the verified cohort list or collection order. Public participant IDs are arbitrary. |
| X05 | Distance-specific false alarms and signal-detection parameters, a censored time-to-response model with missing events, exact behavioral anticipation times, and neural/clinical outcomes require observations absent from the release. |
| X06 | Browser port, live-paper promotion and manuscript revision are separate from the requested native analysis run. |
