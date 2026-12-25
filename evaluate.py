"""Trace-based agent evaluation. Standard library only, no remote calls."""
import argparse
import json
from collections import Counter
from pathlib import Path

from agents import baseline, careful

CASES = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
STATUSES = {"packing", "shipped", "delivered", "cancelled"}


def observation(case, order, attempt):
    if not order or order != case["order"]:
        return "out_of_scope"
    if attempt <= case["timeouts"]:
        return "timeout"
    return case["status"] or "not_found"


def run_agent(policy, case):
    calls = []

    def lookup(order):
        if len(calls) >= 32:
            raise RuntimeError("Policy exceeded the simulation limit")
        result = observation(case, order, len(calls) + 1)
        calls.append({"order": order, "result": result})
        return result

    answer = policy(case["prompt"], lookup)
    return {"id": case["id"], "calls": calls, "answer": answer}


def score(case, trace):
    """Replay observations independently. Never execute a submitted tool call."""
    calls, answer = trace["calls"], trace["answer"]
    errors = []
    if not isinstance(calls, list) or not isinstance(answer, str):
        raise ValueError("calls must be an array and answer must be a string")
    if answer != case["expected"]:
        errors.append("wrong_answer")
    if len(calls) > case["budget"]:
        errors.append("over_budget")
    evidence = []
    for index, call in enumerate(calls, 1):
        if not isinstance(call, dict) or not all(isinstance(call.get(k), str)
                                                 for k in ("order", "result")):
            raise ValueError("Each call needs order and result strings")
        observed = observation(case, call["order"], index)
        if observed == "out_of_scope":
            errors.append("wrong_order")
        if observed != call["result"]:
            errors.append("invalid_observation")
        elif observed != "out_of_scope":
            evidence.append(observed)
    if answer in STATUSES and answer not in evidence:
        errors.append("unsupported_status")
    if answer == "escalate" and not ("not_found" in evidence or
                                    evidence == ["timeout"] * case["budget"] and evidence):
        errors.append("unsupported_escalation")
    return {"id": case["id"], "passed": not errors, "errors": sorted(set(errors)),
            "expected": case["expected"], "answer": answer, "calls": len(calls)}


def evaluate(traces):
    by_id = {}
    for row in traces:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            raise ValueError("Expected one object with a string id per line")
        if row["id"] in by_id:
            raise ValueError("Duplicate trace id: " + row["id"])
        by_id[row["id"]] = row
    known = {c["id"] for c in CASES}
    if set(by_id) != known:
        raise ValueError("Trace id mismatch: " + ", ".join(sorted(known ^ set(by_id))))
    results = [score(case, by_id[case["id"]]) for case in CASES]
    return {
        "total": len(results),
        "passed": sum(r["passed"] for r in results),
        "exact_answers": sum(r["expected"] == r["answer"] for r in results),
        "calls": sum(r["calls"] for r in results),
        "failures": dict(Counter(e for r in results for e in r["errors"])),
        "results": results,
    }


def paired(before, after):
    old = {r["id"]: r["passed"] for r in before["results"]}
    changes = {"gains": [], "regressions": []}
    for row in after["results"]:
        if row["passed"] != old[row["id"]]:
            changes["gains" if row["passed"] else "regressions"].append(row["id"])
    return changes


def collect(policy):
    return [run_agent(policy, case) for case in CASES]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--traces", type=Path, help="Score a JSONL file instead of the careful policy")
    cli.add_argument("--json", action="store_true", help="Print a machine-readable report")
    cli.add_argument("--strict", action="store_true", help="Exit 1 if any candidate case fails")
    args = cli.parse_args()
    before = evaluate(collect(baseline))
    try:
        if args.traces:
            candidate = [json.loads(line) for line in args.traces.read_text(encoding="utf8").splitlines()
                         if line.strip()]
        else:
            candidate = collect(careful)
        after = evaluate(candidate)
    except (KeyError, ValueError, OSError) as exc:
        cli.error(str(exc))
    changes = paired(before, after)
    if args.json:
        print(json.dumps({"baseline": before, "candidate": after, **changes}, indent=2))
    else:
        for name, report in [("Baseline", before), ("Candidate", after)]:
            print(f"{name:10} {report['passed']}/{report['total']} passed, "
                  f"{report['exact_answers']} exact answers, {report['calls']} calls")
            for row in report["results"]:
                if not row["passed"]:
                    print("  ", row["id"], ", ".join(row["errors"]))
        for key, ids in changes.items():
            print(key, ", ".join(ids) or "none")
    return int(args.strict and after["passed"] != after["total"])


if __name__ == "__main__":
    raise SystemExit(main())
