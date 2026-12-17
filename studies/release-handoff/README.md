# Release handoff study: materials

Materials for the paper *Testing the Handoff Between Software Verification and Deployment Approval:
An Experimental Study of Release Identity and Authorisation* (arXiv: to be added).

The study asks whether a deployment decision detects that a verification report approves one release
while the deployment queue requests another, for example version 2.0.0 approved and 2.0.1 requested
from the same source revision.

## Contents

| Path | What it is |
|---|---|
| `tested/release_permitted.py` | The decision function tested in the paper, as a verbatim excerpt of its source |
| `tested/PROVENANCE.md` | Where the excerpt comes from, and its sha256 |
| `run_all.py` | Runs every test of the function reported in the paper and checks each expected result |
| `results/` | Per-case results written by `run_all.py --csv results` |
| `model_check.py` | A reconstruction of the paper's companion model from its Appendix A, compared with the tested function and with the policy |
| `openshrimp/` | The five-step test applied to a building-model review in the openshrimp.net app (paper, section 6): a verbatim excerpt of the app's review functions, the test and its results |

The original companion model used in the study is not published; `model_check.py` rebuilds it from the paper's Appendix A.

## Run

Python 3.9 or later, standard library only (tested automatically on Ubuntu 24.04, Windows and macOS with Python 3.9, 3.10, 3.12 and 3.13):

```bash
python3 run_all.py               # exit 0 only if every expected result holds
python3 run_all.py --csv results # also write the per-case CSV files
python3 model_check.py            # reconstructed model vs the function and the policy
```

The building-model example needs Node.js 18 or later, standard library only:

```bash
node openshrimp/handoff_test.mjs                    # exit 0 only if every expected result holds
node openshrimp/handoff_test.mjs --csv openshrimp/results
```

It covers:
- the 32-case matrix for three decision rules (paper, Table 3);
- the 20 malformed or inconsistent inputs (Table 2);
- the fixed-report replay (Table 4);
- the input-source check, 40 decisions (section 5.1).
- the building-model example: five steps against the app's review check, and three faulty controls, one of which the delivery decision alone cannot detect (section 6).

Before running anything, each script checks its excerpt against the recorded sha256 and stops if the
excerpt has changed.

All records are synthetic. Nothing here contacts a network, repository or deployment service.

## Scope

These materials test one decision function under one explicit policy, and apply the same test to the
review check of one modelling app. They do not test a deployment adapter, a submission system or
approval withdrawal; the paper explains these limits. The building model is synthetic, and the app is
made by the same author, so the example is an illustration, not independent evidence.

## Citation and licence

See `CITATION.cff` at the repository root. Licensed under the Apache License 2.0 (`LICENSE` at the root); see `NOTICE` for what the licence
covers. Only the files in this repository are licensed: the framework the tested function comes from is not.

`SHA256SUMS` lists the hash of every file; check with `sha256sum -c SHA256SUMS`.
