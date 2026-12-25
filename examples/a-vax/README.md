# Worked example: A-VAX (QTPP, CQAs, upstream polysaccharide FMEA, control strategy)

**Source:** *A-VAX: Applying Quality by Design to Vaccines*, CMC-Vaccines Working Group
(GSK, MedImmune, Merck, Pfizer, Sanofi Pasteur; facilitated by PricewaterhouseCoopers),
Version 1.0, May 2012. The working group "requested that this document be placed in the
public domain by PDA" (front matter). A copy is hosted by
[DCVMN](https://dcvmn.org/wp-content/uploads/2015/11/a-vax-applying-qbd-to-vaccines_2012.pdf).

A-VAX is a **fictional** pentavalent polysaccharide–VLP conjugate vaccine against a fictional
disease. The case study itself warns that it "does not represent new regulatory policy, nor does
it define a new 'Gold' standard" and that its examples should not become regulatory
expectations (section 1.5, p. 16). The same applies to this model.

Page numbers below are the document's own ("Page N of 381").

## What part 1 covers

| File | Content | Source |
|---|---|---|
| `qtpp.yaml` | QTPP-01–10: the ten rows of the QTPP | Table 2-4, pp. 31–32 |
| | QTPP-11–12: efficacy and safety primary endpoints | Table 2-1 (TPP), p. 28 |
| `cqas.yaml` | 19 quality attributes, test methods, impact and uncertainty scores | Table 2-10 (triage round 2), p. 40 |
| `../../schemes/a-vax-2012.yaml` | Severity = impact × uncertainty; FMEA RPN = S × O × D | Tables 2-5–2-7, pp. 34–37; Tables 4-9, 4-10, pp. 101–102 |

### Part 2: upstream polysaccharide (section 4)

| File | Content | Source |
|---|---|---|
| `cqas.yaml` | CQA-20 number of Ps repeat units, CQA-21 percentage lysis (unscored intermediate attributes, linked to the final CQAs they feed) | section 4.4.1, p. 89 |
| `process.yaml` | The unit of operation A-VAX chose for QbD analysis, "Production Fermentation/Inactivation": 15 parameters with steps and typical ranges | section 4.3.2, p. 85; Table 4-11, p. 103 |
| `risk.yaml` | The FMEA: 15 rows with effect, cause, controls, actions and S × O × D scores, verbatim | Table 4-11, p. 103 |
| `studies.yaml` | Central composite DOE, OFAT ranging, RM 2 lot-to-lot screen | sections 4.4–4.7, pp. 88–101 |

Classification: 3 CPPs (RM 2 addition, inactivation criterion, incubation temperature as a
"well-controlled CPP"), RM 1 and phenol concentration not CPPs, the rest "Not a CPP" by RPN
(Table 4-10). Process-effect rows (growth failure, contamination and similar) target their
stated failure effect; only the three rows A-VAX itself ties to a quality attribute link to one.

### Part 3: control strategy (section 3)

| File | Content | Source |
|---|---|---|
| `control_strategy.yaml` | 23 control elements: release specifications, one stability limit, one in-process test, parameter and raw-material controls, and one report-only characterization test | Tables 3-3–3-6, pp. 50–52; Tables 3-8–3-15, pp. 62–73; Input Materials Control, p. 74; Annex 1, pp. 75–77 |

Acceptance criteria are copied as printed. Where a table shows only a tick, the criterion
says "registered (tick) with no limit printed". Where two tables disagree, both values are
kept with their own sources (observations 7 and 8).

Not modelled: host cell proteins and host cell DNA. Both are registered at the PS and VLP
stages (Table 3-12) and targeted for removal once process validation shows clearance
(Tables 3-4 and 3-15). Neither is among the 19 attributes A-VAX scored in Table 2-10, and
this example does not add attributes A-VAX did not score. Drug-product attributes that
appear only in section 3 (pH, appearance, moisture, reconstitution time, particle size, zeta
potential, identity, sterility, general safety) are left out for the same reason.

## Transcribed vs editorial

**Transcribed:** QTPP targets, attribute names, A-VAX's grouping headings (`group`), test
methods and every score. Criticality is not typed in; the verified scheme derives it.

**Editorial (OpenQbD choices, open to challenge):**
- `category` maps A-VAX's headings to the OpenQbD vocabulary.
- Each attribute links to both QTPP-11 (efficacy) and QTPP-12 (safety). A-VAX scores impact on
  safety and efficacy jointly (Table 2-5) and does not map attributes to individual QTPP rows.
- `stage: late-development`, because A-VAX "has successfully completed a Phase 2 clinical trial" (p. 27).
- Section 2 gives scores without a per-attribute rationale. The `rationale` fields say so
  instead of inventing one, except where A-VAX gives a reason elsewhere (CQA-11, -13, -18, cited).
- Mapping section 3 controls to section 2 attributes. A-VAX's two vocabularies don't line
  up one to one. The mappings that involve judgement are labelled in each element's
  rationale:
  - CS-02 links type 5 rate nephelometry to CQA-02, which is scored as the murine assay.
  - CS-05 covers both complexes/aggregates rows (CQA-05 purity and CQA-06 impurity).
  - CS-20 treats "PS-VLP binding" (Table 3-10) as the adsorption attribute CQA-18.
  - CS-21 maps "RM #2" to the RM 2 addition parameter PP-04.
- Control elements whose CPPs belong to steps not yet in `process.yaml` (extraction,
  conjugation, formulation) describe those parameters in text and list no `controls_factors`.

## What the checker shows

`openqbd check examples/a-vax` derives **18 of 19 attributes as critical** (severity ≥ 25) and
peptidoglycan level as **borderline** (8 × 3 = 24). That matches A-VAX's own bands: 24 sits in the
"borderline (10-24)" band that "require[s] further evaluation and discussion".

With the control strategy in place, every rule runs. Judged against the Round 2 scores alone
(the `late-stage` stage below), the checker reports **two errors and one warning**. All three
are real features of the source, not transcription faults:

| Finding | Attribute | Why |
|---|---|---|
| QBD001 error | CQA-08 VLP structure (cryo-TEM), severity 40 | No test for it appears in Tables 3-11–3-14. Figure 3-2 (p. 48) shows "No Release Spec (VLP Assembly)" as a less-critical QA in the final control strategy, but A-VAX never re-scores the attribute. |
| QBD001 error | CQA-09 Ps/VLP/adjuvant ratio, severity 40 | Appears only in Table 3-15, "Tests Targeted for Removal" ("Validated to use stability"), not in the registered tests. |
| QBD001 warning | CQA-10 VLP linear and conformational epitopes, severity 40 | Covered only by Table 3-14, "Additional Release Tests for characterization, Not Registered": results are reported with no acceptance criterion. |

So OpenQbD makes visible what the document leaves implicit: attributes were reclassified
over the lifecycle (Figure 3-2) without new scores.

**With lifecycle stages (issue #7).** The model now declares `lifecycle: [late-stage, final]`
and records the two reclassifications Figure 3-2 states, VLP structure (read as "VLP Assembly";
editorial) and adsorption, each with its reason and source. The checker evaluates one stage at
a time:

| Stage | Findings |
|---|---|
| `final` (default) | CQA-09 error, CQA-10 warning. VLP structure is reclassified with its reason, so it is no longer reported. |
| `late-stage` (`--stage late-stage`) | CQA-08, CQA-09 errors, CQA-10 warning: the three findings above. |

CQA-09 stays at both stages, and rightly so: A-VAX targets the test for removal but never says
why the attribute stops being critical. The control strategy elements carry no `stage`, so they
apply at both stages; A-VAX's earlier, interim control strategies are not modelled. The test
suite pins the findings at both stages.

## Observations on the source (for discussion, not corrections)

1. **Overlapping bands.** The Table 2-7 footnote defines borderline as 10–24 and less critical
   as ≤10, so a score of 10 falls in both. The Table 2-7 matrix colours 10 green, and the
   OpenQbD scheme follows the matrix. No achievable score lies between 10 and 16, so this
   changes nothing in practice.
2. **Phenol concentration RPN.** Table 4-11 (p. 103) scores phenol concentration
   9 × 1 × 3 = 27, which Table 4-10 classes as CPP. The text (p. 104) says "the phenol
   concentration had a score of 9" and "was not determined to be a CPP". RL-12 records the
   text's conclusion as a rank override with its stated reason. Remove the reason and rule
   QBD008 fires (a test checks this).
3. **RM 2 classification.** Table 4-8 (p. 99) calls RM 2 concentration a "Key Operating
   Parameter"; sections 4.7 and 4.8 call it a CPP. Modelled as CPP, because A-VAX says the
   FMEA and OFAT "conclusively define their overall criticality" (p. 89).
4. **Ranges that differ between sections.** Production agitation is 30 ± 10 RPM in Table 4-3
   but 100 ± 20 RPM in Table 4-11; air overlay 10 ± 2 vs 10 ± 1 LPM; phenol 1% (w/w) in
   section 4.2.7 vs 0.5 ± 0.1% in Table 4-11; inactivation time 90 minutes vs incubation
   1 h ± 15 min. The model uses Table 4-11 and notes each difference on the parameter.
5. **Which temperature is the CPP.** Two FMEA rows score 9: fermentation "Temperature" and
   inactivation "Incubation Temp". The text's CPP is "incubation temperature" with an impact
   on Ps size, matching Table 4-8, so PP-14 is classed CPP and PP-10 is left unclassified.
6. **Verbatim spelling.** FMEA cells keep the source's spelling ("wieghment", "biomasl",
   "agaition", "yeild"), so the record can be checked against the table.
7. **Two potency ranges.** Table 3-3 (p. 50) gives the final release range for serotypes 1–4
   as 0.77–1.30 and for serotype 5 as 0.50–2.00. These come from the capability analysis in
   Annex 1 (Table 3-17, p. 77). Table 3-12 (p. 68) registers 70–130% for both. CS-01 and
   CS-02 record both values.
8. **Two free-polysaccharide limits.** Table 3-6 (p. 52) sets ≤ 40% free Ps for the drug
   product, the broadest range shown to give an adequate immune response. Table 3-12 (p. 69)
   registers ≤ 10% at DS and DPLyo. These may be the "tighter internal limits" mentioned on
   p. 52, but the document doesn't say. Modelled as two elements, CS-12 and CS-13.
9. **Duplicated row label.** Table 3-11 (p. 65) lists Ps size for "Type 3" twice (6.6–9.2 kD
   and 13.2–18.4 kD) and has no "Type 5" row. Transcribed as printed.
10. **Draft table, cross-references.** Table 3-11 is titled "Initial DRAFT", and grey cells
    are "marked for potential removal". The Test Control text (p. 64) refers to "Table 3-2"
    and "Table 3-3" for the unregistered and removable tests; the matching content is in
    Tables 3-14 and 3-15.

## Format limits found while modelling part 2

- **Key process attributes.** Ps yield is a response of the DOE and a "key process attribute"
  in A-VAX, but format v0.1 only models quality attributes, so yield appears only in the study
  outcome text. Proposed starter issue: model performance attributes (KPAs) alongside CQAs.
- **One target per risk row.** Table 4-8 shows a parameter can affect several attributes;
  those links are carried by the study responses, not by the FMEA rows.

## Format limits found while modelling part 3

- **No lifecycle stage** (addressed by issue #7). Criticality and controls change between early
  and final control strategy (Tables 3-2–3-7, Figure 3-2). v0.1 held one state, so the final
  control strategy sat beside Round 2 scores. Lifecycle stages now record the reclassifications
  Figure 3-2 states; see "With lifecycle stages" above.
- **No per-stage criteria.** One registered test carries different limits at PS, VLP, DS,
  DPLyo and DP/Diluent. v0.1 has one `acceptance_criterion` string per element, so the
  stages are written into that string.
- **Report-only testing.** Added a `characterization` control type in this part. QBD001
  treats it as a warning rather than a control, because results are reported with no
  acceptance criterion.
