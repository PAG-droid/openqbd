# OpenQbD model format — draft v0.1

A product model is a folder of YAML files. Every element has a stable `id`.
Links are made by id, so the gap checker can walk the chain.
Every judgement carries a `rationale` and `sources`. A judgement with neither is
reported by the checker, never silently accepted.

```
my-product/
  product.yaml           # identity, modality, development stage, scoring scheme
  qtpp.yaml              # QTPP elements
  cqas.yaml              # quality attributes and their criticality
  process.yaml           # unit operations, parameters, material attributes
  risk.yaml              # links from process inputs to CQAs, with scores
  studies.yaml           # studies (DoE, OFAT, prior knowledge, literature)
  control_strategy.yaml  # control elements, each tied to one or more CQAs
  lifecycle.yaml         # established conditions and planned post-approval changes (ICH Q12)  [v0.2]
  residual_risk.yaml     # what risk remains once all controls apply, and elective decisions  [v0.2]
```

> **Design note (from the 2016 Roche/Genentech QbD series foreword, Kelley,
> doi:10.1080/19420862.2016.1232218):** the multi-company A-Mab case study "lacked
> a self-consistent formalism". OpenQbD must not repeat that as contributions
> grow: many templates are fine, but each model uses exactly one scoring scheme
> and one vocabulary, enforced by the checker. The same series also treats
> post-approval lifecycle management, an overarching assessment of "elective
> decisions" and residual risk as first-class QbD elements, hence the two v0.2
> files above.

> **Design note (from Acharya, Pincus, Gressard & Borman, GSK, "Digitalization of
> QbD Risk Assessments", BioPharm International Quality and Regulatory Sourcebook,
> March 2024, pp. 12–18):**
> - Analytical QbD runs as a parallel chain: analytical target profile (ATP) →
>   analytical procedure → critical analytical procedure parameters (ICH Q14),
>   feeding the same control strategy. Planned as `analytical.yaml` [v0.2].
> - Control strategies differ by regulatory region, and ICH Q12 established
>   conditions may differ too. `control_strategy.yaml` and `lifecycle.yaml` need an
>   optional `regions:` qualifier [v0.2].
> - Their "digital product profile" (a master definition of product, process
>   recipe, parameters, attributes and key controls) is what `product.yaml` plus
>   `process.yaml` represent here.
> - Align field names where practical with FDA's Knowledge-aided Assessment and
>   Structured Application (KASA) initiative (Yu et al., Int. J. Pharm. X, 2019,
>   doi:10.1016/j.ijpx.2019.100010), so models can map to structured regulatory
>   submissions later. To be researched before v0.1 is frozen.

## product.yaml

```yaml
id: avax-example
name: A-VAX conjugate vaccine (public case study)
modality: glycoconjugate          # controlled list, see docs/modalities.md
stage: late-development           # early-development | late-development | commercial
scoring_scheme: impact-x-uncertainty   # a file in schemes/
data_class: public-case-study     # public-case-study | synthetic  (anything else is refused)
not_yet_modelled: [control_strategy]  # optional: parts deliberately not modelled yet;
                                      # rules needing them are skipped and reported as skipped
lifecycle: [late-stage, final]    # optional: lifecycle stages in order; names are free text
                                  # (distinct from `stage`, which says where the product is today)
```

## Lifecycle stages

Criticality and controls change as knowledge accumulates: an attribute can be critical at
triage and end with no release specification once data show it does not need one. A model
records this explicitly rather than overwriting the earlier call:

- **`lifecycle`** in `product.yaml` declares the stages, in order.
- **`reclassified`** on an attribute changes its criticality from a stage onwards, with a
  reason and a source. The scores keep their original stage; a reclassification without a
  reason is itself a finding (QBD013).
- **`stage`** on a control element limits it to one stage; without it, the element applies at
  every stage.
- The checker evaluates **one stage at a time**: the last declared, or `openqbd check --stage <name>`.
  At that stage an attribute's criticality is its latest reclassification at or before the stage,
  else its stated or derived criticality, and only controls applying at that stage count.

```yaml
- id: CQA-08
  attribute: VLP structure
  scores: {impact: 8, uncertainty: 5}        # as triaged
  reclassified:
    - stage: final
      criticality: less-critical             # must be a criticality in the scheme
      reason: "No Release Spec (VLP Assembly)"
      sources: [{type: case-study, ref: A-VAX 2012, locator: "Figure 3-2, p. 48"}]
```

Without a `lifecycle`, a model behaves exactly as before: one state, every rule run once.

## Site variants (tech transfer)

When a process moves to another site, the receiving team and its regulator need to see what
changed, why, and whether the control strategy still holds. A **variant** records this without
copying the model: its own folder holds one `variant.yaml`, which names a base model and lists
the receiving site's changes.

```yaml
id: VAR-01
name: A-VAX transfer to a regional manufacturer (fictional)
base: ../a-vax                       # base model folder, relative to this file
site: Regional Biologics (fictional)
data_class: synthetic                # checked by QBD010 on the variant model
changes:
  - id: CH-05
    category: operating-range        # scale | equipment | supplier | operating-range |
                                     # test-method | specification | facility | other
    target: PP-11                    # action defaults to modify
    set: {normal_operating_range: "30 min (+/- 20 min) post glycerol depletion"}
    reason: Glycerol depletion is detected offline at the receiving site.
    evidence: []                     # study ids showing comparability (ICH Q5E)
    sources: [{type: synthetic, ref: Fictional scenario}]
  - id: CH-06
    category: test-method
    action: remove
    target: CS-15
    reason: Protein assay not yet transferred.
    sources: [...]
  - id: CH-03
    category: supplier
    action: add
    section: studies                 # or qtpp, cqas, risk, control_strategy,
    element: {id: ST-T1, ...}        # parameters / materials (with unit_operation)
    reason: ...
```

- A change can **modify** fields of an element, **add** an element, or **remove** one. It
  cannot rename an element. An unknown target, a duplicate id or a field the format does not
  define stops the load, with the change id in the message.
- `openqbd compare <variant-folder>` checks the base and the variant at the same lifecycle stage
  (`--stage` to choose), lists the changes with each field's value before and after, and shows
  the findings that are **new** in the variant, those **resolved** by it, and a count of those
  unchanged. Every rule re-runs on the variant, so a change's effect on the control strategy is
  a concrete list rather than a judgement. It exits 1 when the variant adds an error.
- `openqbd check` and `openqbd trace` accept a variant folder and work on the changed model.
- Rule QBD014 reviews the changes themselves: each needs a reason and a source, and a change
  that touches what keeps a critical attribute under control (a CPP, a CMA, a control element
  covering a critical attribute or the factors it controls, or a critical attribute itself)
  should cite comparability evidence.

A variant is a separate layer, not a lifecycle stage: either model can be checked at any
declared stage. ICH Q12 established conditions and post-approval change management protocols
are not modelled yet.

## qtpp.yaml

```yaml
- id: QTPP-01
  element: Route of administration
  target: Intramuscular injection
  rationale: ...
  sources: [ ... ]
```

## cqas.yaml

```yaml
- id: CQA-07
  attribute: Free polysaccharide
  category: purity                # identity | potency | purity | impurity | safety | quantity |
                                  # structure-function | stability | other
  group: "Purity (desorbed Ps-VLP)"   # optional: the source's own heading, verbatim
  test_method: Reducing CGE           # optional
  linked_cqas: []                     # optional: for intermediate attributes, the CQA(s) they feed;
                                      # an attribute must link to a QTPP element or another CQA
  linked_qtpp: [QTPP-03, QTPP-05]
  scores: {impact: 16, uncertainty: 5}   # keys defined by the scoring scheme
  criticality: critical           # derived from scores by the scheme; may be overridden only with rationale
  reclassified: []                # optional: [{stage, criticality, reason, sources}], see Lifecycle stages
  rationale: ...
  sources: [ ... ]
```

## process.yaml

```yaml
unit_operations:
  - id: UO-05
    name: Conjugation
    parameters:
      - id: PP-05-02
        name: Reaction pH
        step: Conjugation reaction  # optional: process step within the unit operation
        classification: CPP       # CPP | KPP | non-critical | unclassified
        note: ...                 # optional; sources: [...] optional
        normal_operating_range: ...
        proven_acceptable_range: ...
    materials:
      - id: MA-05-01
        name: Activated polysaccharide, degree of activation
        classification: CMA
```

## risk.yaml

```yaml
- id: RL-031
  factor: PP-05-02                # a parameter or material id
  cqa: CQA-07                     # a modelled attribute, and/or
  effect: ...                     # a failure effect in words (FMEA rows often target these)
  cause: ...                      # optional FMEA columns
  current_controls: ...
  recommended_actions: ...
  method: fmea                    # fmea | matrix | ishikawa-derived | other
  scores: {severity: 8, occurrence: 4, detection: 3}
  rank: high                      # derived by the scheme
  rationale: ...
  evidence: [ST-012]              # study ids; empty is allowed but checked
  sources: [ ... ]
```

## studies.yaml

```yaml
- id: ST-012
  type: doe                       # doe | ofat | prior-knowledge | literature | platform-data
  design: central composite
  factors: [PP-05-02, PP-05-03]
  responses: [CQA-07]
  outcome: ...
  results_file: null              # results imported from an external tool, never recomputed here
  sources: [ ... ]
```

## control_strategy.yaml

```yaml
- id: CS-019
  type: release-specification     # release-specification | in-process-control | parameter-control |
                                  # raw-material-specification | procedural | process-validation | stability |
                                  # characterization (results reported, no acceptance criterion)
  controls_cqas: [CQA-07]
  controls_factors: []
  description: ...
  acceptance_criterion: ...
  rationale: ...
  stage: final                    # optional: the lifecycle stage this element belongs to (default: all)
  sources: [ ... ]
```

## Sources

`sources` entries are objects: `{type: doi|url|guideline|case-study, ref: ..., locator: "section or page"}`.
A guideline reference uses the ICH code, for example `{type: guideline, ref: ICH Q9(R1), locator: "Annex I"}`.

## Scoring schemes

Criticality and risk scoring differ between organisations. Schemes are pluggable
files under `schemes/`, each stating its scales, thresholds and its own source.
The model names the scheme it uses. The checker never mixes schemes within one
model.

## Gap checker rules (initial set)

| Rule | Reports |
|---|---|
| QBD001 | A CQA classed critical with no control strategy element (error), or covered only by `characterization` elements (warn) |
| QBD002 | A high-ranked risk link with no study in `evidence` |
| QBD003 | A criticality or risk score with no rationale |
| QBD004 | A rationale with no source |
| QBD005 | A CPP not referenced by any risk link |
| QBD006 | A CQA not linked to any QTPP element |
| QBD007 | A dangling id (a link to an element that does not exist) |
| QBD008 | A criticality override that contradicts the scheme with no stated reason |
| QBD009 | A study that names no factor or no response |
| QBD010 | `data_class` missing or not one of the allowed values |
| QBD011 | A score missing, not on the scheme's scale, or not defined by the scheme |
| QBD012 | A part declared `not_yet_modelled` actually has content |
| QBD013 | Lifecycle integrity: a reclassification with no reason (error) or no source (warn), to a criticality the scheme does not define, or at a stage not in `lifecycle`; a control element at an undeclared stage; a stage listed twice |
| QBD014 | Variant changes (`variant.yaml` only): a change with no reason (error) or no source (warn); evidence naming an unknown study (error); a change to a CPP, a CMA, a control of a critical attribute or a critical attribute with no comparability evidence (warn) |
| QBD000 | The model's scoring scheme cannot be found or is invalid (scheme-based rules are then skipped) |

Severities: `error`, `warn`, and `info` (a rule skipped because the model declares the part it
needs as not yet modelled: QBD001 needs `control_strategy`, QBD002 `studies`, QBD005 `risk`).

Implemented in `src/openqbd/checks.py`; each rule has a test in `tests/test_checks.py`.
Bundled schemes:
- `schemes/a-vax-2012.yaml`: **verified** against A-VAX (2012), with page references.
- `schemes/illustrative-impact-x-uncertainty.yaml`: placeholder scales for the synthetic
  example and tests, explicitly **not** A-Mab's, A-VAX's or any company's.

Each rule has a severity (`error` / `warn`). Rules live in one module, each with
its own test, so contributors can add rules independently.
