"""
selftest_pipeline.py —— 端到端管线自检（不依赖 LLM / 不跑折叠引擎）

在真晶体结构上验证 FLORA 方法学核心可运行：
  几何催化簇提取 -> C1 oracle + decoy -> C2 匹配随机零模型 -> score -> 统计层。
依赖同一份 geometry.py / null_model.py / stats.py，即 pilot 用的就是这套底层。

PASS 条件（诚实）：>=2 个靶点产出 gold 且 C1 精度严格优于 C2，且统计函数返回自洽结果。
"""
import argparse, json
import numpy as np
import pandas as pd

from geometry import geometry_catalytic_pairs
from null_model import matched_random, cross_protein_null
from stats import paired_test, dose_response, benjamini_hochberg

TARGETS = [("1s0q", "trypsin"), ("1sca", "subtilisin"), ("1btl", "tem1"), ("1ea4", "ache")]


def score(terms, gold, tol=1.0):
    tp = fp = 0
    for t in terms:
        i, j = min(t["i"], t["j"]), max(t["i"], t["j"])
        g = gold.get((i, j))
        if g is None:
            fp += 1
        elif t["params"]["min"] - tol <= g <= t["params"]["max"] + tol:
            tp += 1
        else:
            fp += 1
    return tp / max(tp + fp, 1), tp / max(len(gold), 1), tp, fp


def oracle_terms(gold, seqlen, rng, n_decoys=3):
    terms = [
        {"id": f"T-oracle-{k}", "type": "distance_bound", "i": a, "j": b,
         "params": {"min": round(d - 0.6, 2), "max": round(d + 0.6, 2)},
         "precisionClass": "exact", "weight": 1.0}
        for k, ((a, b), d) in enumerate(gold.items())
    ]
    for k in range(n_decoys):  # 断开的随机对，期望 fp（验证 precision 惩罚）
        i = int(rng.integers(1, max(2, seqlen - 30))); j = i + int(rng.integers(20, 30))
        if (min(i, j), max(i, j)) in gold:
            continue
        terms.append({"id": f"T-decoy-{k}", "type": "distance_bound", "i": i, "j": j,
                      "params": {"min": 2.0, "max": 4.0}, "precisionClass": "exact", "weight": 1.0})
    return terms


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/pdb")
    args = ap.parse_args()
    rng = np.random.default_rng(42)
    rows = []
    for pid, name in TARGETS:
        try:
            gold, seqlen, chain = geometry_catalytic_pairs(f"{args.data}/{pid}.cif")
        except Exception as e:
            print(f"[skip] {pid}: {e}"); continue
        if len(gold) < 2:
            print(f"[warn] {pid}: 几何催化簇不足 ({len(gold)})"); continue
        c1 = oracle_terms(gold, seqlen, rng)
        p1, r1, tp1, fp1 = score(c1, gold)
        c2 = [score(matched_random(c1, seqlen, np.random.default_rng(1000 + k)), gold) for k in range(20)]
        p2 = float(np.mean([s[0] for s in c2]))
        rows.append(dict(target=f"{name}_{pid.upper()}", chain=chain, seqlen=seqlen, gold=len(gold),
                         n_c1=len(c1), tp=tp1, fp=fp1, prec_c1=round(p1, 3), rec_c1=round(r1, 3),
                         prec_c2=round(p2, 3), ratio_prec=round(p1 / max(p2, 1e-9), 2),
                         n_c3=len(cross_protein_null(c1, seqlen, max(seqlen // 2, 30), rng))))
    df = pd.DataFrame(rows)
    df.to_csv("selftest_results.csv", index=False)
    print(df.to_string(index=False))

    T = len(df)
    if T:
        dtm_c1 = np.full(T, 0.05); dtm_c2 = np.random.default_rng(0).normal(0.0, 0.02, (T, 20))
        pt = paired_test(dtm_c1, dtm_c2)
        # 真正的剂量响应曲线：n 递增、ΔTM 随之上升（合成，验证函数而非结论）
        n = np.arange(1, 13) * 10; y = 0.0015 * n + np.random.default_rng(1).normal(0, 0.004, n.size)
        dr = dose_response(n, y)
        rej = benjamini_hochberg([0.001, 0.04, 0.06, 0.2])
        print("\n[stats] paired_test:", json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in pt.items()}))
        print("[stats] dose_response:", json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in dr.items()}))
        print("[stats] BH reject:", rej.tolist())
        stats_ok = pt["passed"] and dr["monotonic"] and bool(rej[0])
    else:
        stats_ok = False

    geo_ok = T >= 2 and bool((df.prec_c1 > df.prec_c2).all()) and bool((df.rec_c1 > 0).all())
    print(f"\n覆盖靶点={T}/{len(TARGETS)}  median(ratio_prec)={df.ratio_prec.median() if T else 0:.2f}")
    print("SELFTEST PASS" if (geo_ok and stats_ok) else "SELFTEST INCOMPLETE")
