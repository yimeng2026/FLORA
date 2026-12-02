"""
预注册 §5 统计方案。
配对设计（同靶点同 seed）· target-level bootstrap B=10000 双侧 · BH FDR=0.05。
"""
import numpy as np
from scipy import stats


def paired_test(dtm_c1: np.ndarray, dtm_c2_draws: np.ndarray,
                B: int = 10000, margin: float = 0.02, seed: int = 0):
    """
    检验 H2: median_t [ ΔTM_C1(t) - mean_n ΔTM_C2(t,n) ] > margin
    dtm_c1      : shape (T,)    每靶点的 ΔTM(C1) = TM(C1) - TM(C0)
    dtm_c2_draws: shape (T, N)  每靶点 N 次 C2 抽样的 ΔTM
    """
    assert dtm_c2_draws.shape[0] == dtm_c1.shape[0]
    T = len(dtm_c1)
    per_target = dtm_c1 - dtm_c2_draws.mean(axis=1)
    obs = np.median(per_target)
    rng = np.random.default_rng(seed)
    boots = np.array([np.median(rng.choice(per_target, T, replace=True)) for _ in range(B)])
    lo, hi = np.percentile(boots, [2.5, 97.5])
    passed = (obs > margin) and (lo > 0)
    return dict(estimate=float(obs), ci_lo=float(lo), ci_hi=float(hi),
                margin=margin, passed=bool(passed),
                p_le_zero=float((boots <= 0).mean()))


def dose_response(n_terms: np.ndarray, dtm: np.ndarray):
    """H3: 斜率与单调性。C1 单调、C2 平或降 → 支持「用到了信息」。"""
    slope, intercept, r, p, se = stats.linregress(n_terms, dtm)
    return dict(slope=float(slope), r2=float(r ** 2), p=float(p),
                monotonic=bool(np.all(np.diff(dtm[np.argsort(n_terms)]) >= -1e-3)))


def benjamini_hochberg(pvals, fdr=0.05):
    """多重比较校正，返回拒绝原假设的掩码。"""
    p = np.asarray(pvals, dtype=float)
    n = p.size
    order = np.argsort(p)
    ranked = p[order]
    thr = fdr * np.arange(1, n + 1) / n
    below = ranked <= thr
    k = np.where(below)[0]
    reject = np.zeros(n, dtype=bool)
    if k.size:
        reject[order[: k.max() + 1]] = True
    return reject
