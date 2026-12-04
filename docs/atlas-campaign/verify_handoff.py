"""인계 파일과 실험 그래프, 작은 PLY fixture를 읽기 전용으로 확인한다."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parent

def require(condition, message):
    if not condition:
        raise ValueError(message)

def verify_files():
    receipts = (ROOT / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    seen = set()
    for entry in receipts:
        expected, name = entry.split("  ", 1)
        p = (ROOT / name).resolve()
        require(p.is_relative_to(ROOT) and name not in seen, f"invalid path {name}")
        require(p.is_file(), f"missing {name}")
        require(hashlib.sha256(p.read_bytes()).hexdigest() == expected, f"hash mismatch {name}")
        seen.add(name)
    required = {"00-CAMPAIGN-PLAN.md", "01-RUNBOOK.md", "02-DECISION-RULES.md",
                "03-MULTI-SESSION.md", "CODEX_PROMPT.md", "README.md", "ATLAS-FEASIBILITY.md",
                "FIELD-EVIDENCE.md", "IMPLEMENTATION-QUEUE.md", "SETUP-AND-FIRST-MESH.md", "campaign.json", "trial-matrix.csv", "verify_handoff.py", "baseline/seine-pins.json"}
    require(required <= seen, "manifest omits a required handoff file")
    return len(seen)

def verify_plan(cfg):
    phases = cfg["phases"]
    ids = [p["id"] for p in phases]
    require(ids == [f"X{i:02}" for i in range(13)], "phase order/IDs")
    preceding = set()
    for p in phases:
        prerequisites = set(p["requiresPass"] + p["afterTerminal"])
        require(prerequisites <= preceding, f"unresolved/cyclic dependency {p['id']}")
        require(bool(p["sources"]) and set(p["sources"]) <= cfg["sourceClasses"].keys(), p["id"]+" sources")
        require(bool(p["arms"]) and set(p["arms"]) <= cfg["arm"].keys(), p["id"]+" arms")
        preceding.add(p["id"])
    budget = cfg["budget"]
    require(sum(p["localHours"] for p in phases) <= budget["activeDeviceHoursInitialMax"], "device hour cap")
    require(budget["paidExternalUSD"] == 0, "unexpected paid budget")
    require(set(ids[1:-1]) <= set(phases[-1]["afterTerminal"]), "finalization omitted phases")
    with (ROOT / "trial-matrix.csv").open(encoding="utf-8",newline="") as ref:
        rows = list(csv.DictReader(ref))
    require(len(rows) == cfg["trialCount"] == 89, "trial definitions")
    seen_cells = set()
    for row in rows:
        cell = row["cell_id"]
        phase = next((p for p in phases if p["id"] == row["phase"]),None)
        require(phase is not None and row["arm"] in phase["arms"], f"unknown phase/arm {cell}")
        require(cell.startswith(row["phase"]+"-") and cell not in seen_cells, f"duplicate/mismatched {cell}")
        require(not row["comparator_hint"] or row["comparator_hint"] in seen_cells, f"unknown comparator {cell}")
        seen_cells.add(cell)
    require({r["phase"] for r in rows} == set(ids), "uncovered phase")
    require({r["cell_id"] for r in rows if r["paired_set"] == "seine_ego"} ==
            {"X02-06", "X02-07", "X02-08", "X02-09"}, "ego-vehicle comparison missing")
    scope = cfg["policy"]["localOnly"]
    require(scope["propagateToAllDescendants"] and not any(scope[k] for k in ("externalTransmission", "serving", "productionWarmStart")), "local-only rights")
    require({r["cell_id"] for r in rows if r["paired_set"] == "ikseon_local"} == {"X02-10", "X02-11", "X02-12"}, "local pilot")
    require({r["cell_id"] for r in rows if r["paired_set"] == "shared_world"} == set(cfg["policy"]["atlasComparisons"]["cells"]), "shared world comparisons")
    session = cfg["policy"]["multiSession"]
    require(set(session["cells"]) == {row["cell_id"] for row in rows
            if row["budget_track"] == "paired_session_budget"}, "missing multi-session comparisons")
    require((ROOT / session["spec"]).is_file(), "missing multi-session specification")
    pins = json.loads((ROOT / "baseline/seine-pins.json").read_text(encoding="utf-8"))
    require(pins["commit"] == cfg["referenceCommit"], "baseline commit")
    require(pins["initialRankRange"] == [988,1011] and pins["observedFullAtSnapshot006"]["uniquePanos"] == 104, "baseline range")

def check_far_view_scale_ambiguity():
    # 같은 원점에서 일치하는 서로 다른 척도의 모델을 보류한 측면 시점에서 판별한다.
    for baseline, expected in [(0, 0), (2, 2), (20, 20)]:
        projected = 1000 * (10 - baseline) / 200
        scaled = 1000 * (12.5 - baseline) / 250
        require(math.isclose(abs(scaled - projected), expected), "synthetic parallax check")

def check_splats(name, expected):
    p = ROOT / "reference" / "demo" / name
    head, body = p.read_bytes().split(b"end_header\n",1)
    fields = [line.split()[-1].decode() for line in head.splitlines() if line.startswith(b"property float")]
    require(fields == "x y z nx ny nz f_dc_0 f_dc_1 f_dc_2 opacity scale_0 scale_1 scale_2 rot_0 rot_1 rot_2 rot_3".split(), "fixture schema")
    require(b"format binary_little_endian 1.0" in head and f"element vertex {expected}".encode() in head, "PLY header")
    require(len(body) == 68*expected, "PLY payload length")
    for row in struct.iter_unpack("<17f", body):
        require(all(map(math.isfinite,row)) and abs(sum(v*v for v in row[-4:])-1)<1e-5, f"bad Gaussian {name}")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true",help="검사 후 실험 순서도 출력")
    args = parser.parse_args()
    count = verify_files()
    plan = json.loads((ROOT / "campaign.json").read_text(encoding="utf-8"))
    verify_plan(plan)
    check_far_view_scale_ambiguity()
    check_splats("rail-literal.ply",15)
    check_splats("rail-procedural.ply",2672)
    print(f"PASS · {count} file hashes, 13 phases, {plan['trialCount']} cell definitions, synthetic scale ambiguity, PLY fixtures 15 / 2672. No field benchmark executed.")
    if args.list:
        for phase in plan["phases"]:
            print(phase["id"], phase["title"], f"[{phase['localHours']} local h]")

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as exc:
        print(f"FAIL · {exc}",file=sys.stderr)
        sys.exit(1)
