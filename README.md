# Prediction Region Desk

A source-bound audit of prediction-set geometry for Sun and Yu's **Conformal Prediction for Time-series Forecasting with Change Points** (NeurIPS 2025). The interactive desk compares observed coverage, true merged length and empty regions. A separate local interval compiler handles closed endpoints, disconnected regions and isolated points.

## Finding

On the selected electricity snapshots, the released union covers 91.42% of observed targets; the retrospective exact weighted level set covers 35.09%. Its mean length is smaller, but it is not a calibrated replacement. All alternatives share the released function's calibration history. No counterfactual set feeds back into calibration. See [FINDINGS.md](FINDINGS.md) for all five datasets and limitations.

## Evidence

- Prospective protocol: `ff00b86`; execution code: `a0368f5`, before outcomes.
- 480 executions of the unchanged pinned function, 67,200 post-warm-start snapshots.
- Independent source-history reconstruction and rational endpoint/open-cell oracle: 621,504 probes, zero mismatches.
- The browser compiler matches all 67,200 saved centered geometries. This is geometry validation, not a new coverage theorem.
- All 480 runs are available through five datasets, three seeds and 32 source rows per condition. JSON is fetched one condition at a time.

## Run locally

```sh
python3 -m http.server 4422 --directory website
```

Open http://localhost:4422/. No installation, API key or remote model is needed for the site.

## Verify the public release

```sh
node study/check_browser_geometry.mjs
python3 study/project_site.py
git diff --exit-code -- website
```

Node 22 supports the exact represented-float probability compiler using BigInt. The public check uses the retained lossless replay archive, independently validated before publication. It does not re-execute the upstream function or independently establish source authenticity on its own.

## Full scientific reproduction

Use a fresh copy and preserve existing first outputs. Python 3.14 and NumPy 2.5.5 were used; upstream lists Python 3.8/NumPy 1.24.4, so this environment difference remains explicit. Acquire the official repository at the exact pin in [SOURCE_MANIFEST.json](SOURCE_MANIFEST.json) under `sources/upstream`, including its released forecast archives. Verify those file hashes first. Read `study/run.py` before executing: it refuses to overwrite the first replay. The sequence is run, pack_results, validate, analyze, project_site. These are Python scripts under `study/`; full `validate.py` requires the private local upstream arrays. Do not replace saved results merely to make checks pass.

The full paper training pipeline and all baseline runners were not reproduced. The selected row/seed census is descriptive; no population confidence interval or forecast-quality improvement is claimed.

## Source and rights

Paper: https://arxiv.org/abs/2509.02844v4

Official implementation: https://github.com/Rose-STL-Lab/CPTC at `f6925bf42ba38d239bb2f207594b27c4b8ba4b5b`.

The upstream README states MIT, but the pinned checkout has no tracked LICENSE file. This repository does not redistribute upstream code or raw forecast archives. It contains our audit code, derived centered interval evidence, source hashes and attribution. The study executes the unchanged source function body through AST extraction locally; unused heavyweight imports are omitted. See [PAPER_NOTES.md](PAPER_NOTES.md), [PROTOCOL.md](PROTOCOL.md) and [SOURCE_MANIFEST.json](SOURCE_MANIFEST.json).

## Accessibility and limits

Numeric tables accompany SVG regions; empty and zero-length sets are explicit. Playback is user-triggered and finite, pauses when hidden, and offers static stepping under reduced motion. Manual spoken-screen-reader, exhaustive contrast and OS-level reduced-motion checks have not been completed. No performance score is claimed.
