# Provenance of the tested function

| Item | Value |
|---|---|
| Framework | Development Standards (private source) |
| Release | tag `v1.8.0`, commit `c8d0e143af92a4ba11d3a4d675b4452a32f0b588` |
| File and lines | `tools/evidence.py`, lines 855–870 |
| Function | `release_permitted(result, *, repo, revision, version) -> bool` |
| sha256 of the 16 verbatim lines | `89e5923a621e9e05acd0758c3d92f00c37f2108a0e619e3fae53863134e1f842` |

The excerpt is the lines between the `BEGIN VERBATIM` and `END VERBATIM` markers in
`release_permitted.py`. `run_all.py` recomputes the hash before running and stops if it differs.

A holder of the source can confirm the excerpt with:

```bash
git show v1.8.0:tools/evidence.py | sed -n 855,870p | sha256sum
```

The function uses only built-in Python. Nothing else from the framework is needed to run it.
