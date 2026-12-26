"""Generate deterministic capacity and traversal cases for the bounded kernels."""
from pathlib import Path
from urllib.parse import quote
import json


def value(v):
    if isinstance(v, bool):
        return {"boolean": {"value": v}}
    if isinstance(v, list):
        return {"sequence": {"values": [value(i) for i in v]}}
    return {"integer": {"type": {"bits": 64, "signed": False}, "value": v}}


def case(module, name, function, arguments, record, **fields):
    keys = sorted(fields)
    def kind(v):
        if isinstance(v, list):
            return "[u64; 32]"
        return "bool" if isinstance(v, bool) else "u64"
    shape = "".join(f"{k}:{kind(fields[k])};" for k in keys)
    identity = f"mncs:0.2:record-type:{module}::{record}::" + quote(shape, safe="")
    return {"id": name, "request": {"schema_version": "0.1", "step_budget": 8000000,
            "target": {"module": module, "function": function},
            "arguments": [value(a) for a in arguments]},
            "expected": [{"record": {"name": record, "type_identity": identity,
                         "fields": [[k, value(fields[k])] for k in keys]}}]}


def write(name, cases):
    out = Path(__file__).resolve().parents[1] / "examples" / "execution"
    (out / (name + "-corpus.json")).write_text(json.dumps(
        {"schema_version": "0.1", "name": name, "cases": cases}, indent=1) + "\n")


if __name__ == "__main__":
    mod = "mncs.std.intern_map.v1"
    write("intern-map", [
        case(mod, "map-full", "candidate_map_capacity", [256], "MapCapacityOut",
             all_filled_ok=True, final_count=256, update_ok=True, update_updated=True,
             updated_val=999999, overflow_ok=False, missing_contains=False),
        case(mod, "intern-full", "candidate_intern_capacity", [128], "InternCapacityOut",
             all_filled_ok=True, final_count=128, dup_ok=True, dup_inserted=False,
             dup_id=42, overflow_ok=False, missing_found=False, bad_id_found=False)])
    cases = []
    for length, depth, cap, reverse in [(4, 4, 5, False), (4, 2, 5, False),
                                         (4, 4, 5, True), (4, 4, 0, False)]:
        n = min(length + 1, depth + 1, cap)
        nodes = list(range(1, n + 1))
        cases.append(case("mncs.std.relation_graph.v1", f"chain-{depth}-{cap}-{reverse}",
                          "candidate_scaled_chain", [length, 5 if reverse else 1, depth, cap, reverse],
                          "ClosureSummaryOut", reached_prefix=nodes + [0]*(32-n), count=n,
                          depth_reached=max(n-1, 0), truncated=n < length+1, ok=True, sum=sum(nodes)))
    write("relation-graph", cases)
