#!/usr/bin/env python3
"""Compare a reconstruction of the companion model with the tested function.

The model below is rebuilt only from the paper's Appendix A pseudocode. It is not the original
companion model used in the study, which is not published. The script checks that the model:
  1. agrees with the tested function on every case of the 32-case matrix, the 20 challenges,
     the fixed-report replay and the 40 input-source decisions;
  2. gives the policy's expected answer in every case.

    python3 model_check.py        exit 0 only if both hold
"""
import copy
import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # also under python -I
from run_all import OTHER, SCHEMA, TARGET, load_tested, report  # noqa: E402


def decide(report_, request):
    """Appendix A, line by line. Any missing required field is a rejection."""
    try:
        if report_["schema"] != SCHEMA:                                   # schema unrecognised
            return False
        summary = report_["release"]                                       # release summary
        approval = summary["authorisation"]                                # detailed approval
        flags = (summary["ready"], summary["authorised"], summary["permitted"], approval["authorised"])
        if not all(flag is True for flag in flags):                        # four Boolean flags
            return False
        if approval["reasons"] != []:                                      # no blocking reasons
            return False
        for field in ("repo", "revision", "version"):
            if not (isinstance(request[field], str) and request[field]):  # non-empty string
                return False
            if request[field] != approval[field]:                          # equal to the approval
                return False
        return True
    except (KeyError, TypeError):
        return False


def challenges(base):
    """The 20 changes of the paper's Table 2, each as (name, report, request)."""
    def changed(path, value=None, delete=False):
        rep = copy.deepcopy(base)
        node = rep
        for key in path[:-1]:
            node = node[key]
        if delete:
            del node[path[-1]]
        else:
            node[path[-1]] = value
        return rep

    fields = [("schema",), ("release",), ("release", "ready"), ("release", "authorised"), ("release", "permitted"),
              ("release", "authorisation"), ("release", "authorisation", "authorised"),
              ("release", "authorisation", "reasons"), ("release", "authorisation", "repo"),
              ("release", "authorisation", "revision"), ("release", "authorisation", "version")]
    out = [("delete " + ".".join(p), changed(p, delete=True), TARGET) for p in fields]
    out.append(("unrecognised schema", changed(("schema",), "other/result@1"), TARGET))
    for p in [("release", "ready"), ("release", "authorised"), ("release", "permitted"),
              ("release", "authorisation", "authorised")]:
        out.append(("integer 1 for " + ".".join(p), changed(p, 1), TARGET))
    out.append(("blocking reason", changed(("release", "authorisation", "reasons"), ["blocked"]), TARGET))
    for field in TARGET:
        out.append((f"empty expected {field}", copy.deepcopy(base), {**TARGET, field: ""}))
    return out


def main():
    permitted, _ = load_tested()
    disagreements, wrong = [], []

    def check(label, rep, request, expected):
        model, function = decide(rep, request), permitted(rep, **request)
        if model != function:
            disagreements.append(label)
        if model != expected:
            wrong.append(label)

    for bits in itertools.product([True, False], repeat=5):
        check(f"matrix {''.join(map(str, map(int, bits)))}", report(*bits), TARGET, all(bits))
    base = report(*[True] * 5)
    items = challenges(base)
    for name, rep, request in items:
        check("challenge " + name, rep, request, False)
    steps = [{}, {"version": OTHER["version"]}, {"repo": OTHER["repo"]}, {"revision": OTHER["revision"]}, {}]
    approval = base["release"]["authorisation"]
    for v, r, c in itertools.product([0, 1], repeat=3):
        expected_sequence = [1, v, r, c, 1]
        for step, change in enumerate(steps):
            request = {**TARGET, **change}
            for bit, key in ((v, "version"), (r, "repo"), (c, "revision")):
                if bit:
                    request[key] = approval[key]
            check(f"input source {(v, r, c)} step {step + 1}", base, request, bool(expected_sequence[step]))

    total = 32 + len(items) + 40
    print(f"Reconstructed model (Appendix A) vs tested function: {total - len(disagreements)} of {total} decisions agree")
    print(f"Reconstructed model vs the policy's expected answer: {total - len(wrong)} of {total} correct")
    ok = not disagreements and not wrong and len(items) == 20
    print("RESULT: " + ("model and function agree; both match the policy" if ok
                        else "FAILED: " + "; ".join(disagreements + wrong)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
