# A-VAX transfer to a regional manufacturer (fictional)

**Everything in this folder is invented.** A-VAX was never transferred, and the receiving site,
supplier and bridging study do not exist. The example exercises the comparability view
proposed in issue #13. The base model, `../a-vax`, is transcribed from the public A-VAX case
study and is not changed by this variant.

```
openqbd compare examples/a-vax-transfer
```

The six changes are chosen so that the view shows each possible outcome:

| Change | What | Outcome |
|---|---|---|
| CH-01 | Media volume scaled to a 2000 L fermentor | Non-critical parameter: no evidence needed |
| CH-02 | Agitation range for a different impeller | Non-critical parameter: no evidence needed |
| CH-03 | Adds a bridging study for the new raw material supplier | Supplies the evidence for CH-04 |
| CH-04 | Complex RM 2 from a regional supplier | Material controlled for a critical attribute (CS-23), evidence cited: no finding |
| CH-05 | Inactivation timing window widened | CPP changed with no evidence: QBD014 warning |
| CH-06 | Protein content assay not yet transferred, release test removed | QBD014 warning, and a **new QBD001 error**: CQA-14 has no control left |

The view ends: *"Control strategy does not hold at the receiving site: 1 new error(s)."*
The two findings A-VAX itself carries at its final stage (CQA-09, CQA-10) are counted as
unchanged, so they are not attributed to the transfer.
