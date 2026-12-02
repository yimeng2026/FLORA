# adapters/openfold3.py  (Apache-2.0，许可最干净，商用合规底座)
# OpenFold3 无原生距离约束接口 —— 走 resTrain 偏置 pair representation，
# 使 distogram 产生目标特征。需二次开发，但许可最干净。
# 依赖：github.com/clami66/resTrain（prior art，见 PREREGISTRATION.md §0）。
from typing import Any, Dict, List

try:
    # resTrain 提供把距离信息注入 pair representation 的通用框架
    from restrain import bias_pair_repr  # type: ignore
    _HAS_RESTRAIN = True
except Exception:
    _HAS_RESTRAIN = False


def compile_openfold3(spec: Dict[str, Any]) -> dict:
    """把 distance_bound 转成 pair-representation 偏置描述（resTrain 风格）。"""
    biases = []
    for t in spec["terms"]:
        if t["type"] != "distance_bound":
            continue
        s1, s2 = t["selectors"]
        biases.append({
            "res1": s1["resIndex"], "res2": s2["resIndex"],
            "target_min": t["params"].get("min"),
            "target_max": t["params"].get("max"),
            "sigma": 1.0 / max(t.get("weight", 1.0), 1e-6),  # 类型化校准后的强度→高斯宽度
            "term_id": t["id"],
        })
    return {"pair_bias": biases, "requires_restrain": not _HAS_RESTRAIN}


def audit_openfold3(response_json: Dict[str, Any], spec: Dict[str, Any]) -> List[Dict[str, Any]]:
    """resTrain 是间接注入：必须确认偏置真的改变了 distogram，否则视作 degraded。"""
    submitted = {t["id"] for t in spec["terms"] if t["type"] == "distance_bound"}
    confirmed = {b.get("term_id") for b in response_json.get("pair_bias_effective", [])}
    out = []
    for tid in submitted:
        out.append({
            "termId": tid,
            "status": "applied" if tid in confirmed else "degraded",
            "evidence": ("distogram shifted for term" if tid in confirmed
                         else "indirect injection not confirmed to affect distogram"),
        })
    return out
