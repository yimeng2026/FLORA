# FLORA 可证伪 Benchmark —— "单种子骗过你，多种子揭穿你"

> 一页看懂：为什么"语言先验约束能引导折叠引擎"这种结论，**没有审计协议就会把噪声当成果发出去**。

## 这是什么

一个**零依赖、零 GPU、可离线复现**的教学 benchmark，用 FLORA 引擎层 A/B 的**真实记录数据**演示一个可证伪协议如何当场抓住假阳性。

```
benchmark/
├── README.md            # 本文件
├── flip_demo.py         # 纯标准库脚本，直接跑，打印"翻转"
└── recorded_results.csv # 真实记录（单种子 vs 多种子）
```

## 30 秒跑起来

```bash
cd benchmark
python flip_demo.py
```

输出（节选）：

```
靶点 trypsin:
  单种子  C1=3.48  C2=4.15  C0=4.16  -> PASS (约束有效)
  多种子  C1=4.13  C2=4.11  C0=4.17  -> FAIL (约束无效)
  ⚠ 翻转：单种子给出假阳性，多种子揭穿它
```

## 实验设定（引擎层 A/B）

- **引擎**：开源 Boltz-2（MIT），单序列模式（`msa: empty`），让 C1/C2/C0 之间**唯一差别是约束**。
- **C1**：把语言先验抽出的**真催化残基对**（UniProt `Active site` 注释：trypsin H/D/S、tem1 S/K/S/E）写成 Boltz `contact` 约束。
- **C2**：**匹配随机零模型**——同数量、随机残基对约束。
- **C0**：无约束基线。
- **指标**：催化残基对之间的**侧链最小重原子距离**（越小=三联体越紧）。
- **判据**：`C1 < C2` ⟹ 先验约束优于随机 ⟹ "引导有效"。

## 结论（诚实）

| 靶点 | 单种子判据 | 多种子判据 | 真相 |
|---|---|---|---|
| trypsin | PASS（3.48<4.15） | **FAIL**（4.13<4.11 不成立） | 单种子是运气 |
| tem1 | PASS（3.59<3.97） | **FAIL**（3.57<3.45 不成立） | 随机 C2 反而更紧 |
| subtilisin | — | — | 无 Active-site 注释，排除 |

**引擎层"语言先验约束引导真引擎收紧催化几何"= 证伪（negative）。** 与 Calpha 自己的 `head_only_control`（加 LM 不加信息，delta −0.014 不显著）、resTrain 边界一致。

## 为什么这反而是 FLORA 的卖点

FLORA 不赌"加约束就折得更好"（已证伪），它赌的是**协议**：
1. **多种子平均** —— 单样本噪声会伪装成效应；
2. **匹配随机零模型 C2** —— 排除"任何约束都因缩小搜索空间而提升"的混淆；
3. **无约束基线 C0** —— 排除"引擎本来就会"的天花板；
4. **append-only 审计 + Lean 形式化 KILL**（见 `../TOE/Contracts.lean` 的 `enginePass/kill_when_no_gain/kill_is_stable`）—— 一旦 C1≥C2，对任何 margin 都判 null，**杜绝事后换种子/换指标翻案**。

这套协议在 FLORA 自己的项目上**第一次就抓住了假阳性**——这就是它相对"再造一个懂结构的模型"的差异化价值。

## 端到端复现（需 GPU）

想从零重跑引擎 A/B（不是本教学包，本包只需 `python flip_demo.py`）：见 `../analysis/boltz_ab_clean.py`，在免费 Colab T4 上整格运行。完整数据与轨迹见 `../docs/PILOT_RESULTS.md` §4.6–4.8。

## 可复用的证伪协议工具

`../analysis/falsify.py` 把上面四条规则做成**可复用、可自检**的协议：输入任意 per-seed 的 C1/C2/C0 距离，输出 PASS/FAIL/KILL（含配对 bootstrap CI + BH 多重校正 + 整数 KILL 判据，对齐 `TOE/Contracts.lean`）。

```bash
python ../analysis/falsify.py --selftest     # 自检：真效应→PASS / 零效应→FAIL / 单种子→INSUFFICIENT_SEEDS
python ../analysis/falsify.py --csv your.csv # 判读你自己的实验
```

这是 FLORA 在"引导折叠"被证伪后**真正留下的东西**：一台能拦住假阳性的审计外骨骼。
