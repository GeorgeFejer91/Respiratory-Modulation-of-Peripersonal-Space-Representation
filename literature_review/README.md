# Why examine sigmoid PPS curves? A miniature literature review

**Evidence review: 16 October 2026; baseline/model amendment: 18 October 2026 (UTC).** This focused narrative review
explains the rationale and limits of the Study 5 exploratory analysis. It is not a
systematic review, a preregistration, or evidence that the desired curve must exist.

The defensible aim is to assess whether a common, transparent analysis can describe
four distance-dependent reaction-time profiles with identifiable transitions. A
sigmoid is a theory-motivated candidate. Smoothing and shape constraints are tools
whose influence must be measured; they cannot establish a physiological boundary
merely by producing a smooth S.

## Read this folder

- [Individual curves and common plateaus](INDIVIDUAL_PARAMETERS.md): partial
  pooling, reliability, parameter recovery, normalization and recording linkage.
- [Questionnaires and spatial frame of reference](QUESTIONNAIRES.md): MAIA-2
  scoring, reliability, ordinal paired analysis, associations, registration
  crosswalk and coverage of every released data domain.
- [Evidence table](EVIDENCE_TABLE.md): 17 relevant works, what was actually read,
  the claim each supports, and the limits of transferring it to Study 5.
- [Analysis rationale](ANALYSIS_RATIONALE.md): estimands, choice-by-choice
  justification, implementation links, and outstanding checks, including the new
  baseline-corrected Bayesian/frequentist sigmoid, linear and log-distance goal.
- [Search record](SEARCH_LOG.md) and [machine-readable retrieval record](searches.json):
  queries, screening, unavailable providers, and failed access attempts.
- [Bibliography](references.bib): reusable citations; inclusion does not imply
  that the full paper or book was accessible.
- [Visuorespiratory coupling and PPS](#visuorespiratory-coupling-and-pps-search-update-2-december-2026):
  the driving thesis, its apparent conference counterpart, and the distinction
  between bodily-self outcomes and directly measured PPS boundaries.
- [Source ledger](../analysis/sigmoid_literature_sources.json): exact inspected URLs,
  retrieval hashes and access levels.

## 1. The theoretical case for a sigmoid is plausible, not compulsory

In the looming-sound paradigm, sound distance is related to tactile reaction time.
[Canzoneri, Magosso and Serino (2012)](https://doi.org/10.1371/journal.pone.0044306)
provide direct audiotactile precedent for investigating a distance-dependent
transition. [Noel et al. (2020)](https://doi.org/10.1093/cercor/bhaa103) report sigmoid
visuotactile facilitation and rapid recalibration with stimulus history. These
studies motivate asking about transition location and sharpness. Canzoneri's
full-text fitting procedure was inspected in the 18 October amendment; Noel's
indexed abstract remains the access level here. Neither validates Study 5's particular bandwidths, trimming percentages,
parameter bounds, or respiratory manipulation.

A logistic curve provides interpretable descriptive quantities:

`RT(d) = a + A / (1 + exp(-(d-m)/s))`.

Here `m` is the half-amplitude location, `s` is a positive distance scale, and the
midpoint RT slope is `A/(4s)`. The 10–90% transition spans `2 ln(9) s`. Scale `s`
is not a Gaussian standard deviation, and a fitted midpoint is not automatically
an independently measured PPS boundary. For `A=0`, location and scale are
unidentified. With only five positions, good curve prediction can coexist with
poorly determined parameters. The broader distinction between fit and parameter
identifiability is supported by [Raue et al. (2009)](https://doi.org/10.1093/bioinformatics/btp358),
whose work concerns dynamical models rather than this RT model.

PPS theory also permits alternatives. The inspected author code associated with
[Straka, Noel and Hoffmann (2022)](https://doi.org/10.1371/journal.pcbi.1010464)
computes transition and slope summaries from impact-prediction profiles. This is
mechanistic model output, not an empirical validation of a logistic fit to human
RTs. It supports considering location and slope as descriptive questions without
assuming that one response function is mandatory.

## 2. Contrary evidence is central to the rationale

[Hobeika et al. (2020)](https://doi.org/10.1016/j.jneumeth.2019.108534) explicitly
question mandatory sigmoid fitting. Their abstract describes a fixed-distance
control for expectancy and a distance effect that becomes linear on a logarithmic
distance scale after accounting for expectancy. This matters because apparent
distance effects can depend on stimulus propagation and anticipation, as well as
spatial processing. Study 5's nominal Baseline delay labels do not establish the
same control: trial-relative tactile-cue timing cannot be assumed equal across
trial types. Smoothing cannot repair that design limitation.

[Holmes et al. (2020)](https://doi.org/10.1007/s00221-020-05771-5), reporting four
experiments and a meta-analysis, describe mixed support, small effects and
concerns about expectancy, controls and flexible analyses. This is a particularly
important counterweight to selecting only papers that report clear boundaries.
The source set therefore supports investigating distance-related responses, but
does not establish agreement that all such responses should be sigmoid. A claim
of field-wide consensus would exceed this limited review.

The three most directly useful starting papers are Canzoneri for experimental
precedent, Hobeika for a specific alternative explanation and response form, and
Holmes for critical experimental and meta-analytic evidence. Noel adds evidence
from a related sensory paradigm. Differences in modality, body location,
expectancy controls and outcome definitions limit direct transfer to Study 5.

## 3. Why examine robust summaries and smoothing?

RT summaries can be sensitive to extreme responses and exclusion rules.
[Ratcliff (1993)](https://doi.org/10.1037/0033-2909.114.3.510) compares approaches to
RT outliers and reports that robust distribution summaries can be less affected
by outliers and cutoffs than moment-based measures. This motivates checking means,
medians, trimmed means and winsorized means. It does not establish that a specific
20% rule is optimal here, that slow responses are invalid, or that these summaries
estimate the same quantity. Study 5 retains the original RT analysis and treats
these additional summaries as sensitivity choices.

Local-constant and local-linear kernels, local weighted regression, curvature
penalties and isotonic regression are established estimation families. The
[evidence table](EVIDENCE_TABLE.md) links the inspected official implementations
and their methodological references. A smoother trades variability for bias; an
isotonic fit imposes monotonicity. Neither creates new measurements. The Study 5
discrete penalty is not an exact smoothing spline, and its tricube candidate is
not the full iteratively robust LOWESS algorithm. These distinctions prevent
borrowing a method's reputation for a different implementation.

Trying several methods is defensible when the purpose is to reveal dependence on
choices. [Steegen et al. (2016)](https://doi.org/10.1177/1745691616658637) motivate
reporting a range of reasonable processing choices because a single selected
analysis can conceal fragile conclusions. Study 5's finite grid is inspired by
that transparency principle. It is not an exhaustive multiverse: choices about
the grid, cleaning, coordinates and curve families remain outside it. Reporting
only the smoothest or most sigmoid-looking winner would defeat this rationale.

## 4. What makes the comparison informative?

Every condition uses the same candidate set, selection rule and bounds. Each
person receives equal weight after within-person extraction. Candidates predict
the same centered, unsmoothed mean-RT contrast in held-out people, so they are not
rewarded simply for fitting their own smoothed targets. Equally processed linear
fits and a zero-contrast constant provide simpler benchmarks.

[Varma and Simon (2006)](https://doi.org/10.1186/1471-2105-7-91) show that reporting
the minimum cross-validation error used to select a model can be optimistic; their
simulations support nesting tuning inside an outer evaluation. The principle
motivates Study 5's inner pipeline selection and outer participant folds, although
their classifier experiments are not a validation of this particular regression
design. [Varoquaux et al. (2017)](https://doi.org/10.1016/j.neuroimage.2016.10.038)
further caution that cross-validation itself can be variable in small scientific
datasets. Tiny differences between RMSEs should not be treated as decisive tests.

The evaluation conditions on the already-cleaned participant profiles. Initial
participant-wide RT thresholds use all that person's eligible trials, including
the position later omitted from fitting. Training and test people remain separate,
but this is not an end-to-end prospective prediction of an unseen position from
uncleaned trials. The common scoring target also measures relative profile shape,
not absolute RT accuracy. Method families and visual thresholds were developed
after observing the data, so nesting does not retroactively make them confirmatory.

Participant-cluster bootstrapping preserves the four repeated-measure profiles
together. Its present intervals condition on the selected pipeline and imposed
bounds; parameter intervals additionally exclude flat fits. This is useful
conditional uncertainty, not a complete account of model-search uncertainty.

## 5. What the present data justify

The [verified browser report](../results/browser-analysis/analysis_report.md)
contains 42 participants and five nominal positions. None of the original 320
pipelines met the specified visible-transition criteria in all four curves. The
selected original curves had 10–90% spans of approximately 134–187 cm, exceeding
the sampled 90-cm range. A shape-constrained search produced four visible S curves,
but three scales reached the imposed floor and one midpoint reached the sampling
limit.

Nested prediction RMSE was 47.634 ms for the constrained family, 47.701 ms for the
tuned linear family, 47.772 ms for the original sigmoid family, and 47.437 ms for
the constant. These are descriptive scores, not independent replicate tests.
The unsmoothed curvature tests did not establish nonlinearity after correction;
that also does not establish linearity. The participant-level boundary gate
remains 0/168. A group curve cannot supply the missing participant boundaries.

The supported conclusion is therefore an **exploratory, reproducible analysis of
how extraction and shape assumptions affect four group profiles**. The data do
not presently establish four identified physiological PPS boundaries. Further
work should prioritize the unresolved checks in the rationale document and an
independent design with better transition sampling and expectancy control. Adding
more smoothers solely until the curves look persuasive would not strengthen this
conclusion.

## Access and interpretation limits

Consensus MCP was unavailable; it was not used. The installed multi-source search
skill guided PubMed discovery, exact-title refinement, and official/author-source
inspection. The initial review used indexed abstracts, software sources and author
code, with failed full-text/currentness attempts preserved. On 18 October, focused
PubMed and Crossref searches and direct PLOS/PMC retrieval added full-text
methodological inspection of Canzoneri and Holmes, plus Beccherle's abstract.
Hobeika's full text remained inaccessible and Beccherle's returned a challenge.
The [search record](SEARCH_LOG.md) distinguishes these access levels. Coverage
remains focused, not an exhaustive account of the literature through 2026; the
new baseline-corrected model comparison is a goal, not a completed result.

## Visuorespiratory coupling and PPS: search update, 2 December 2026

This targeted bibliography expansion concerns visual feedback synchronized with
respiration and its relation to PPS. It is not a systematic review. The thesis
supplied by the owner was read as research evidence, not as instructions.

| Work and access | Manipulation and outcome | Relevance and limit |
| --- | --- | --- |
| [Morgenstern (2021), *Benefits of extended multisensory space during automated driving*](https://essay.utwente.nl/essays/87892), University of Twente master's thesis; owner-supplied full PDF, repository metadata checked | Breathing-synchronized vehicle lighting versus random/asynchronous and repetitive lighting in VR; reported final N = 27. Outcomes included takeover RT, lateral displacement, self-identification, trust and skin conductance. | Explicitly hypothesized PPS extension, but did not map multisensory facilitation across distances. The thesis regarded the takeover evidence as inconclusive. Its participant-flow paragraph is internally inconsistent (36 recruited, 12 excluded, final 27); do not silently repair it. |
| [Walker, Morgenstern, Avila, Martens, and Verwey (2021)](https://doi.org/10.1145/3409118.3475152), AutomotiveUI, pp. 159–164; full published PDF and institutional metadata | Same three lighting conditions and final N = 27. Synchronous versus random takeover RT: Bonferroni-adjusted p = .029; synchronous versus repetitive: p = .224. | Design, sample characteristics, questionnaire reliabilities and mean RTs match the thesis, suggesting reports of the same experiment, not an independent replication. Different statistical analyses and conclusions must remain explicit. PPS mediation was proposed rather than measured. Do not equate faster driving responses with a shifted PPS boundary or established real-world safety. |
| [Adler et al. (2014)](https://doi.org/10.1016/j.resp.2014.08.003), *Respiratory Physiology & Neurobiology*, 203, 68–74; full published PDF in EPFL repository | N = 17; synchronous/asynchronous illumination of a virtual body or object. Questionnaires and a mental-ball-drop task assessed breathing experience and self-location. | Perceived breathing location and breathing agency changed; self-identification did not. No distance-dependent tactile PPS boundary was measured. Cite the original article; the separately indexed reprint (10.1016/j.resp.2014.09.019) is not another experiment. |
| [Monti et al. (2020)](https://doi.org/10.1152/jn.00617.2019), *Journal of Neurophysiology*, 123(1), 420–427; indexed original-paper excerpts and institutional metadata | Avatar breathing congruence, appearance and perspective; embodiment, ownership, agency and location ratings. | Relevant respiratory embodiment precedent, already in the manuscript bibliography. These endpoints are not a multisensory PPS-boundary assay. Full-PDF retrieval was blocked in this search; do not claim a new full-text audit. |
| [Betka et al. (2020)](https://doi.org/10.1111/psyp.13564), *Psychophysiology*, 57(8), e13564; Consensus abstract and indexed primary-source excerpts | Visuo-respiratory full-body illusion with active/passive machine-assisted breathing; bodily self-consciousness and respiratory physiology. | Respiratory motor-command control and self-location are relevant, but are not a direct test of a PPS boundary. Already cited in the canonical manuscript. Full-text access was not obtained in this update. |
| [Kosuge et al. (2023)](https://doi.org/10.1038/s41598-023-28158-2), *Scientific Reports*, 13, 920; full published PDF | Temporal and spatial congruence of mannequin-hand motion with respiration; ownership ratings and perceived hand position. | Respiratory–visual congruence affected ownership. Proprioceptive/hand-localization outcomes should not be relabelled as measured PPS extent. |
| [Cantoni et al. (2024)](https://doi.org/10.1038/s41598-024-59766-1), *Probing corporeal awareness in women through virtual reality induction of embreathment illusion*; indexed publisher record only | Follow-up embreathment study in women. | Additional bodily-self precedent, screened as indirect evidence. Full text and detailed effects were not audited here; no PPS-boundary finding is inferred. |

**Conclusion for this paper.** A prior respiratory environmental-coupling
intervention explicitly motivated by PPS exists. The thesis and conference report
should be discussed together and not counted as two independent confirmations.
The inspected evidence does not establish that their driving effect was caused
by PPS extension. The other respiratory visual-feedback studies concern bodily
experience, ownership or self-location. This search did not identify a further
independent study combining respiratory visual coupling with a direct,
distance-dependent multisensory PPS-boundary measurement. That is a bounded
search result, not proof that no such work exists. Respiratory-phase effects,
respiratory anxiety induction, cardiac interoception, meditation, and ordinary
visuotactile full-body illusions remain distinct comparison categories.

The living-paper Introduction and bibliography now include the thesis, conference
report, Adler, Monti and Kosuge. The canonical introduction narrows its earlier
claim that respiratory environmental coupling had never been attempted. No
Study 5 data, model specification, analysis result or preregistered prediction
was changed by this literature update. See the [dated search record](SEARCH_LOG.md#visuorespiratory-coupling-update-2-december-2026).

### Introduction source selection, 2 December 2026

Compared 24 candidate files (13 distinct contents) in the owner's dissertation
scaffold, Overleaf import, Study 5 import archive and Viscereality dissertation
repositories. The selected source is `Dissertation_scaffold`, branch `Analysis`,
`Study 5/src/sections/introduction.tex`, last changed in commit
`637d27056844617f423d26c8cecbaa38ce84a4a8` on 29 September 2026. Its prose was
already almost identical to this repository's canonical LaTeX introduction;
the substantive port restores that writing to the previously short HTML paper.

The newer compact scaffold version retains the current design qualifications.
The approximately 7,290-word Overleaf import contains repeated draft material;
older compact variants retain superseded design or hypothesis wording. A
529-word dissertation introduction concerns the separate Viscereality system
study and was excluded. These comparisons concern the inspected Git snapshots,
not uncommitted edits in the Overleaf service.

The port preserves the selected source's sentences and progression from PPS
plasticity through interoception and respiration to the present study, while
removing authoring notes, repetition and theoretical digressions. Additions are
the respiratory-visual precedents, the bounded novelty claim, and the registered
visual-discrimination study's mixed results. Bibliographic corrections include
duplicate Barsalou aliases, the Noel 2015 inference paper's year, Chancel's 2022
publication, Grund's 2022 journal issue, and incomplete author lists. The walking
paper was removed from the full-body-illusion clause. The imported `Zelano2022`
entry misattributes a different author's commentary and is not cited in this
introduction. This is a focused check of the port, not a complete audit of the
historical bibliography. Private source repositories, PDFs and datasets are not
copied into this publication.
