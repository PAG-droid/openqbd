# OpenQbD: Quality by Design as code

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25642188.svg)](https://doi.org/10.5281/zenodo.25642188)

> **Status: early draft (v0.1 format).** Expect breaking changes until v1.

OpenQbD is an open tool for building, checking and sharing the Quality by Design
(QbD) reasoning chain for biological products, starting with vaccines:

```
QTPP  ->  CQAs  ->  risk assessment  ->  studies  ->  design space  ->  control strategy
          (what       (which process        (what we      (where it        (how each CQA
          matters)    inputs affect them)   tested)       is safe to run)  stays in range)
```

Today this chain lives in spreadsheets, risk tables in Word, and slide decks. The
links break quietly: a CQA with no control, a high-risk parameter that was never
studied, a criticality score with no rationale. OpenQbD keeps the chain in plain,
version-controlled text files and checks it.

## Why an open data model

Commercial QbD risk platforms exist (for example ValGenesis iRISK). What does not
exist is an open, shared data model for the QbD chain. Practitioners using those
platforms name "the initial establishment of a common data standard and data model
across different technical stakeholder groups and digital platforms" as a key
challenge (Acharya, Pincus, Gressard & Borman, *BioPharm International* Quality and
Regulatory Sourcebook, March 2024). OpenQbD's core contribution is that open model,
with a reference checker and worked examples, designed to sit alongside commercial
platforms rather than replace them.

## What it does

1. **An open model format.** Each QbD element and link is written in YAML, with
   a rationale and a source. The [format specification](docs/model-format.md) is
   the core of the project.
2. **A gap checker.** It reads a model and reports breaks in the chain, for
   example a CQA with no control element, a high-risk link with no supporting
   study, or a criticality call with no justification.
3. **Views.** A traceability map from QTPP to control (Mermaid) and a one-page
   Markdown report. Planned: risk matrices and a draft outline of the pharmaceutical
   development section (CTD 3.2.P.2 / 3.2.S.2.6) generated from the model.
4. **Platform templates** (planned, built through contributions). Each is a
   starter library of CQAs, typical parameters and cited criticality rationale
   for a modality: mRNA-LNP, glycoconjugate, protein subunit plus adjuvant, viral
   vector, live-attenuated.

## Try it

Requires Python 3.11 or later.

```sh
git clone https://github.com/PAG-droid/openqbd.git
cd openqbd
pip install -e ".[dev]"

openqbd check examples/synthetic-conjugate   # a clean model: 0 errors
openqbd check examples/a-vax                 # finds 3 real gaps in the published case study
openqbd trace examples/a-vax                 # Mermaid traceability map
openqbd report examples/a-vax > a-vax.md     # one-page Markdown report for non-YAML readers
pytest
```

`openqbd check` exits 1 when it finds errors, which is expected for the A-VAX example; see
[examples/a-vax/README.md](examples/a-vax/README.md) for what it finds and why.

**New to it?** The [tutorial](docs/tutorial.md) builds a small synthetic vaccine model step by
step in about 30 minutes, showing what the checker catches at each step.

## Worked example: A-VAX

The first worked example reproduces **A-VAX: Applying Quality by Design to
Vaccines** (CMC-Vaccines Working Group, 2012), a public case study of a
polysaccharide-protein conjugate vaccine. It proves the format can carry a real
case and gives contributors something concrete to learn from. A-VAX is a public
document.

## What OpenQbD is not

- **Not a statistics or design-of-experiments package.** Study results are
  imported from existing tools rather than recomputed here.
- **Not a regulatory authority.** Criticality calls in templates are cited
  expert opinion, not regulatory endorsement. Every model is a structured draft
  for qualified experts to review, never a dossier ready to file.
- **Not a GxP-validated system.** Do not use it as the record of a GMP
  decision. Validation, if ever wanted, is the adopter's responsibility.
- **Not a place for real product data.** This repository holds only public case
  studies and synthetic examples. Keep your own product models private.

## Who it is for

- Process and analytical development scientists who want their QbD reasoning in
  one traceable place.
- Vaccine manufacturers, especially in low- and middle-income countries, who
  want structured QbD without licensing commercial software.
- Regulators and reviewers who want to read a control strategy as a chain.
- Educators teaching QbD and regulatory science.

## Contributing

Contributions of domain knowledge are as welcome as code. A good first
contribution is to add one CQA to a platform template, with its rationale and a
citation. See [CONTRIBUTING.md](CONTRIBUTING.md) and the issues labelled
`good first issue`.

## Citing OpenQbD

Cite the software with its Zenodo DOI,
[10.5281/zenodo.25642188](https://doi.org/10.5281/zenodo.25642188). That DOI always points
to the latest version; each release also has its own DOI on Zenodo. GitHub's "Cite this
repository" button gives the same reference from [CITATION.cff](CITATION.cff).

## Licence

Code is licensed under [Apache-2.0](LICENSE). Template and example content
(CQA libraries, rationales, worked examples) is licensed under
[CC-BY-4.0](LICENSE-CONTENT), so contributors of domain knowledge are credited.

## Grounding

The model follows the ICH quality guidelines: Q8(R2) pharmaceutical development,
Q9(R1) quality risk management, Q10 pharmaceutical quality system, Q11
development and manufacture of drug substances, Q12 lifecycle management and
Q14 analytical procedure development.
