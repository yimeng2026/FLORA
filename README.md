# FLORA


> [!IMPORTANT]
> **🔒 本仓已归档（只读）** · `Python` · 最后推送 2026-12-03 · 20 次提交 · **地基线 · TOE-SYLVA**
> 内容保留作历史追溯；最新有效版本见 [garden-registry](https://github.com/yimeng2026/garden-registry)。
> 🏠 [账户主页](https://github.com/yimeng2026) ｜ 🗂 [全目录 garden-index](https://github.com/yimeng2026/garden-index) ｜ 📜 [运营登记 garden-registry](https://github.com/yimeng2026/garden-registry)

> *FLORA* · Language-Prior Guided Biomolecular Sampling (LPG-BS)
> 语言先验 → 可微势能 → 可审计采样 的生化科研支柱。

`FLORA` 取自拉丁语「草木 / 花之神」，与 [`TOE-SYLVA`](https://github.com/yimeng2026/TOE-SYLVA)（*sylva*，森林）成对，承 [`bloombloomgarden`](https://github.com/yimeng2026/bloombloomgarden)（千界花园）之「绽」——**森林（形式地基）里开出的、面向生命分子的研究之花。**

FLORA 不是一套新代码，而是一个**可证伪的科研程序 + 可插拔的契约层**：它把「大模型从文献里读出的先验」编译成结构折叠引擎去噪过程中的可微势能场，并用**匹配随机零模型**证明「引导真的注入了信息」而非「仅仅缩小了搜索空间」。

---

## 0. 一句话定位

在千界枢纽里，每个仓库各司其职，FLORA 是**生命科学那根新枝**：

| 仓库 | 角色 | 拉丁/中文 |
|---|---|---|
| [`yimeng2026`](https://github.com/yimeng2026/yimeng2026) | 研究枢纽（总入口） | 一梦 · Hub |
| [`TOE-SYLVA`](https://github.com/yimeng2026/TOE-SYLVA) | 统一场论的形式化地基（Lean） | *sylva* 森林 |
| [`PFE`](https://github.com/yimeng2026/PFE) | 精密拟合工程（数值可审计） | — |
| [`bloombloomgarden`](https://github.com/yimeng2026/bloombloomgarden) | Kimi 驱动的科研编排引擎 | 千界花园 |
| [`garden-ecosystem`](https://github.com/yimeng2026/garden-ecosystem) | 离线优先的可审计证据适配器 | — |
| **FLORA（本仓库）** | **语言先验引导的生化采样程序** | *flora* 草木 |

---

## 0.5 旗舰实证案例：协议如何抓住一个假阳性（2026-12-02）

> 这是 FLORA 目前**最有说服力的一条证据**——而且它是一个 **null**。

在免费 Colab T4 上用开源 **Boltz-2** 跑了引擎层 A/B（单序列模式，让 C1/C2/C0 唯一差别是约束；C1=语言先验催化接触约束，C2=匹配随机约束，C0=无约束）：

| 阶段 | trypsin C1 | C2 | C0 | 读法 |
|---|---|---|---|---|
| **单扩散样本** | **3.48Å** | 4.15 | 4.16 | 看着像成功（C1 明显最小） |
| **3 样本均值±std** | 4.20 | 4.15 | 4.13 | **塌回噪声**：C1 反而最大 |
| **干净复现（修正催化定义，全重跑）** | 4.13 | **4.11** | 4.17 | **C1 仍打不过 C2**；对 C0 仅 0.04Å（噪声级） |

**单种子会把一个纯运气样本当成"语言先验引导有效"发出去。** 多种子 + 修正催化定义后干净复现：`C1<C2` 两靶点均为 **N**（tem1 上随机 C2=3.45 甚至比 C1=3.57 更小）→ 诚实结论：**引擎层"语言先验约束引导真引擎收紧催化几何"被证伪（negative）**。

这恰恰实证了 FLORA 的差异化主张：**它的价值不是"加约束就折得更好"（已证伪），而是"让任何结构结论都必须经预注册 + 多种子 + 匹配零模型 + append-only 审计"**——这套协议在第一时间拦下了它自己项目的假阳性。

该 KILL 判定已用 Lean 形式化（本机 `lean v4.36` 编译通过、0 sorry）：见 [`TOE/Contracts.lean`](TOE/Contracts.lean) 的 `enginePass` / `kill_when_no_gain` / `kill_is_stable`——一旦实测 C1 ≥ C2，对任何 margin 都判 null，**杜绝事后换种子/换指标翻案**。完整数据见 [`docs/PILOT_RESULTS.md`](docs/PILOT_RESULTS.md) §4.6–4.8（§4.8 为权威干净复现）。

---

## 1. 为什么是 FLORA（Calpha 点）

参考基准 [`Calpha`](https://calpha-ai.com)（arXiv:2611.20986）走的是「改通用大模型权重、内生 `<structure>` token」的路线，代价是：长链（300–600 残基）精度掉 −0.044～−0.16，350 题 MMLU-Pro 从 77.4% 掉到 70.3%。**内生融合在 2026 年仍是精度与通用性的此消彼长。**

FLORA 押的不是「再造一个折叠引擎」，而是**没人占住的中间层**：

> 把「语言推理」编译成「去噪过程中可微的势能场」，并用可证伪协议证明它有效。

领域全景核查见 [`docs/CALPHA_POINT.md`](docs/CALPHA_POINT.md)。关键 prior art：**resTrain**（[clami66/resTrain](https://github.com/clami66/resTrain)）已证明「距离信息注入 AF 类预测器」可行——所以新颖性必须搬家到 (N1) 文献先验的类型化校准编译、(N2) 匹配随机零模型协议、(N3) 失败自动归因与谱系。这三条见 [`PREREGISTRATION.md`](PREREGISTRATION.md) §0。

---

## 2. 总体架构：五层 + 一根脊柱

```
┌──────────────────────────────────────────────────────────────┐
│ L3 科研层   研究协议：Robin 闭环 · co-scientist 锦标赛 · Virtual Lab 会议
├──────────────────────────────────────────────────────────────┤
│ L2 编排层   全部可插拔，不自研：swarm/hierarchical · EvoMemory · InternAgent 记忆
├──────────────────────────────────────────────────────────────┤
│ L1 契约层   ★唯一从零构建的资产★  (本仓库 contracts/ + engine/)
│   CapabilityManifest · GuidancePotentialSpec · RestraintAdapter
│   ValidationReport · LineageRecord · EngineRouter
├──────────────────────────────────────────────────────────────┤
│ L0 引擎层   全部外挂，零自研：Boltz-2 / Chai-1 / Protenix / OpenFold3
│   ESM3 / SaProt · OpenMM · RDKit · PaperQA2 · UniProt / RCSB / ChEMBL
└──────────────────────────────────────────────────────────────┘
   ↕ 贯穿全层：谱系脊柱（append-only · content-addressed · 可回放）
   ↕ 由 TOE-SYLVA 提供形式化地基：契约不变量的 Lean 刻画 → 见 TOE/
```

**投入纪律**：L2 编排层不要自研（Robin / co-scientist / EvoScientist 已商品化）。团队 100% 压在 **L1 契约层 + 脊柱**上。

---

## 3. TOE 如何介入（形式化脊柱）

TOE-SYLVA 在 FLORA 里不是「另一个模型」，而是**契约层的可审计地基**：把 L1 schema 的硬不变量——`sequenceHash` 匹配、`rationale` 必填、`vague` 权重上限、`smcCheckpoints` 单调、谱系 append-only——写成 Lean 规格，使「审计」从「跑脚本」升级为「可证明」。详见 [`TOE/README.md`](TOE/README.md) 与 [`TOE/Contracts.lean`](TOE/Contracts.lean)。这与 [`garden-ecosystem`](https://github.com/yimeng2026/garden-ecosystem) 的「离线可审计证据」一脉相承。

---

## 4. 目录结构

```
FLORA/
├── README.md                 # 本文件
├── PREREGISTRATION.md        # G0 预注册（冻结；含 resTrain prior art）
├── contracts/                # L1 契约（四个 schema）
│   ├── guidance-potential-spec.ts
│   ├── restraint-adapter.ts
│   ├── validation-report.ts
│   └── lineage-record.ts
├── engine/                   # 契约落地：类型、编排状态机、Python 可微引导、三引擎适配器
│   ├── bio-guidance.ts       # DSL：大模型 ↔ GPU 引擎的严格契约
│   ├── tools-bio.ts          # bloombloomgarden ToolName 扩展 + garden_catalog 契约
│   ├── folding-loop.route.ts # src/app/api/research/bio-folding-loop 状态机
│   ├── guided_folding.py     # 推理期能量引导 + SMC 重采样 + 局部重绘
│   ├── analyze_validate.py   # 确定性几何解析 + 物理验收（不经 LLM）
│   └── adapters/             # Boltz-2 / Chai-1 / Protenix / OpenFold3(resTrain)
├── analysis/                 # 生死点：两周出信号
│   ├── pilot_constraint_informativeness.py
│   ├── null_model.py         # C2 匹配随机零模型 + C3 跨蛋白
│   ├── stats.py              # 预注册统计方案
│   └── targets.example.tsv
├── TOE/                      # 形式化脊柱（Lean sketch + 说明）
└── docs/                     # 应抄尽抄索引 / 兼容矩阵 / Calpha 点 / 酶靶点卡
    ├── BORROWED.md
    ├── COMPAT_MATRIX.md
    ├── CALPHA_POINT.md
    └── ENZYME_TARGETS.md
```

---

## 5. 数据流（核心机制）

```
文献/用户意图
  ↓  大模型只做一件事：输出 GuidancePotentialSpec（每条 term 必带 rationale + citation + precision_class）
GuidancePotentialSpec        ← 契约层，可序列化 / 版本化 / diff
  ↓  RestraintAdapter.compile()   ← 每个引擎一个适配器
引擎原生约束（Boltz-2 contact / Chai-1 experimental restraint / Protenix infer_json / OpenFold3+resTrain pair 偏置）
  ↓  引擎采样 + SMC 中途重采样 + 掩码局部重绘 + OpenMM 弛豫
结构 + smcTelemetry（每检查点 min/mean 势能）
  ↓  确定性审计（BioPython/NumPy，不经过 LLM）
ValidationReport
  ↓  四级门禁 G0/G1/G2/G3 裁决
通过 → 谱系入库（含失败分支）  |  不通过 → 分级自愈路由 → 回到 compile()
```

**三个决定成败的接口**：
1. `RestraintAdapter.audit()` —— 反向申报每条 term 是否真被引擎采纳（防「引擎悄悄忽略」的静默失败）。
2. `route(task)` —— 按「任务 × 许可 × 难度」三维决策，强制 fallback。
3. **每轮无引导对照 C0** —— 唯一能防止系统自我欺骗的机制。

---

## 6. 生死点与时间窗

> 整套方案的生死只有一个判据：`pilot_constraint_informativeness.py` 的 `median(ratio_prec) ≥ 1.5`。

两周内三种结果：

| 结果 | 含义 | 动作 |
|---|---|---|
| ≥ 1.5 | LLM 抽的约束有真信息 | 进 G2 |
| 1.0–1.5 | 有信息但弱 | 先修 prompt + `precision_class` 过滤再跑；仍不过 → KILL |
| < 1.0 | 不如随机 | 立刻 KILL，转出口 E1，省下 16 个月 |

G2（M4）是唯一的真 Kill 门。M4 之前不投任何资源到工程平台、编排层、多引擎适配。**先跑那 20 个酶，其余都可等。** 完整里程碑/Kill 判据见 [`PREREGISTRATION.md`](PREREGISTRATION.md) §4。

---

## 7. 「应抄尽抄」总则

其余全部 **买 / 接 / 抄**：编排层抄 Robin / co-scientist，记忆层接 EvoScientist，工具目录抄 Biomni，评测对标 ScienceAgentBench，折叠后端用 Boltz-2（MIT）/ Chai-1 / Protenix / OpenFold3，几何注入用 resTrain。逐项「处置 + 许可 + 接入层」见 [`docs/BORROWED.md`](docs/BORROWED.md) 与 [`docs/COMPAT_MATRIX.md`](docs/COMPAT_MATRIX.md)。

**诱惑警告**：别把 20 个项目都接进来。适配器成本线性增长、价值亚线性——先用 3 个引擎（Boltz-2 / Chai-1 / OpenFold3）把契约跑穿，再谈扩展。

---

## 8. 快速开始

```bash
# 0. 自检（不依赖 LLM/GPU，先确认管线在真晶体上跑通 —— 已验证 SELFTEST PASS）
cd analysis
pip install numpy pandas scipy biopython openai
python fetch_targets.py --out data/pdb          # 拉取 1S0Q/1SCA/1BTL/1EA4
python selftest_pipeline.py --data data/pdb     # 几何催化簇 + C2零模型 + 统计层

# 1. 两周出信号（生死点，需 LLM API key）
python pilot_constraint_informativeness.py --targets targets.example.tsv --out pilot_results/

# 2. 外部生物计算微服务（可选，需 GPU）
cd ../engine
uvicorn service:app --port 8100      # 挂载 guided_folding + analyze_validate + adapters

# 3. 接入 bloombloomgarden：把 contracts/ 与 bio-folding-loop 写入 openapi.yaml，
#    运行 node scripts/generate-kimi-operations.mjs 让 garden_catalog 自动发现
```

---

## 9. 许可

FLORA 自身代码以 MIT 授权（见 `LICENSE`）。**注意上游引擎许可分层**：Boltz-2（MIT）/ OpenFold3（Apache-2.0）/ Protenix（Apache-2.0）可商用；Chai-1、ESM3 大模型非商用——`EngineRouter` 必须感知许可，不能靠人记。

---

*森林（SYLVA）立其形，花园（Garden）运其势，草木（FLORA）生其命。*
