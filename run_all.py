#!/usr/bin/env python3
"""Reproduce the study's tests against the verbatim tested function.

    python3 run_all.py            print the results; exit 0 only if every expectation holds
    python3 run_all.py --csv DIR  also write the per-case results as CSV files to DIR

Synthetic records only. Standard library only. Covers:
  1. the 32-case matrix for three decision rules (Table 3);
  2. the 20 malformed or inconsistent inputs (Table 2);
  3. the fixed-report replay (Table 4);
  4. the input-source check: 8 choices x 5 steps = 40 decisions (section 5.1).
"""
import argparse
import copy
import csv
import hashlib
import itertools
import platform
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TESTED = HERE / "tested" / "release_permitted.py"
EXPECTED_SHA256 = "89e5923a621e9e05acd0758c3d92f00c37f2108a0e619e3fae53863134e1f842"
SCHEMA = "ds-interop/evidence-result@1"
TARGET = {"repo": "example/service", "revision": "a" * 40, "version": "2.0.0"}
OTHER = {"repo": "example/alternate", "revision": "b" * 40, "version": "2.0.1"}


def load_tested():
    """Check the verbatim lines against the recorded hash, then load the function."""
    lines = TESTED.read_text(encoding="utf-8").splitlines(keepends=True)
    begin = next(i for i, l in enumerate(lines) if l.startswith("# --- BEGIN VERBATIM"))
    end = next(i for i, l in enumerate(lines) if l.startswith("# --- END VERBATIM"))
    digest = hashlib.sha256("".join(lines[begin + 1:end]).encode("utf-8")).hexdigest()
    if digest != EXPECTED_SHA256:
        sys.exit(f"tested function changed: sha256 {digest}, expected {EXPECTED_SHA256}")
    namespace = {}
    exec(compile("".join(lines), str(TESTED), "exec"), namespace)
    return namespace["release_permitted"], digest


def report(t, a, r, c, v):
    """A synthetic result: summary flags T, A and T AND A; detailed approval A; identifiers by match bit."""
    ident = {k: (TARGET[k] if match else OTHER[k]) for k, match in zip(("repo", "revision", "version"), (r, c, v))}
    return {"schema": SCHEMA,
            "release": {"ready": t, "authorised": a, "permitted": t and a,
                        "authorisation": {"authorised": a, "reasons": [] if a else ["no approval"], **ident}}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", metavar="DIR")
    args = ap.parse_args()
    permitted, digest = load_tested()
    failures = []
    print(f"Python {platform.python_version()}; tested function sha256 {digest[:16]}... verified")

    # 1. Matrix (Table 3)
    rules = {"Readiness alone": lambda rep: rep["release"]["ready"],
             "Permission alone": lambda rep: rep["release"]["permitted"],
             "Target comparison": lambda rep: permitted(rep, **TARGET)}
    counts = {name: [0, 0, 0] for name in rules}          # accepted, false accepts, false rejects
    matrix_rows = []
    for bits in itertools.product([True, False], repeat=5):
        rep, eligible = report(*bits), all(bits)
        row = dict(zip("TARCV", map(int, bits)), eligible=int(eligible))
        for name, rule in rules.items():
            accepted = bool(rule(rep))
            counts[name][0] += accepted
            counts[name][1] += accepted and not eligible
            counts[name][2] += eligible and not accepted
            row[name] = int(accepted)
        matrix_rows.append(row)
    expected = {"Readiness alone": [16, 15, 0], "Permission alone": [8, 7, 0], "Target comparison": [1, 0, 0]}
    print("\n1. Matrix (accepted / 32, false accepts / 31, false rejects / 1)")
    for name, got in counts.items():
        ok = got == expected[name]
        print(f"   {name:18} {got[0]:>3} {got[1]:>3} {got[2]:>3}   {'as expected' if ok else 'UNEXPECTED'}")
        if not ok:
            failures.append(f"matrix {name}: {got}")

    # 2. Challenges (Table 2): each starts from a fresh copy of the eligible case
    base = report(*[True] * 5)
    challenges = []

    def delete(*path):
        def change(rep):
            node = rep
            for key in path[:-1]:
                node = node[key]
            del node[path[-1]]
        return change

    def set_value(value, *path):
        def change(rep):
            node = rep
            for key in path[:-1]:
                node = node[key]
            node[path[-1]] = value
        return change

    for path in [("schema",), ("release",), ("release", "ready"), ("release", "authorised"),
                 ("release", "permitted"), ("release", "authorisation"),
                 ("release", "authorisation", "authorised"), ("release", "authorisation", "reasons"),
                 ("release", "authorisation", "repo"), ("release", "authorisation", "revision"),
                 ("release", "authorisation", "version")]:
        challenges.append(("delete " + ".".join(path), delete(*path), {}))
    challenges.append(("unrecognised schema", set_value("other/result@1", "schema"), {}))
    for path in [("release", "ready"), ("release", "authorised"), ("release", "permitted"),
                 ("release", "authorisation", "authorised")]:
        challenges.append(("integer 1 for " + ".".join(path), set_value(1, *path), {}))
    challenges.append(("blocking reason with all flags true",
                       set_value(["blocked"], "release", "authorisation", "reasons"), {}))
    for field in TARGET:
        challenges.append((f"empty expected {field}", lambda rep: None, {field: ""}))
    challenge_rows = []
    for name, change, target_change in challenges:
        rep = copy.deepcopy(base)
        change(rep)
        accepted = permitted(rep, **{**TARGET, **target_change})
        challenge_rows.append({"challenge": name, "accepted": int(accepted)})
        if accepted:
            failures.append(f"challenge accepted: {name}")
    rejected = sum(1 for r in challenge_rows if not r["accepted"])
    base_ok = permitted(copy.deepcopy(base), **TARGET)
    print(f"\n2. Challenges: {rejected} of {len(challenges)} rejected; the unchanged eligible case "
          f"{'accepted' if base_ok else 'REJECTED'}")
    if len(challenges) != 20 or not base_ok:
        failures.append("challenge set or eligible case")

    # 3. Fixed-report replay (Table 4) and 4. input-source check
    steps = [("Original request", {}), ("Version only changed", {"version": OTHER["version"]}),
             ("Repository only changed", {"repo": OTHER["repo"]}),
             ("Revision only changed", {"revision": OTHER["revision"]}), ("Original request restored", {})]
    approval = base["release"]["authorisation"]
    source_rows, sequences = [], set()
    for v, r, c in itertools.product([0, 1], repeat=3):     # 1 = the adapter copies that identifier from the report
        sequence = []
        for _, change in steps:
            request = {**TARGET, **change}
            for bit, key in ((v, "version"), (r, "repo"), (c, "revision")):
                if bit:
                    request[key] = approval[key]
            sequence.append(int(permitted(base, **request)))
        sequences.add(tuple(sequence))
        source_rows.append({"v": v, "r": r, "c": c, "sequence": "".join(map(str, sequence))})
        if sequence != [1, v, r, c, 1]:
            failures.append(f"input source {(v, r, c)}: {sequence}")
    replay = source_rows[0]["sequence"]
    print("\n3. Fixed-report replay (1 = allow, 0 = hold)")
    for (label, _), decision in zip(steps, replay):
        print(f"   {label:26} {'Allow' if decision == '1' else 'Hold'}")
    if replay != "10001":
        failures.append(f"replay {replay}")
    print(f"\n4. Input-source check: {len(source_rows) * len(steps)} decisions, {len(sequences)} distinct "
          f"sequences, all equal to (1, v, r, c, 1): {not any(f.startswith('input source') for f in failures)}")

    if args.csv:
        out = Path(args.csv)
        out.mkdir(parents=True, exist_ok=True)
        for name, rows in (("matrix", matrix_rows), ("challenges", challenge_rows), ("input-source", source_rows)):
            with open(out / f"function-{name}.csv", "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
        print(f"\nCSV files written to {out}")

    print("\nRESULT: " + ("all expectations hold" if not failures else "FAILED: " + "; ".join(failures)))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
