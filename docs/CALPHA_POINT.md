# CALPHA 点 —— FLORA 的差异化内核

## 一句话

> 真正的空白不是「又一个折叠模型」，而是**把「语言推理」编译成「去噪过程中可微的势能场」**，
> 并且**用可证伪协议证明它真的注入了信息**。这是全系统唯一值得从零写的算法部分——本质是**翻译 + 审计**，不是新引擎。

## 五条技术路线的取舍（Calpha 的定位）

| 路线 | 代表 | 改 LLM 权重？ | 结构来源 | 科研闭环 |
|---|---|---|---|---|
| 内生融合 | **Calpha** | 是（MMLU-Pro −7.1pp） | 自带结构头 | 否，仅 L1 |
| 蛋白专属多模态基座 | ESM3 | 不适用 | 自带 | 部分 |
| 专用折叠 + 可控约束 | Boltz-2 / Chai-1 / Protenix | 否 | 自带 | 否 |
| 通用 LLM + 外部工具编排 | Robin / Biomni / Virtual Lab / MDCrow | 否 | 外部 | 是（到实验+分析） |
| LM 直接生成物理轨迹 | MD-LLM-2 | 否 | 自回归轨迹 | 否 |

**判断**：Calpha 自己的数字说明「内生折叠」是精度与通用性的此消彼长（短链打平、长链 −0.044～−0.16、通用 −7pp）。
FLORA 押的是**第四、五路线之间的中间层**——没人占住的位置。

## 与 Calpha 相比，FLORA 更强 / 不等价的地方

**更强：**
- **零通用能力退化**：不改权重，通用推理 100% 保留（Calpha −7.1pp）。
- **精度上限更高**：直接调 ESMFold(0.870)/Boltz-2，不经 LLM 隐状态折损。
- **几何零幻觉**：距离/朝向/接触面全部由 `analyze_validate.py` 精确算出。

**不等价的诚实标注：**
- Calpha 的 0.808 是「LLM 残基状态直接喂头」的结果；FLORA 换的是**精度上限 + 通用性保留**，不是同一赛道对打。
- 外部工具模式下，语言推理不能在反向传播层面直接引导结构头去噪——只能靠**显式的势能编译 + 中途重采样**逼近。

## 四个真正的科学难题（论文的骨头）

1. **信息性 vs 正则化不可分离** ⭐核心：加任何约束都可能提升 TM，因为约束本身减少了搜索空间。
   解法 = **C2 匹配随机零模型**（见 `../analysis/null_model.py`、`../PREREGISTRATION.md` §3）。不排除这一点，审稿人一句 "how do you know it's not just restricting the search space?" 就终结论文。
2. **约束强度没有原理性设定**：LLM 给 confidence，物理要 weight(kcal/mol)。
   解法 = **按类型校准**（H-bond/disulfide/covalent/hydrophobic/catalytic 各搜 w，验证集上最大化 ΔTM 后冻结）——这本身就是一个 method figure。
3. **语言先验是度量的有损投影**："interacts with" 可能是 4 Å 也可能 40 Å。
   解法 = term 必须带 `precisionClass`，`vague` 只作软约束且权重压到 1/5，**在 G0 契约层强制**（`engine/bio-guidance.ts` R2），不交给 LLM 自觉。
4. **引导梯度与学到的速度场对抗**：加的梯度可能与 v_θ 夹角 >90°，此时是拖拽不是引导。
   解法 = 监控 `cos(∇E_guidance, v_θ)`，连续多检查点负相关即标 `fighting` 降权触发路由（`contracts/restraint-adapter.ts` FightingRecord）。**一份数据两用**：既是安全边界，也是失败归因信号。

## 引导的「安全边界」三条硬约束

1. **只在物理先验明确的区间施压**（氢键网络、催化三联体、二硫键、已知表位）；模糊推断一律降权为软约束。
2. **势能权重与置信度绑定**，全局 `guidanceScale` 随轮次衰减（cosine_warmup → late_stage），后期让物理接管。
3. **每轮必须做无引导对照 C0**：同输入跑一次纯引擎基线，若引导版系统性劣于基线，该 term 立即标可疑并回滚。**不能省。**

## prior art 提醒（新颖性必须搬家）

**resTrain**（[clami66/resTrain]，bioRxiv 2026-07）已把「距离信息注入 AF 类预测器」做通并开源。
所以：

| 不能再说 | 必须改说 |
|---|---|
| 「首次把距离信息注入折叠模型」 | 首次把 LLM 从文献抽取的先验，经类型化校准与可证伪协议，编译为引导 |
| 「我们有一个引导机制」 | 我们有一个能判定引导是否真有效的协议（C2 匹配随机零模型） |
| 「引导能提升精度」 | 引导在排除正则化混淆后仍提升精度，且失败可归因 |

好消息：resTrain 证明机制可行，**FLORA 不赌机制，只赌协议**。坏消息：必须在审稿人之前自己说出来——已写进 `../PREREGISTRATION.md` §0。

---

## 附：Calpha 仓库实测核查（2026-12-02，直接从 `yliust/Calpha` 的 `results/*.json` 读取，不再"存疑"）

> 之前本文引用的 Calpha 数字因 arXiv 403 只能标"存疑"。现从仓库公开结果文件**逐条核实**，并区分"已核实 / 仍不可核"。

**架构（README 核实）**：Qwen3.5-9B + 冻结 ESM2-3B 逐残基特征 → 8.4M 参数 conditioning front-end → **冻结 SimpleFold-3B flow-matching 头**；`<structure>` token，同一次前向内出结构、**无工具调用**。需 ~48GB 单卡、Linux、Py3.12、CUDA12。许可 **Apache-2.0**；权重在 HF `liuyong9975/Calpha`（ESM2-3B/SimpleFold-3B 不重分发）。

**已核实的 TM（overall）**：CAMEO2025 **0.900**(n=200) ｜ FoldBench334 **0.8075**(n=334) ｜ CASP16 **0.6346**(n=155)。

**关键对照（paired delta + bootstrap CI + 显著性，均核实）**：

| 比较 | FoldBench delta | 95%CI | 显著 | 含义 |
|---|---|---|---|---|
| Calpha vs **ESMFold** | **−0.0617** | [−0.080,−0.043] | ✓ | 确实低于 ESMFold（长链更差，no_family −0.041） |
| Calpha vs **head_only_control**（同头、无 LM） | **−0.0141** | [−0.028,+0.0005] | ✗ | **加 LM 不比裸结构头更好**（README 自承） |
| Calpha vs **calpha_token**（去掉 `<structure>` token） | **+0.1472** | [0.130,0.165] | ✓ | token 机制是命门，去掉就塌 |
| **random_walk**（负对照）CASP16 | TM 0.1386 | — | — | 协议下界 |

**仍不可核（诚实标注）**：MMLU-Pro 的 **−7.1pp**（通用能力退化）在仓库里**只有 baseline**（qwen3_4b_base 0.117 / invalid 0.80、biomatrix_4b 0.131），**没有 calpha-vs-base 的 MMLU 差值文件** → −7.1pp 仅见于 arXiv 全文，本机 403，**继续标"存疑"**，不作为既定事实。

**multisample 审计（与 FLORA 的 null 直接同构，已核实）**：CASP16 跑 16 样本——
`single 0.6346 ｜ sample_mean 0.6329 ｜ best-of-16 oracle 0.6792(+0.045) ｜ medoid 选择 0.6418(+0.007)`。
即：**单样本数字有噪声，oracle 上限比单样本高 0.045，但一个有原则的选择器(medoid)只拿到其中 16%**。这与 FLORA 引擎 A/B 里"单种子 3.48 看着成功、多种子一平均塌回噪声"**完全同构**——是 FLORA"多种子+可证伪"主张的**独立外部佐证（先验 art）**。

## 从 Calpha 仓库"真正可借鉴"的具体资产（之前只概念对标，未落地，现补）

| 资产 | 来源 | FLORA 怎么用 |
|---|---|---|
| **对照电池** head_only / random_walk / ideal_helix / nearest_training_structure / token·joint 消融 | `results/scores/*` | FLORA benchmark 标配：C0(无引导)+C2(匹配随机)+**head-only 等价**+**random-walk 等价**+**native/ideal 上界**，缺一个对照就不算可证伪 |
| **multisample + medoid/oracle 选择** | `results/multisample/*` | 直接采纳为 FLORA 生死判据的统计骨架（并引用为"多种子审计"先验，不宣称首创） |
| **paired-delta + bootstrap CI + win-rate + significance** 报告格式 | `src/calpha/eval/{metrics,compare}.py` | FLORA `analysis/stats.py` 对齐同一套输出（含 win-rate 与显著性旗标） |
| **现成基准** CAMEO2025 / CASP16 / FoldBench334（parquet + subset180） | `benchmarks/*` | FLORA 用它们当靶点底座，替代"手挑 20 酶"，样本量与可比性立刻达标 |
| **"conditioning 前端→冻结头"注入范式** | `src/calpha/{structure_head,conditioning}.py` | 作为"注入已训练模型"的**第二条 prior art**（与 resTrain 并列）引用 |

**净结论**：FLORA 相对 Calpha 的差异化**依然成立且更硬**——Calpha 自己用 head_only_control 证明"LM 目前不加信息"，用 multisample 证明"单样本不可信"。这两点恰好把 FLORA 的定位（**先验是否注入信息要靠匹配零模型判定；任何结论要多种子审计**）从"我们的主张"升级为"**连 Calpha 的数据都支持的领域共识**"。
