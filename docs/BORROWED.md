# BORROWED —— 应抄尽抄清单

文档点名的 20+ 项目，逐项给出**处置（买/接/抄/观察/基线）+ 许可 + 接入层 + 链接**。
原则（文档 §7）：**其余全部买、接、抄；团队 100% 投在 L1 契约层 + 脊柱上。**
诱惑警告：别全接。先用 Boltz-2 / Chai-1 / OpenFold3 三个引擎把契约跑穿。

## 结构预测基座（L0 后端候选）

| 项目 | 处置 | 许可 | 接入 | 链接 / 说明 |
|---|---|---|---|---|
| Boltz-1 / **Boltz-2** | **直接接入（主后端）** | MIT | L0 | Boltz-2 联合建模结构+亲和力，接近 FEP 精度但快 ≥1000×；distance restraints 承接 GuidancePotentialSpec。⚠️ 必须 `--model boltz2`，否则 contact 约束被 Boltz-1 静默忽略（→ audit 的活教材）。 |
| **Chai-1** | 直接接入（注意非商用） | 权重非商用 | L0 | 多模态（蛋白/小分子/DNA/RNA/糖基化），单序列超过 ESMFold；表位/交联约束作 prompt。商用场景路由层自动降级。 |
| **Protenix** | 接入，难例路由 | Apache-2.0 | L0 | 同预算下宣称超过 AF3；抗原-抗体难例走 inference-time 扩展采样；`infer_json` contact 数组 1:1 直译。 |
| **OpenFold3** | 接入，许可兜底 | Apache-2.0 | L0 | AF3 逐比特复现目标，许可最干净，商用合规底座；无原生距离约束 → 走 resTrain。 |
| **resTrain** | **抄其机制（关键 prior art）** | 见仓库 | L0 | [clami66/resTrain] 偏置 pair representation 注入距离先验，AF2/OpenFold3 已验证。FLORA 不重造机制，只重造协议。 |
| ESM3 / ESM Cambrian | 接入，特征层 | esm3-open MIT；大模型非商用 | L0 | 多模态生成式蛋白模型（98B）；SDK 迁至 Biohub/esm。结构感知 embedding。 |
| **SaProt** | 接入，特征层 | 见仓库 | L0 | 结构感知词表 PLM（序列+foldseek 3D 字母），供 bio-structure-analyze 交叉验证，补 sequence-only 盲区。 |

## 通用大模型 / 内生基线（对照组）

| 项目 | 处置 | 说明 |
|---|---|---|
| **Calpha** (arXiv:2611.20986) | **仅作基线，不接生产** | 「内生融合」对照组：FoldBench-334 0.808、长链掉点、MMLU-Pro −7.1pp。FLORA 的核心对照 C4 之「为何不用原生」就指向它。 |

## 多 Agent 科研闭环 / 编排（L2/L3，抄不写）

| 项目 | 处置 | 接入 | 抄什么 |
|---|---|---|---|
| **AI co-scientist** (DeepMind) | 接协议 | L3 | 7 agent + 锦标赛式假设进化、异步任务执行 → 作为 L3 的一种策略。 |
| **Robin** (FutureHouse) | 接协议 | L3 | 假设→实验策略→数据分析→后续洞察，2026-05 Nature。最接近 L5/L6 已落地系统。 |
| **The Virtual Lab** (Stanford Zou) | 接协议 | L3 | agent「开会」协作设计纳米抗体，ESM+AlphaFold-Multimer+Rosetta，92 个实验验证，Nature 2025。 |
| **EvoScientist** | 接记忆 | L2 | Apache-2.0，EvoMemory 持久研究知识图谱 + 16 skills → 映射到 FLORA 谱系脊柱。 |
| **InternAgent-1.5** (InternScience) | 接记忆/编排 | L2 | 长周期自主发现统一框架，MLEvolve 是 MLEBench 开源 #1。 |
| **Biomni** (Stanford) | 抄工具目录 | L1 | 150 工具/59 数据库/105 软件 → 扩容 CapabilityManifest 的「参考答案」。 |
| **MDCrow** (ur-whitelab) | 接工具 | L0+L1 | LangChain agent 驱动 OpenMM，40 专家工具、25 任务评测 → 映射进 CapabilityManifest。 |

## 分子模拟 / 工作流 agent（L0/L2，抄/观察）

| 项目 | 处置 | 说明 |
|---|---|---|
| **NAMD-agent** | 接 | LLM 驱动 MD，不止生成输入文件（RSC Digital Discovery）。 |
| **Molpylot** | 接作 human-in-loop | 同一 live session 暴露结构准备/MD/专家协议/replica 感知分析，直击「agent 在科学家环境外生成脚本、难核查」。 |
| **MD-LLM-2** (Cambridge) | 观察/试点 | arXiv 2610.10879，轨迹级先验，暂不进生产。 |

## 评测 / 文献底座（评测层）

| 项目 | 处置 | 说明 |
|---|---|---|
| **ScienceAgentBench** (OSU-NLP) | **作门禁基准** | 102 任务/44 论文/4 学科，「先按任务严格评测，再谈端到端自动化」——FLORA 的 G2/G3 对标它。 |
| **PaperQA2** (Future-House) | 直接接入 | 高精度科学文献 RAG，Robin 的文献底座，也是 FLORA 的先验抽取底座。 |

## 相邻（非直接抄，记录来源）

| 项目 | 说明 |
|---|---|
| **CytoBridge** ([zhenyiizhang/CytoBridge]) | Zihan Wang（北大）方向：单细胞/空间转录组快照重构连续细胞动态。与 Calpha 作者名单不重合，仅作「动态虚拟细胞」邻域参考。 |

## 本枢纽自有（FLORA 复用）

| 仓库 | 处置 |
|---|---|
| `bloombloomgarden` | 作为内核：复用 garden_catalog / garden_invoke 双工具模式 + kimi-control 读写隔离。 |
| `TOE-SYLVA` | 形式化脊柱：契约不变量的 Lean 刻画 → 见 `../TOE/`。 |
| `garden-ecosystem` | 可审计证据适配器。 |
| `PFE` | 数值可审计地基。 |

> 任何新项目想进来，先回答：它是引擎（L0）、编排（L2）、协议（L3）还是基准（评测层）？答案决定写哪种适配器。**没有适配器的项目一律不进生产。**
