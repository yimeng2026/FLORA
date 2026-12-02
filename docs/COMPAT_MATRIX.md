# 兼容矩阵：每个项目到底怎么接

（对应设计文档「三、兼容矩阵」。这张表的用法 = 处置 + 接入层。代码映射见 `engine/adapters/`。）

| 项目 | 处置 | 具体动作 | 接入层 | 适配器 |
|---|---|---|---|---|
| bloombloomgarden | 作为内核保留 | 现有 `garden_catalog`/`garden_invoke` 双工具模式，扩展为 L1 契约载体 | L1+L2 | `engine/tools-bio.ts` |
| Boltz-2 | 直接接入 | MIT 主后端；distance restraints 承接 GuidancePotentialSpec（锁 `--model boltz2`） | L0 | `adapters/boltz2.py` |
| Chai-1 | 直接接入（非商用） | 表位/交联约束 → restraint token；商用自动降级 | L0 | `adapters/chai1.py` |
| Protenix | 接入，难例路由 | 抗原-抗体走 inference-time 扩展采样 | L0 | `adapters/protenix.py` |
| OpenFold3 | 接入，许可兜底 | Apache-2.0；无原生约束 → resTrain 偏置 pair repr | L0 | `adapters/openfold3.py` |
| ESM3 / SaProt | 接入，特征层 | 结构感知 embedding 供 `bio-structure-analyze` 交叉验证 | L0 | `engine/_encode` |
| MDCrow | 接入其 40 工具 | 映射进 CapabilityManifest | L0+L1 | （manifest 扩容） |
| NAMD-agent / Molpylot | 接入 | Molpylot 作 human-in-loop 可核查会话层 | L0/L2 | — |
| MD-LLM-2 | 观察/试点 | 轨迹级先验，暂不进生产 | L0 | — |
| Robin | 接入其协议 | 假设→实验策略→分析→后续洞察，声明为研究协议 | L3 | — |
| AI co-scientist | 接入其协议 | 锦标赛式假设进化作为 L3 的一种策略 | L3 | — |
| Virtual Lab | 接入其协议 | 「开会」模式作为多专家协作策略 | L3 | — |
| EvoScientist / InternAgent | 接入记忆 | EvoMemory/记忆模块 → 映射到谱系脊柱 | L2 | `contracts/lineage-record.ts` |
| Biomni | 接入工具目录 | 150 工具/59 数据库扩容 manifest | L1 | — |
| PaperQA2 | 直接接入 | 文献 RAG 底座 | L0 | — |
| ScienceAgentBench | 作门禁基准 | 102 任务/44 论文评测集 | 评测层 | — |
| Calpha | 仅作基线 | 「内生融合」对照组（C4），不接生产 | 对照组 | — |

## 三引擎 RestraintAdapter 映射（接口已核实）

| 引擎 | 许可 | 原生约束接口 | 映射方式 | 已知限制 |
|---|---|---|---|---|
| Protenix | Apache-2.0 | contact 数组（entity/copy/position/atom、min/max_distance） | distance_bound → 1:1 直译，支持 atom 级 | 需通过 `infer_json` 传入 |
| Boltz-2 | MIT | YAML restraints（contact） | distance_bound → contact | Boltz-1 不支持非 6.0 max_distance → **必须 `--model boltz2`** |
| Chai-1 | 非商用 | restraint token / experimental restraints | distance_bound → restraint token | 商用自动降级，路由层感知 |
| OpenFold3 | Apache-2.0 | 无原生距离约束 | 走 resTrain 偏置 pair repr | 需二次开发，但许可最干净 |

> 这张表最重要的一行是 **Boltz 的 `--model boltz2` 强制**：若 CI 里有人用默认参数跑 Boltz-1，contact 约束被静默忽略——这正是 `audit()` 必须存在的理由。
