# adapters/protenix.py  (Apache-2.0)
# Protenix：contact 数组，字段 entity1/copy1/position1/[atom1]、entity2/copy2/position2/[atom2]、
# min_distance、max_distance。distance_bound → 1:1 直译，支持 atom 级；需通过 infer_json 传入。
from typing import Any, Dict, List


def compile_protenix(spec: Dict[str, Any]) -> dict:
    contacts = []
    for t in spec["terms"]:
        if t["type"] != "distance_bound":
            continue  # audit() 会把跳过的记为 dropped
        s1, s2 = t["selectors"]
        contacts.append({
            "entity1": 1, "copy1": 1, "position1": s1["resIndex"],
            "atom1": s1.get("atomName", "CA"),
            "entity2": 1, "copy2": 1, "position2": s2["resIndex"],
            "atom2": s2.get("atomName", "CA"),
            "min_distance": t["params"]["min"],
            "max_distance": t["params"]["max"],
            "term_id": t["id"],  # 关键：回填 id，供 audit 反向核对
        })
    return {"contact": contacts}


def audit_protenix(request: dict, response_json: dict, spec: Dict[str, Any]) -> List[Dict[str, Any]]:
    """反向核对：引擎实际生效的 contact 数 vs 我们提交的数。"""
    submitted = {t["id"] for t in spec["terms"] if t["type"] == "distance_bound"}
    applied_ids = {c.get("term_id") for c in response_json.get("contacts_applied", [])}
    findings = []
    for tid in submitted:
        findings.append({
            "termId": tid,
            "status": "applied" if tid in applied_ids else "dropped",
            "evidence": "engine reported contact as applied" if tid in applied_ids
                        else "NO evidence in engine response — treat as silently dropped",
        })
    return findings
