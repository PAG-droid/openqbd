# Tutorial: model your first product in 30 minutes

This tutorial builds a small QbD model step by step, running the checker after each
step so you can see what it catches and how to fix it. The product is **synthetic**:
an invented protein subunit vaccine with an aluminium adjuvant. Nothing in it describes
a real vaccine, and no value is a real specification.

The finished model is in [`examples/tutorial-subunit/`](../examples/tutorial-subunit/).
Every output below is what the checker actually prints.

**You need:** OpenQbD installed (see [Try it](../README.md#try-it)) and a text editor.
Create an empty folder, for example `my-vaccine/`, and work in it.

**The chain you will build:**

```
QTPP  ->  quality attributes  ->  process + risk  ->  studies  ->  control strategy
```

---

## Step 1: the product, its targets and its quality attributes

Start with three files. **`product.yaml`** says what the product is and which scoring
scheme you use. Because you are building the model in stages, it also declares which
parts do not exist yet:

```yaml
# SYNTHETIC tutorial product. Nothing here describes a real vaccine.
id: tutorial-subunit
name: Tutorial protein subunit vaccine (synthetic)
modality: protein-subunit
stage: early-development
scoring_scheme: illustrative-impact-x-uncertainty
data_class: synthetic
not_yet_modelled: [process, risk, studies, control_strategy]
```

**`qtpp.yaml`** holds the quality target product profile: what the vaccine must achieve.
Every element carries a rationale and a source. In a real model the source is a paper, a
guideline or your own development report; here it is marked synthetic. The `&synthetic`
anchor lets later entries reuse the same source with `*synthetic`.

```yaml
- id: QTPP-01
  element: Immunogenicity
  target: Induces neutralising antibodies against the target antigen
  rationale: The clinical purpose of the vaccine.
  sources: &synthetic
    - {type: synthetic, ref: "Tutorial example, not real product data"}

- id: QTPP-02
  element: Safety
  target: Acceptable reactogenicity profile
  rationale: Required for any prophylactic vaccine.
  sources: *synthetic

- id: QTPP-03
  element: Dosage form
  target: Aluminium-adjuvanted suspension for intramuscular injection
  rationale: Chosen for illustration.
  sources: *synthetic
```

**`cqas.yaml`** lists the quality attributes, each linked to the QTPP elements it serves
and scored under your scheme. This first version contains **two deliberate mistakes**.
See whether you can spot them before running the checker.

```yaml
- id: CQA-01
  attribute: Antigen content
  category: potency
  linked_qtpp: [QTPP-01]
  scores: {impact: 5, uncertainty: 3}
  rationale: Too little antigen may not protect; illustrative scores.
  sources: &synthetic
    - {type: synthetic, ref: "Tutorial example, not real product data"}

- id: CQA-02
  attribute: Antigen adsorption to aluminium
  category: structure-function
  linked_qtpp: [QTPP-01, QTPP-3]
  scores: {impact: 4, uncertainty: 3}
  rationale: Adsorption is thought to support the adjuvant effect; illustrative scores.
  sources: *synthetic

- id: CQA-03
  attribute: Host cell protein
  category: impurity
  linked_qtpp: [QTPP-02]
  scores: {impact: 3, uncertainty: 2}
  rationale: Process impurity expected to be well cleared; illustrative scores.
```

Run the checker:

```
$ openqbd check my-vaccine
INFO  QBD001 product.yaml tutorial-subunit: skipped: 'control_strategy' is declared not yet modelled
INFO  QBD002 product.yaml tutorial-subunit: skipped: 'studies' is declared not yet modelled
WARN  QBD004 cqas.yaml CQA-03: rationale given with no source
INFO  QBD005 product.yaml tutorial-subunit: skipped: 'risk' is declared not yet modelled
ERROR QBD007 cqas.yaml CQA-02: linked_qtpp refers to unknown QTPP element 'QTPP-3'
1 error(s), 1 warning(s), 3 rule(s) skipped (model declared incomplete)
```

Reading it:

- **QBD007 (error):** `QTPP-3` is a typo for `QTPP-03`. A link to something that does not
  exist breaks the chain, so it is an error.
- **QBD004 (warning):** CQA-03 has a rationale but no source. An unsourced rationale is an
  opinion; the checker asks you to back it.
- **INFO lines:** rules that need parts you declared as not yet modelled are skipped, and
  the checker says so rather than reporting false gaps.

## Step 2: fix the two mistakes

Change `QTPP-3` to `QTPP-03` in CQA-02, and add `sources: *synthetic` to CQA-03.

```
$ openqbd check my-vaccine
INFO  QBD001 product.yaml tutorial-subunit: skipped: 'control_strategy' is declared not yet modelled
INFO  QBD002 product.yaml tutorial-subunit: skipped: 'studies' is declared not yet modelled
INFO  QBD005 product.yaml tutorial-subunit: skipped: 'risk' is declared not yet modelled
0 error(s), 0 warning(s), 3 rule(s) skipped (model declared incomplete)
```

**What the scores mean.** The illustrative scheme multiplies impact × uncertainty and
calls a score of 12 or more *critical*:

| Attribute | Impact × uncertainty | Criticality |
|---|---|---|
| CQA-01 Antigen content | 5 × 3 = 15 | critical |
| CQA-02 Antigen adsorption | 4 × 3 = 12 | critical |
| CQA-03 Host cell protein | 3 × 2 = 6 | non-critical |

You never type the criticality yourself: the scheme derives it, so the call is always
traceable to the scores. (You *can* override it, but rule QBD008 then requires a stated
reason.) The illustrative scheme's thresholds are placeholders; for real work, use a
scheme from your own quality system.

## Step 3: the process and the risk assessment

Add **`process.yaml`** with one unit operation and its parameters:

```yaml
unit_operations:
  - id: UO-01
    name: Adsorption to aluminium hydroxide
    parameters:
      - {id: PP-01-01, name: Adsorption pH, classification: CPP}
      - {id: PP-01-02, name: Mixing time, classification: non-critical}
```

Add **`risk.yaml`**, linking the parameter to the attribute it threatens, with FMEA scores
(severity × occurrence × detection):

```yaml
- id: RL-01
  factor: PP-01-01
  cqa: CQA-02
  method: fmea
  scores: {severity: 8, occurrence: 4, detection: 4}
  rationale: Adsorption depends on pH relative to the antigen's isoelectric point; illustrative scores.
  evidence: []
  sources: &synthetic
    - {type: synthetic, ref: "Tutorial example, not real product data"}
```

In `product.yaml`, shorten the declaration to `not_yet_modelled: [control_strategy]`:
the process, the risk and the studies are now in scope, even though you have no study yet.

```
$ openqbd check my-vaccine
INFO  QBD001 product.yaml tutorial-subunit: skipped: 'control_strategy' is declared not yet modelled
WARN  QBD002 risk.yaml RL-01: PP-01-01 -> CQA-02 is ranked high with no supporting study
0 error(s), 1 warning(s), 1 rule(s) skipped (model declared incomplete)
```

**QBD002 (warning):** 8 × 4 × 4 = 128, which the scheme ranks *high*. A high risk that rests
on no study is a judgement nobody has tested. Notice also what did *not* fire: rule QBD005
checks that every CPP appears in the risk assessment, and PP-01-01 does.

## Step 4: the study that supports the risk call

Add **`studies.yaml`**:

```yaml
- id: ST-01
  type: doe
  design: full factorial, pH x mixing time (illustrative)
  factors: [PP-01-01, PP-01-02]
  responses: [CQA-02]
  outcome: Illustrative only; no results are recorded for a synthetic product.
  sources:
    - {type: synthetic, ref: "Tutorial example, not real product data"}
```

and point the risk link at it: in `risk.yaml`, change `evidence: []` to `evidence: [ST-01]`.

```
$ openqbd check my-vaccine
INFO  QBD001 product.yaml tutorial-subunit: skipped: 'control_strategy' is declared not yet modelled
0 error(s), 0 warning(s), 1 rule(s) skipped (model declared incomplete)
```

## Step 5: the control strategy

Delete the `not_yet_modelled` line from `product.yaml`: you are now claiming the model is
complete. Run the checker *before* writing the control strategy:

```
$ openqbd check my-vaccine
ERROR QBD001 cqas.yaml CQA-01: 'Antigen content' is critical but no control element covers it
ERROR QBD001 cqas.yaml CQA-02: 'Antigen adsorption to aluminium' is critical but no control element covers it
2 error(s), 0 warning(s)
```

This is the checker's central question: **is every critical attribute controlled?** Add
**`control_strategy.yaml`**:

```yaml
- id: CS-01
  type: release-specification
  controls_cqas: [CQA-01]
  description: Antigen content tested at drug product release.
  rationale: Critical attribute with a direct analytical measure; illustrative.
  sources: &synthetic
    - {type: synthetic, ref: "Tutorial example, not real product data"}

- id: CS-02
  type: parameter-control
  controls_cqas: [CQA-02]
  controls_factors: [PP-01-01]
  description: Adsorption pH held within its proven acceptable range.
  rationale: The high-ranked risk to adsorption; illustrative.
  sources: *synthetic

- id: CS-03
  type: in-process-control
  controls_cqas: [CQA-02]
  description: Percent adsorption measured after formulation.
  rationale: Confirms the parameter control worked; illustrative.
  sources: *synthetic
```

```
$ openqbd check my-vaccine
0 error(s), 0 warning(s)
```

CQA-03 needs no control element: it is non-critical. A control that reports results with no
acceptance criterion would use `type: characterization`; the checker accepts it but warns, because
reporting is not controlling.

## Step 6: see the chain

```
$ openqbd trace my-vaccine
```

prints a [Mermaid](https://mermaid.js.org/) diagram. Paste it into any Markdown file on
GitHub, or into the Mermaid live editor, to see the chain from QTPP to control:

```mermaid
flowchart LR
  subgraph QTPP["QTPP"]
    QTPP_01["QTPP-01: Immunogenicity"]
    QTPP_02["QTPP-02: Safety"]
    QTPP_03["QTPP-03: Dosage form"]
  end
  subgraph CQAs["CQAs"]
    CQA_01["CQA-01: Antigen content"]
    CQA_02["CQA-02: Antigen adsorption to aluminium"]
    CQA_03["CQA-03: Host cell protein"]
  end
  subgraph Factors["Process inputs"]
    PP_01_01["PP-01-01: Adsorption pH"]
  end
  subgraph Controls["Control strategy"]
    CS_01["CS-01: release-specification"]
    CS_02["CS-02: parameter-control"]
    CS_03["CS-03: in-process-control"]
  end
  QTPP_01 --> CQA_01
  QTPP_01 --> CQA_02
  QTPP_03 --> CQA_02
  QTPP_02 --> CQA_03
  PP_01_01 -- high --> CQA_02
  CS_01 -.controls.-> CQA_01
  CS_02 -.controls.-> CQA_02
  CS_02 -.controls.-> PP_01_01
  CS_03 -.controls.-> CQA_02
```

## Where next

- **A real-scale example:** [`examples/a-vax/`](../examples/a-vax/) encodes the public A-VAX
  case study. There, the checker finds three gaps in the published control strategy.
- **The full format:** [`docs/model-format.md`](model-format.md) lists every field and rule.
- **Your own product:** model it in a **private** repository. This public repository holds
  only public and synthetic content (see [CONTRIBUTING.md](../CONTRIBUTING.md)).
- **Contribute:** issues labelled `good first issue`, or one quality attribute for a
  platform template.
