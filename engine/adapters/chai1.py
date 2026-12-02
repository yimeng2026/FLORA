# adapters/chai1.py  (权重非商用)
# Chai-1：restraint token / experimental restraints。distance_bound → restraint token。
# 支持表位映射、交联质谱等实验约束作为 prompt（conditioning 路线，即 C4 对照）。
# 商用场景自动降级，路由层必须感知许可。
from typing import Any, Dict, List


def compile_chai1(spec: Dict[str, Any]) -> dict:
    tokens = []
    for t in spec["terms"]:
        if t["type"] != "distance_bound":
            continue
        s1, s2 = t["selectors"]
        tokens.append({
            "chain1": s1["chain"], "res1": s1["resIndex"], "atom1": s1.get("atomName", "CA"),
            "chain2": s2["chain"], "res2": s2["resIndex"], "atom2": s2.get("atomName", "CA"),
            "distance": t["params"].get("max"),  # Chai-1 以单边上限距离为主
            "term_id": t["id"],
        })
    return {"experimental_restraints": tokens, "license": "non-commercial"}


def audit_chai1(response_json: Dict[str, Any], spec: Dict[str, Any], commercial: bool = False) -> List[Dict[str, Any]]:
    submitted = {t["id"] for t in spec["terms"] if t["type"] == "distance_bound"}
    applied = {r.get("term_id") for r in response_json.get("restraints_applied", [])}
    out = []
    for tid in submitted:
        if commercial:
            out.append({"termId": tid, "status": "overridden",
                        "evidence": "non-commercial license — route to OpenFold3/Protenix for commercial use"})
        else:
            out.append({"termId": tid, "status": "applied" if tid in applied else "dropped",
                        "evidence": "chai1 restraint token receipt" if tid in applied else "no receipt"})
    return out
