#!/usr/bin/env python3
"""
flip_demo.py —— "单种子骗过你，多种子揭穿你" 的最小可复现演示（纯标准库，零依赖、零 GPU）

教学点：同一靶点、同一判据 (C1<C2)，只用 1 个扩散样本会得到"语言先验约束有效"的假阳性；
平均到 3 个样本后效应消失。数据是 FLORA 引擎层 A/B 的真实记录（见 docs/PILOT_RESULTS.md §4.6/§4.8）。

运行：  python flip_demo.py
"""
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")   # 防 Windows GBK 控制台编码报错
except Exception:
    pass

# 真实记录：每个靶点、每个条件，单种子(§4.6) vs 多种子均值(§4.8) 的催化残基对侧链最小重原子距离(Å)
DATA = {
    "trypsin": {
        "single": {"C1": 3.48, "C2": 4.15, "C0": 4.16},   # 1 个扩散样本
        "multi":  {"C1": 4.13, "C2": 4.11, "C0": 4.17},   # 3 样本均值
    },
    "tem1": {
        "single": {"C1": 3.59, "C2": 3.97, "C0": 3.64},
        "multi":  {"C1": 3.57, "C2": 3.45, "C0": 3.63},
    },
}

def verdict(c1, c2):
    """生死判据：语言先验约束(C1) 是否比匹配随机约束(C2) 更收紧催化几何。"""
    return "PASS (约束有效)" if c1 < c2 else "FAIL (约束无效)"

def main():
    print("=" * 64)
    print("FLORA 引擎层 A/B —— 单种子 vs 多种子 翻转演示")
    print("判据: C1(语言先验催化约束) < C2(匹配随机约束) ?")
    print("=" * 64)
    flips = 0
    for tgt, d in DATA.items():
        s, m = d["single"], d["multi"]
        vs, vm = verdict(s["C1"], s["C2"]), verdict(m["C1"], m["C2"])
        print(f"\n靶点 {tgt}:")
        print(f"  单种子  C1={s['C1']:.2f}  C2={s['C2']:.2f}  C0={s['C0']:.2f}  -> {vs}")
        print(f"  多种子  C1={m['C1']:.2f}  C2={m['C2']:.2f}  C0={m['C0']:.2f}  -> {vm}")
        if vs.startswith("PASS") and vm.startswith("FAIL"):
            flips += 1
            print("  [!] 翻转：单种子给出假阳性，多种子揭穿它")
    print("\n" + "=" * 64)
    print(f"结论：{flips}/{len(DATA)} 个靶点在单种子下误判为'有效'，多种子下全部证伪。")
    print("教训：任何'引导有效'的结论必须 (a) 多种子平均 (b) 配匹配随机零模型 C2")
    print("      (c) 配无约束基线 C0 —— 缺一即可能被单样本噪声骗过。")
    print("这正是 FLORA 可证伪审计协议的价值：它拦下了自己的假阳性。")
    print("=" * 64)

if __name__ == "__main__":
    main()
