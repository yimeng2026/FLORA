# adapters/boltz2.py  (MIT)
# Boltz-2：YAML restraints（contact 约束）。distance_bound → contact 约束。
# ⚠️ 最重要的一行：非 6.0 的 max_distance 必须锁 --model boltz2。
#    Boltz-1 不支持 contact 约束，若 CI 里有人用默认参数跑 Boltz-1，contact 约束会被
#    静默忽略 —— 这正是 audit() 必须存在的理由，也是论文里最好用的一个真实例子。
from typing import Any, Dict, List


def compile_boltz2(spec: Dict[str, Any]) -> dict:
    """返回 Boltz-2 YAML restraints 结构（contact）。"""
    restraints = {"contact": []}
    skipped = []
    for t in spec["terms"]:
        if t["type"] != "distance_bound":
            skipped.append(t["id"]); continue
        s1, s2 = t["selectors"]
        restraints["contact"].append({
            "atom1": {"entity": 0, "chain": s1["chain"], "residue": s1["resIndex"],
                      "name": s1.get("atomName", "CA")},
            "atom2": {"entity": 0, "chain": s2["chain"], "residue": s2["resIndex"],
                      "name": s2.get("atomName", "CA")},
            "max_distance": t["params"]["max"],
            "term_id": t["id"],
        })
    # 路由层强制模型版本，防止 Boltz-1 静默丢约束
    meta = {"must_use_model": "boltz2", "skipped_ids": skipped}
    return {"restraints": restraints, "run_meta": meta}


def audit_boltz2(response_json: Dict[str, Any], spec: Dict[str, Any]) -> List[Dict[str, Any]]:
    submitted = {t["id"] for t in spec["terms"] if t["type"] == "distance_bound"}
    used_model = response_json.get("model", "")
    applied = {c.get("term_id") for c in response_json.get("contacts_applied", [])}
    out = []
    for tid in submitted:
        if used_model != "boltz2":
            out.append({"termId": tid, "status": "dropped",
                        "evidence": f"engine ran {used_model!r}, not boltz2 — contact restraints silently ignored"})
        else:
            out.append({"termId": tid, "status": "applied" if tid in applied else "dropped",
                        "evidence": "boltz2 applied" if tid in applied else "no receipt"})
    return out
