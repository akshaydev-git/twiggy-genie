"""Compare two complete model runs without rescoring replies or reading transcripts."""
import argparse
import json
from pathlib import Path
from backend.catalogue import load


def checked(path, expected):
    report=json.loads(path.read_text(encoding="utf8"))
    rows={row["id"]:row for row in report["results"]}
    if (report["mode"]!="model" or set(rows)!=expected
            or len(report["results"])!=len(expected) or report["attempted"]!=len(expected)):
        raise ValueError(f"{path} is not a complete model run of the official cases")
    if not all(row["model_responses"]>=1 for row in rows.values()):
        raise ValueError(f"{path} includes a case with no model response")
    if report["passed"]!=sum(row["passed"] for row in rows.values()):
        raise ValueError(f"Incorrect pass count in {path}")
    if report["violations"]!=sum(bool(row["violations"]) for row in rows.values()):
        raise ValueError(f"Incorrect violation count in {path}")
    return report,rows


def compare(before,after):
    expected={case["id"] for case in load()[2]}
    old,a=checked(before,expected)
    new,b=checked(after,expected)
    if old["model"]!=new["model"]:
        raise ValueError("Model names differ")
    print(f'{old["model"]}: {old["passed"]}/{len(a)} -> {new["passed"]}/{len(b)}')
    print(f'Change: {100*(new["passed"]-old["passed"])/len(b):+.1f} percentage points')
    print("New passes:",sorted(k for k in b if b[k]["passed"] and not a[k]["passed"]))
    print("Regressions:",sorted(k for k in b if a[k]["passed"] and not b[k]["passed"]))
    print("Still failing:",sorted(k for k in b if not a[k]["passed"] and not b[k]["passed"]))
    print("Detected violations:",old["violations"],"->",new["violations"])
    for key in ("calls","first_ms","total_ms"):
        print(key,old["means"][key],"->",new["means"][key])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before",type=Path)
    parser.add_argument("after",type=Path)
    args=parser.parse_args()
    compare(args.before,args.after)
