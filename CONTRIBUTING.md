# Contributing to OpenQbD

Thank you for helping. OpenQbD needs two kinds of contributors, and both count
equally:

- **Domain contributors**: process, analytical, quality and regulatory scientists
  who add knowledge: a quality attribute with its rationale, a scoring scheme, a
  worked example, or a review of someone else's call.
- **Code contributors**: people who improve the model, the checker, the views and
  the tooling.

You do not need to write code to make a valuable contribution.

## The one rule that protects everyone: public or synthetic data only

This repository holds **only** content that anyone may lawfully publish:

- **Public sources**: peer-reviewed papers, ICH and WHO guidelines, pharmacopoeias,
  regulatory public assessment reports, and public case studies such as A-VAX.
- **Synthetic content**: invented for teaching, and labelled `data_class: synthetic`.

Never contribute confidential company data, data from a dossier, grant or contract,
or anything you learned under a confidentiality obligation, even if anonymised.
Keep models of real products in your own private repository. The format is designed
for that: it works the same way there.

Every model declares its `data_class` (`public-case-study` or `synthetic`), and the
checker enforces it (rule QBD010).

## Every claim carries a source

A rationale without a source is an opinion, and the checker flags it (rule QBD004).
When you add a criticality call, a score or a control:

1. Write the **rationale** in your own words, and keep it short.
2. Add a **source**: `{type: doi|url|guideline|case-study, ref: ..., locator: "page, table or section"}`.
3. Quote only short passages, in quotation marks, with the locator. Do not paste
   copyrighted tables or long text.
4. Keep **what the source says** separate from **your interpretation**. If a mapping
   is your judgement, say "Editorial:" in the rationale.
5. Never invent a number. If the source gives no limit, write that it gives none.

## Your first contribution

The best first contributions are small and self-contained:

- **Add one quality attribute to a platform template**: the attribute, its category,
  a test method, its rationale and one public source. One attribute per pull
  request makes review fast.
- **Fix a transcription** in a worked example. Cite the page.
- **Pick an issue labelled `good first issue`.**

If you are unsure whether something fits, open an issue first and ask.

## Setting up for code

Requires Python 3.11 or later.

```sh
git clone https://github.com/PAG-droid/openqbd.git
cd openqbd
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

[uv](https://docs.astral.sh/uv/) also works: `uv sync --extra dev` then `uv run pytest`.

### Adding a checker rule

1. Write a function in `src/openqbd/checks.py` that takes a `Context` and yields
   `Finding`s, and register it in `RULES`.
2. Give it the next free `QBD` number and add it to the rules table in
   `docs/model-format.md`.
3. Add a test in `tests/test_checks.py` that builds the smallest model triggering
   the rule, and one that shows it stays quiet on a clean model.
4. Run `openqbd check examples/synthetic-conjugate`: the synthetic example must stay
   clean. If your rule changes the A-VAX findings, update `tests/test_a_vax.py` and
   explain why in `examples/a-vax/README.md`.

### Changing the format

The format is the core of the project, and other people's models depend on it.
Open an issue labelled `design discussion` before changing a field, and update
`docs/model-format.md` in the same pull request as the code.

## Pull requests

- Keep each pull request to one change.
- The automated checks must pass: the tests, and a clean check of the synthetic
  example.
- Describe what changed and, for domain content, where the source is.
- A maintainer reviews domain content for sourcing and accuracy, not for whether
  they would have made the same call. Disagreement between experts is recorded,
  not erased.

## Licensing of contributions

By contributing, you agree that your contribution is licensed under the
repository's licences: code under [Apache-2.0](LICENSE), and template, example and
documentation content under [CC-BY-4.0](LICENSE-CONTENT). Contributors of domain
content are credited through the git history and the CC-BY attribution.

## Conduct

Be generous with each other. Critique claims and sources, not people. Contributors
range from senior regulators to students, and all of them are welcome here. The full
[code of conduct](CODE_OF_CONDUCT.md) says what is not acceptable and how to report a
problem privately.
