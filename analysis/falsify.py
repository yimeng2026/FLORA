#!/usr/bin/env python3
"""
falsify.py —— FLORA 可证伪审计协议（可复用、可自检、零 GPU）

这是 FLORA 在"语言先验引导折叠"被证伪后**唯一站得住的资产**：一套把任何
"C1(先验约束) vs C2(匹配随机) vs C0(无约束)" 实验判成 PASS / FAIL / KILL 的协议。

四条硬规则（缺一即可能被噪声骗过）：
  R1 多种子：n_seeds < SEED_MIN 直接判 INSUFFICIENT_SEEDS，不给 PASS（拦单样本假阳性）。
  R2 匹配随机零模型：效应必须是 C1 优于 C2，不是优于"什么都不做"。
  R3 配对 bootstrap + BH：跨靶点做 Benjamini-Hochberg 多重校正，控假阳率。
  R4 整数 KILL 判据（对齐 TOE/Contracts.lean 的 enginePass）：定点×100，
     要求 100*C2 >= 100*C1 + 100*margin 且 bootstrap CI 下界 > 0。

用法：
  python falsify.py --selftest                 # 跑内置三例自检（真效应/零效应/单种子）
  python falsify.py --csv results.csv          # 用真实 per-seed 数据判读
CSV 列：target,cond(C1|C2|C0),seed,dist
"""
import sys, argparse, math
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
import numpy as np

SEED_MIN = 3
MARGIN = 0.20      # Å：C1 至少比 C2 小这么多才算"有效"
ALPHA = 0.05
NBOOT = 5000

def _boot_paired(c1, c2, nboot=NBOOT, seed=0):
    """配对 bootstrap：返回 (mean(c2-c1), CI下界, 单侧p)。c1,c2 同长观测向量。"""
    rng = np.random.default_rng(seed)
    n = len(c1)
    diff = np.empty(nboot)
    for b in range(nboot):
        idx = rng.integers(0, n, n)
        diff[b] = (c2[idx] - c1[idx]).mean()
    lo = np.percentile(diff, 100 * ALPHA)        # 单侧 5% 下界
    p = (np.sum(diff <= 0) + 1) / (nboot + 1)    # 单侧 p：效应<=0 的比例
    return diff.mean(), lo, p

def falsify_target(name, c1, c2, c0, margin=MARGIN):
    """单靶点判读。c1/c2/c0 为各 seed 的均值数组（同长）。"""
    n1, n2, n0 = len(c1), len(c2), len(c0)
    ns = min(n1, n2, n0)
    if ns < SEED_MIN:
        return dict(target=name, verdict="INSUFFICIENT_SEEDS", n_seeds=ns,
                    mean_c1=round(float(np.mean(c1)),3) if n1 else None,
                    mean_c2=round(float(np.mean(c2)),3) if n2 else None,
                    mean_c0=round(float(np.mean(c0)),3) if n0 else None,
                    diff=None, ci_lo=None, p=None)
    m = min(n1, n2)
    eff, lo, p = _boot_paired(np.asarray(c1[:m], float), np.asarray(c2[:m], float))
    c1m, c2m = float(np.mean(c1)), float(np.mean(c2))
    # R4 整数 KILL 判据（定点×100，对齐 Lean enginePass）
    kill_int = int(round(c2m*100)) >= int(round(c1m*100)) + int(round(margin*100))
    passed = (eff > 0) and (lo > 0) and kill_int and (c1m < c2m)
    return dict(target=name, verdict="PASS" if passed else "FAIL",
                n_seeds=ns, mean_c1=round(c1m,3), mean_c2=round(c2m,3),
                mean_c0=round(float(np.mean(c0)),3), diff=round(eff,3),
                ci_lo=round(lo,3), p=round(p,4))

def falsify_precision(pairs):
    """precision 模式：pairs=[(target, prec_c1, prec_c2)]，配对 bootstrap 判 C1 是否显著优于 C2。
    用于残基对层（指标是 precision 而非距离）。PASS 条件：(prec_c1-prec_c2) 的 bootstrap CI 下界 > 0。"""
    c1 = np.array([p[1] for p in pairs], float)
    c2 = np.array([p[2] for p in pairs], float)
    n = len(c1); rng = np.random.default_rng(0); diff = np.empty(NBOOT)
    for b in range(NBOOT):
        idx = rng.integers(0, n, n)
        diff[b] = (c1[idx] - c2[idx]).mean()
    lo = float(np.percentile(diff, 100*ALPHA))
    p = float((np.sum(diff <= 0) + 1) / (NBOOT + 1))
    return dict(n_targets=n, mean_c1=round(float(c1.mean()),3), mean_c2=round(float(c2.mean()),3),
                diff=round(float((c1-c2).mean()),3), ci_lo=round(lo,3), p=round(p,4),
                verdict="PASS" if lo > 0 else "FAIL")

def benjamini_hochberg(pvals, alpha=ALPHA):
    """返回每个假设是否拒绝(=效应显著)。pvals 与靶点顺序一致。"""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    reject = [False]*m
    thresh_hit = False
    for rank, i in enumerate(order, start=1):
        if pvals[i] <= (rank/m)*alpha:
            thresh_hit = True
        if thresh_hit:
            reject[i] = True
    # 修正：BH 是"最大满足阈值的 rank 及以下全部拒绝"
    maxrank = 0
    for rank, i in enumerate(order, start=1):
        if pvals[i] <= (rank/m)*alpha:
            maxrank = rank
    reject = [False]*m
    for rank, i in enumerate(order, start=1):
        if rank <= maxrank:
            reject[i] = True
    return reject

def run_protocol(targets):
    """targets: list of falsify_target 结果。做 BH 后给最终 G1 决策。"""
    ps = [t["p"] for t in targets if t["p"] is not None]
    idx = [i for i,t in enumerate(targets) if t["p"] is not None]
    if ps:
        rej = benjamini_hochberg(ps)
        for k,i in enumerate(idx):
            targets[i]["bh_reject"] = rej[k]
    for t in targets:
        if t["verdict"] == "PASS":
            t["final"] = "PASS" if t.get("bh_reject", True) else "FAIL (BH 校正后不显著)"
        else:
            t["final"] = t["verdict"]
    npass = sum(1 for t in targets if t["final"] == "PASS")
    overall = "G1 PASS" if npass > 0 else "G1 KILL (null)"
    return overall, targets

# ---------- 自检：证明工具"能检出真效应、也能证伪假阳性、还拦得住单种子" ----------
def selftest():
    rng = np.random.default_rng(42)
    # 例1：真效应（C1 明显小于 C2/C0，5 seeds）→ 期望 PASS
    t1 = dict(target="true_effect",
              c1=list(rng.normal(3.5,0.08,5)), c2=list(rng.normal(4.2,0.08,5)),
              c0=list(rng.normal(4.2,0.08,5)))
    # 例2：零效应（C1≈C2，复刻引擎层实测）→ 期望 FAIL
    t2 = dict(target="null_engine",
              c1=[4.13,4.16,4.11], c2=[4.11,4.08,4.14], c0=[4.17,4.15,4.19])
    # 例3：单种子（只有1个样本的真效应）→ 期望 INSUFFICIENT_SEEDS
    t3 = dict(target="single_seed", c1=[3.48], c2=[4.15], c0=[4.16])
    res=[]
    for d in (t1,t2,t3):
        r=falsify_target(d["target"], d["c1"], d["c2"], d["c0"])
        res.append(r)
    overall,res = run_protocol(res)
    print("=== falsify.py selftest ===")
    for r in res:
        print(f"  {r['target']:14s} -> {r['final']:28s} (n_seeds={r['n_seeds']}, "
              f"C1={r['mean_c1']}, C2={r['mean_c2']}, diff={r.get('diff')}, p={r.get('p')})")
    print(f"  overall: {overall}")
    # 断言：三例分别 PASS / FAIL / INSUFFICIENT_SEEDS
    assert res[0]["final"]=="PASS", "真效应必须 PASS"
    assert res[1]["final"].startswith("FAIL"), "零效应必须 FAIL"
    assert res[2]["final"]=="INSUFFICIENT_SEEDS", "单种子必须被拦"
    print("  SELFTEST PASS ✓ （真效应检出 / 零效应证伪 / 单种子拦截 全部正确）")
    return 0

def load_csv(path):
    from collections import defaultdict
    data=defaultdict(lambda: defaultdict(list))
    import csv
    with open(path) as f:
        for row in csv.DictReader(f):
            data[row["target"]][row["cond"]].append(float(row["dist"]))
    out=[]
    for tgt,cd in data.items():
        out.append(falsify_target(tgt, cd.get("C1",[]), cd.get("C2",[]), cd.get("C0",[])))
    return out

def pilot_demo():
    """用真实记录的残基对层 pilot 数据跑同一协议 → 期望 PASS（与引擎层 FAIL 两头闭合）。"""
    # 来自 analysis/pilot_real_results.csv（gpt-5.4，真 LLM+真 PDB 几何金标准）
    pairs = [("trypsin", 0.857, 0.0), ("subtilisin", 1.0, 0.0), ("tem1", 1.0, 0.0)]
    r = falsify_precision(pairs)
    print("=== falsify.py pilot (residue-pair level) ===")
    print(f"  {r['n_targets']} targets | mean C1={r['mean_c1']} vs C2={r['mean_c2']} | "
          f"diff={r['diff']} CI_lo={r['ci_lo']} p={r['p']} -> {r['verdict']}")
    assert r["verdict"] == "PASS", "残基对层真信号必须 PASS"
    print("  对比：引擎几何层 falsify 判 FAIL/KILL（见 selftest null_engine）")
    print("  审计闭环：同一协议在真信号处 PASS、在噪声处 FAIL ✓")
    return 0

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--selftest",action="store_true")
    ap.add_argument("--pilot",action="store_true")
    ap.add_argument("--csv")
    a=ap.parse_args()
    if a.selftest:
        return selftest()
    if a.pilot:
        return pilot_demo()
    if a.csv:
        res=load_csv(a.csv)
        overall,res=run_protocol(res)
        for r in res:
            print(r)
        print("overall:",overall)
        return 0
    print(__doc__)
    return 0

if __name__=="__main__":
    sys.exit(main())
