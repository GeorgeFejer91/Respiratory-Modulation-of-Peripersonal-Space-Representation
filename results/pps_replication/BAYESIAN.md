# Bayesian evidence for peripersonal-space effects in Study 5

Sound-paired touch was faster than touch alone. A straight line fitted across all five probes supported additional speeding along the approach. The direct near–far comparison was inconclusive. Neither Viscereality nor the scheduled breath hold showed a clear change in the near–far advantage. Participants did, however, report a more extended spatial frame after Viscereality.

## Baseline-corrected response times

The full cohort comprised 42 records from 41 recording clusters. Corrected RT is sound-paired minus tactile-only hit RT, using the same record, condition and breath hold for the baseline. Negative near-minus-far values mean faster responses at the near probe. Condition is Viscereality minus Control. Phase is the post-inhalation minus post-exhalation hold.

BF₁₀ measures how well an effect model predicts the data relative to an exactly zero effect. A value of 1 gives equal support. The reference effect model uses a two-sided normal prior centred on zero with an SD of 20 ms. The interval is a 95% credible interval for the effect under that model. The observed estimate is reported before shrinkage.

| Comparison | Observed estimate (ms) | 95% credible interval (ms) | BF₁₀ | BF₁₀ with heavier tails |
|---|---:|---:|---:|---:|
| Sound-paired minus tactile-only, across all probes | −18.8 | −25.9 to −10.3 | 6,072 | 885 |
| Near minus far, observed endpoints | −13.8 | −26.3 to +2.4 | 1.39 | 1.37 |
| Near minus far, adjusted straight line through five probes | −17.8 | −28.9 to −2.7 | 5.38 | 4.66 |
| Change in observed near–far difference with Viscereality | +5.1 | −11.8 to +20.3 | 0.47 | 0.47 |
| Change in observed near–far difference with breath hold | −2.3 | −20.6 to +17.2 | 0.49 | 0.49 |
| Condition × breath hold on the observed near–far difference | +8.5 | −13.4 to +26.1 | 0.61 | 0.62 |

The observed near advantage was 16.4 ms in Control and 11.2 ms in Viscereality. The data favoured zero modulation by only 2.13 to 1 for condition, 2.04 to 1 for phase and 1.63 to 1 for their interaction. Effects in either direction remain plausible. Collapsing over distance, the corrected phase difference was −1.9 ms (BF₁₀ = 0.25).

![Bayes factors for facilitation, the trajectory and its moderators across three prior widths. The adjusted gradient is better supported than the endpoint contrast at every width.](bayes_evidence.svg)

The direct near–far BF₁₀ ranged from 0.85 to 1.60 across prior SDs of 10, 20 and 40 ms. The adjusted gradient ranged from 3.63 to 5.38. Dropping both records associated with the shared recording gave reference BF₁₀ values of 2.0 for the endpoints and 6.3 for the gradient. The gradient draws on the three intermediate probes and assumes a straight line. Nearer probes also occurred later. Changing the tactile baseline to match nominal delay gave an endpoint difference of −2.1 ms (BF₁₀ = 0.46). Applying a 500 ms offset verified in a subset gave −18.3 ms (BF₁₀ = 4.39) over the two alignable probes, nominally 100 and 27 cm. These comparisons cannot isolate distance from elapsed time. [All scalar comparisons and sensitivities](bayes_response.csv)

## Did Viscereality or breathing change the five-probe profile?

Here BF₀₁ favours a contrast that stays constant over the five probes. The alternative allows a different contrast at every probe, with four independent components after subtracting the common level. Either model permits an overall response-speed difference.

| Contrast tested for change over probes | BF₀₁, 10 ms prior SD | BF₀₁, 20 ms | BF₀₁, 40 ms |
|---|---:|---:|---:|
| Mean corrected RT across conditions and holds | 2.35 | 20.07 | 265.87 |
| Viscereality minus Control | 7.28 | 61.19 | 802.14 |
| Post-inhalation minus post-exhalation hold | 0.65 | 3.22 | 35.17 |
| Condition × breath hold | 2.17 | 7.92 | 66.17 |
| Breath hold within Control | 1.21 | 5.22 | 53.21 |

An unconstrained profile assigns probability to abrupt and nonmonotonic changes. The straight-line alternative makes a narrower prediction, so it can gain support even when the data favour constancy over the four-component alternative. The preference for a constant condition difference persisted at all three prior widths. Evidence about phase and the interaction was sensitive to the width. [Five-probe model comparisons](bayes_shape.csv)

**Boundary position and sharpness remained unresolved.** None of the 168 individual curves met the registered fit criterion. Sigmoids showed no reliable predictive advantage over a straight line at withheld probes. The separate Bayesian sigmoid fits with either a shared width or a shared midpoint also fell short of their sampling criteria in both cohorts. Their parameter estimates cannot establish either a boundary shift or an unchanged boundary. [Native curve analyses and specifications](../../for-ai/orchestration/pps_replication/SPECIFICATION.md)

## Exploratory outcomes

**Viscereality in the first period.** Before crossover, mean corrected RT was −32.3 ms in the Viscereality-first group and −6.2 ms in the Control-first group (21 records each). The difference was −26.2 ms (95% credible interval −37.6 to −6.4, BF₁₀ = 17.86, heavier-tailed BF₁₀ = 12.77). Across both periods the paired condition difference was −6.9 ms (BF₁₀ = 0.74). The first-period groups differed by +7.3 ms in their near–far contrast (BF₁₀ = 0.69). The early condition result concerns average facilitation and uses a between-group comparison. It gives no clear evidence of a change specific to near space. [First-period estimates](bayes_period.csv) · [Analysis script](../../for-ai/orchestration/pps_replication/bayes_period.py)

**Slow responses.** After matching the number of hit trials used to estimate each percentile, the difference in sound-paired speeding at the 90th versus the 25th percentile was −7.8 ms (95% credible interval −17.4 to +2.8, BF₁₀ = 0.70). The observed-count estimate was −33.9 ms. Across all six matched percentile comparisons the reference BF₁₀ ranged from 0.16 to 2.97. Evidence for disproportionate speeding among the slowest hits depended on trial-count imbalance. [All percentile comparisons](bayes_quantiles.csv)

**Reported spatial frame.** Of 41 complete rating pairs, 22 shifted toward a more extended frame after Viscereality, 6 toward a less extended frame and 13 were tied. Under a uniform prior, the probability of an upward shift *among changers* was estimated at 0.77 (95% credible interval 0.60 to 0.90). The exact BF₁₀ for unequal odds of the two directions was 24.57, ranging from 19.22 to 25.52 across three priors. Excluding the two linked records gave BF₁₀ = 37.79. This finding concerns reported spatial experience. [Paired ordinal results](bayes_spatial_frame.csv)

## Historical raw-RT comparison

The registered questions used raw sound-paired RT and numerical stimulus onset asynchrony (SOA). We refitted the original nested random-intercept models by maximum likelihood. Adding the condition × phase × SOA term improved twice the log likelihood by only 0.024. Adding phase × SOA within Control improved it by 0.624. A retrospective Bayesian information criterion (BIC) approximation favoured omitting those terms by 93.3 to 1 and 49.0 to 1 when the penalty used the number of trials. Substituting the number of recordings in the penalty gave 6.33 to 1 and 4.69 to 1. This second penalty is a sensitivity check on the repeated-trial design. Both calculations reuse the original likelihood, which gives the linked records separate random intercepts. Excluding both gave similar results. The registered Cauchy width of 0.707 does not determine all the priors needed for a mixed-model Bayes factor. [Raw-RT model comparisons](bayes_registered_context.csv) · [Refit script](../../for-ai/orchestration/pps_replication/bayes_registered_context.py)

## How the evidence was calculated

These are retrospective native analyses. For a scalar estimate with recording-cluster standard error SE, the sampling approximation is normal with mean equal to the true contrast and variance SE². Integrating a zero-centred normal prior of variance τ² gives a normal predictive distribution with variance SE² + τ² under the effect model. The two predictive densities evaluated at the observed estimate give BF₁₀. We chose the three prior widths for sensitivity analysis. At the reference width, 95% of prior effects lie within approximately ±39 ms. The heavier-tailed sensitivity uses a Student *t* likelihood with the same scale and one fewer degree of freedom than recording clusters. Posterior intervals in the table use the normal likelihood. [Approximate Bayes factor method](https://doi.org/10.1002/gepi.20359)

For the five-probe tests we used the full recording-cluster covariance matrix of four orthonormal contrasts. A component SD of τ gives a prior SD of √2 τ for a difference between two probes. The full-cohort analysis treats the estimated covariance as fixed. In the independent 40-record sensitivity we also integrated covariance uncertainty. At τ = 20 ms this gave BF₀₁ values of 47.39 for condition, 4.32 for breath hold and 6.67 for their interaction. The rating model uses symmetric Beta priors with shape 0.5, 1 or 2 and conditions on the observed number of changers. The overlapping RT comparisons reuse observations, so their Bayes factors should be read individually.

The scalar RT estimates were checked against the archived frequentist contrasts. Numerical integration verified the scalar Bayes factors and posterior summaries. Independent recalculations checked the five-probe results after rotating the contrast basis, the quantile results and the paired ordinal counts. Reproduction scripts are available for the [response contrasts](../../for-ai/orchestration/pps_replication/bayes_response.py), [probe profiles](../../for-ai/orchestration/pps_replication/bayes_shape.py), [secondary outcomes](../../for-ai/orchestration/pps_replication/bayes_secondary.py) and [figure](../../for-ai/orchestration/pps_replication/plot_bayes_evidence.py).
