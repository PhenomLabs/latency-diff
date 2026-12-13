"""Compare two CSV samples of request durations using nearest-rank percentiles."""
import argparse
import csv
import json
import math
import sys
from collections import defaultdict


def read_sample(path):
    groups = defaultdict(list)
    with open(path, encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream, strict=True)
        fields = rows.fieldnames or []
        if not {"route", "duration_ms"} <= set(fields) or len(set(fields)) != len(fields):
            raise ValueError(f"{path}: expected unique columns including route,duration_ms")
        for row in rows:
            route = (row["route"] or "").strip()
            try:
                duration = float(row["duration_ms"])
                if not route or not route.isprintable() or not math.isfinite(duration) or duration < 0:
                    raise ValueError
            except (ValueError, TypeError):
                raise ValueError(f"{path}:{rows.line_num}: invalid route or duration") from None
            groups[route].append(duration)
    if not groups:
        raise ValueError(f"{path}: empty sample")
    return groups


def summary(values):
    ordered = sorted(values)
    n = len(ordered)
    return {"count": n, **{f"p{p}": ordered[(n*p+99)//100-1] for p in (50, 95, 99)}}


def compare(before, after, budget, minimum):
    for route in sorted(before.keys() | after.keys()):
        old = summary(before[route]) if route in before else None
        new = summary(after[route]) if route in after else None
        delta = None
        if not old or not new:
            status = "NEW" if new else "MISSING"
        else:
            delta = new["p95"] - old["p95"]
            if min(old["count"], new["count"]) < minimum:
                status = "LOW_SAMPLE"
            else:
                status = "SLOWER" if delta > budget else "OK"
        yield dict(route=route, before=old, after=new, delta_ms=delta, status=status)


def display(sample):
    if not sample:
        return "-"
    return "/".join(format(sample[key], ".6g") for key in ("p50", "p95", "p99"))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("--budget-ms", type=float, default=20, help="allowed p95 increase (default 20)")
    parser.add_argument("--min-samples", type=int, default=20, help="minimum per route in each file")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--strict", action="store_true", help="also fail on missing or sparse routes")
    args = parser.parse_args(argv)
    if args.min_samples < 1 or not math.isfinite(args.budget_ms) or args.budget_ms < 0:
        parser.error("minimum must be positive and budget finite and nonnegative")
    try:
        results = list(compare(read_sample(args.before), read_sample(args.after),
                               args.budget_ms, args.min_samples))
    except (ValueError, csv.Error, OSError) as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print("Route | Before p50/95/99 | After p50/95/99 | Δp95 (ms) | Result")
        for item in results:
            delta = item["delta_ms"]
            print(item["route"], display(item["before"]), display(item["after"]),
                  "-" if delta is None else f"{delta:+.6g}", item["status"], sep=" | ")
    return int(any(r["status"] == "SLOWER" or
                   (args.strict and r["status"] in ("LOW_SAMPLE", "MISSING")) for r in results))


if __name__ == "__main__":
    sys.exit(main())
