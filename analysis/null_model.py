"""
匹配随机零模型 C2 —— 实现预注册 §3 的 M1–M6。
关键: i',j' 的抽取不参照任何结构信息，只参照 C1 的序列间隔经验分布。
这是分离「约束提供信息」与「约束仅限制搜索空间」的唯一手段，全文最关键的方法学细节。
"""
import numpy as np
from typing import List, Dict


def matched_random(terms: List[Dict], seqlen: int, rng: np.random.Generator,
                   bandwidth: int = 4, max_tries: int = 1000) -> List[Dict]:
    seps = np.array([abs(t["i"] - t["j"]) for t in terms], dtype=float)
    existing = {(t["i"], t["j"]) for t in terms}
    out, n_resample = [], 0
    for t in terms:
        placed = False
        for _ in range(max_tries):
            # M3: 序列间隔从 C1 经验分布抽样 + 带宽扰动
            sep = int(round(rng.choice(seps) + rng.integers(-bandwidth, bandwidth + 1)))
            sep = max(1, min(seqlen - 1, sep))
            i = int(rng.integers(1, seqlen - sep + 1))
            j = i + sep
            if (i, j) in existing:  # M6: 排除与 C1 重叠
                n_resample += 1
                continue
            # M2/M4: min/max/weight 原样保留 → 自动匹配
            out.append({**t, "i": i, "j": j})
            existing.add((i, j)); placed = True; break
        if not placed:
            raise RuntimeError(f"无法为 term {t.get('id')} 找到匹配位置")
    if terms and n_resample / len(terms) > 0.15:
        print(f"[warn] 重抽率 {n_resample/len(terms):.1%}，C1 约束可能过密，需报告")
    return out


def cross_protein_null(c1_terms: List[Dict], donor_len: int, acceptor_len: int,
                       rng: np.random.Generator) -> List[Dict]:
    """C3: 把 C1 从供体蛋白映射到长度匹配的受体蛋白，保持相对位置比例。
    用途：若 C3 也能提升 TM（和 C1 差不多），说明测到的不是「信息」，而是「任何蛋白样约束都行」。"""
    scale = acceptor_len / max(donor_len, 1)
    out = []
    for t in c1_terms:
        i = max(1, round(t["i"] * scale)); j = min(acceptor_len, round(t["j"] * scale))
        out.append({**t, "i": i, "j": j})
    return out
