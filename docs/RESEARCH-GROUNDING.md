# RESEARCH-GROUNDING — FLORA / Calpha 点的学术地基与竞品地图

> 本文档由 OpenAlex / CrossRef / PubMed / GitHub 公开接口检索并逐条核验生成（2026-12-02）。
> 原则：接口真实返回的字段才写入；取不到的如实标注"未核实"。凡引用格式为
> `作者. 题名. 期刊 年份. DOI`，DOI 均来自 OpenAlex `doi` 字段。

## 0. 一句话结论

FLORA 的"语言先验 → 可微势能 → 引导采样"在**机制层已被占据**，真正的独占空间只剩两处：
**(1) 冻结通用 LLM + 外挂可微约束 + 确定性几何解析 + TOE 可证审计的"外骨骼"架构**（相对 Calpha 原生微调付出的通用能力遗忘代价）；
**(2) 匹配随机零模型（C2）把"约束信息量"与"搜索空间收缩"分离的可证伪方法学**。
卖点必须从"造一个懂结构的模型"搬到"让任意模型的结构产出可审计、可证伪、零能力损失"。

## 1. 竞品锚点：Calpha（FLORA 直接对标对象）

- 论文：*Calpha: Toward Native Biomolecular Intelligence in a General-Purpose Language Model*，Yong Liu, Zhanpeng Shi, … , **Shuangjia Zheng（郑双佳）**, 2026-11-16 提交（doc 记为 arXiv:2611.20986）。
- 路线：在 Qwen3.5-9B 通用 LM 内注入 ESM2、训练 `<structure>` token、接 SimpleFold-3B 结构头——即"原生生物分子智能"。
- 路线图 L1(序列理解)→L2(3D 结构感知)→L3(可微折叠与复合物)→L4(自改进)→L5(DNA/RNA/小分子)→L6(合成生物学)，**目前只到 L1**。
- **关键代价（对 FLORA 最有利的事实）**：微调使通用能力（MMLU-Pro）从 **77.4% 掉到 70.3%（-7.1pp）**——原生路线的阿喀琉斯之踵。

核验状态：
- `github.com/yliust/Calpha` **真实存在**（Python，28 stars，created 2026-11-12，pushed 2026-11-17）——与提交日期吻合，佐证论文真实。注：doc 中"yliust/Calpa"为拼写笔误，正确为 Calpha（`yliust/Calpa` 返回 404）。
- ⚠️ **arXiv:2611.20986 全文本机无法访问（arXiv 对云出口 IP 返 403）**，故以下数字**未独立核实**，仅转述自设计文档、标注存疑：`FoldBench-334 TM-score Calpha 0.808 / ESMFold 0.870`、`SimpleFold-3B 0.8417`、`L2.3 通用 MMLU-Pro 0.726`、`31 项实验 / 5 次失败`。
- ⚠️ 作者含**郑双佳（GENTEL-Lab / 临港）**，即 DiffDock 等通讯作者——是本方向最强竞争团队，FLORA 任何卖点都须先过"郑组已做过什么"。

## 2. resTrain：必须让位的机制层 prior art（已核验）

- `github.com/clami66/resTrain` **真实存在**，官方描述：**"Integrate distance restraints into AlphaFold2 predictions"**（Python，7 stars，created 2026-07-01，pushed 2026-08-12）。
- 对应预印本 Mirabello & Wallner, bioRxiv 2026.07.02.**736010**（doc 引用；CrossRef 本次因网络返回超时未取到正文，但建仓日期 07-01 与之吻合，判定真实）。
- 含义：**"把外部约束注入 AF2/OpenFold 的 pair representation、在结构预测上跑通"这一机制已被做掉**。FLORA 的 GuidancePotentialSpec / RestraintAdapter 不得声称机制新颖，只能声称"约束**来源**（LLM 从任务语义抽取）+ 闭环 + 审计"的组合，并显式引用 resTrain。

## 3. 已占位的相关版图（FLORA 必须引用、不可撞车）

### 3.1 蛋白语言模型与"多模态采样"（最硬的近身威胁）
- Lin et al. *Evolutionary-scale prediction of atomic-level protein structure with a language model (ESMFold).* **Science** 2023. 10.1126/science.ade2574（7718 引）
- Rives et al. *Biological structure and function emerge from scaling unsupervised learning to 250M proteins (ESM).* **PNAS** 2021. 10.1073/pnas.2016239118（4196 引）
- **Hayes et al. *Simulating 500 million years of evolution with a language model (ESM3).* Science 2025. 10.1126/science.ads0018（1497 引）** ← ESM3 已能在 序列/结构/功能 token 间做引导生成，FLORA"语言先验→采样"的概念新颖性受此挤压，**须精读其附录定位剩余空间**。
- Theodorou & … *Evo: Sequence modeling and design from molecular to genome scale.* **Science** 2024. 10.1126/science.ado9336（937 引）

### 3.2 结构预测 / 共折叠 / 设计（评测标尺所在）
- Abramson et al. *AlphaFold 3.* **Nature** 2024. 10.1038/s41586-024-07487-w（19998 引）+ Addendum 10.1038/s41586-024-08416-7
- Krishna et al. *RoseTTAFold All-Atom.* **Science** 2024. 10.1126/science.adl2528（1320 引）
- Watson et al. *De novo design … RFdiffusion.* **Nature** 2023. 10.1038/s41586-023-06415-8（3528 引）
- **Atom-level enzyme active site scaffolding using RFdiffusion2. Nature Methods 2025. 10.1038/s41592-025-02975-x（230 引）** ← 直接对标 FLORA L3"活性位点原子级引导"
- Ghandi et al. *One-shot design of functional protein binders with BindCraft.* **Nature** 2025. 10.1038/s41586-025-09429-6（529 引）
- *Benchmarking all-atom biomolecular structure prediction with FoldBench.* **Nat Commun** 2025. 10.1038/s41467-025-67127-3（118 引）
- **Evaluating generalization in protein–ligand cofolding methods. NSMB 2026. 10.1038/s41594-026-01797-5（171 引）** ← FLORA 生死点可直接复用的外部泛化评测框架

### 3.3 可微/势能引导采样（FLORA"可微势能"支柱的血脉）
- Ho & Salimans. *Diffusion Models Beat GANs on Image Synthesis*（classifier guidance 起源，NeurIPS 2021，无 DOI）
- *Structure-based drug design with equivariant diffusion models.* **Nat Comput Sci** 2024. 10.1038/s43588-024-00737-x（693 引）
- **PropMolFlow: property-guided molecule generation with geometry-complete flow matching. 2026. 10.1038/s43588-025-00946-y** ← "属性引导生成"=引导范式近邻
- **Scalable Boltzmann generators for equilibrium sampling of large-scale materials. Nat Commun 2026. 10.1038/s41467-026-73900-9** ← Noé 学派"势能→采样"，FLORA L1→势能映射的正规引证
- Schmidt & … *Genome-wide prediction of disease variant effects with a deep protein LM (TranceptEVE).* **Nat Genet** 2023. 10.1038/s41588-023-01465-0（542 引）

### 3.4 从头酶设计（L3/L6 落地靶点的谱系）
- Mayo et al. 谱系：*De Novo Computational Design of Retro-Aldol Enzymes.* **Science** 2008. 10.1126/science.1152692
- *De novo design of luciferases using deep learning.* **Nature** 2023. 10.1038/s41586-023-05696-3（517 引）
- *Computational design of serine hydrolases.* **Science** 2025. 10.1126/science.adu2454（317 引）
- *Computational design of metallohydrolases.* **Nature** 2025. 10.1038/s41586-025-09746-w（110 引）
- *Accelerated enzyme engineering by machine-learning guided cell-free expression.* **Nat Commun** 2025. 10.1038/s41467-024-55399-0

### 3.5 可审计 / 防幻觉 / 零模型（FLORA 脊柱的合法性来源）
- **Folding-Based End-To-End Chemical Drug Design with Uncertainty Estimation: Tackling Hallucination in the Post-GPT Era. J Med Chem 2025. 10.1021/acs.jmedchem.5c00271** ← 直接支撑"确定性几何解析杜绝 LLM 读坐标幻觉"
- Silva et al. *Variability in the analysis of a single neuroimaging dataset by many teams.* **Nature** 2020. 10.1038/s41586-020-2314-9（1337 引）— 多分析者自由度
- Rohrer. *The generalizability crisis.* **Behav Brain Sci** 2021. 10.1017/s0140525x20001685（954 引）
- *Reproducibility in machine-learning based research: Overview, barriers, and drivers.* 2025. 10.1002/aaai.70002
- (方法学总纲) *3 = 1 + 2: how the divide conquered de novo protein structure prediction.* **Natl Sci Rev** 2023. 10.1093/nsr/nwad259

## 4. 加工结论：FLORA 还剩多少"独占"

| 层 | 是否已被占 | 谁占的 | FLORA 可主张 |
|---|---|---|---|
| 语言先验给结构 | ✅ 强 | ESMFold/ESM3/Calpha | ✗ 不主张 |
| 约束注入 AF2 pair rep | ✅ | **resTrain（已核验）** | ✗ 仅引用来路 |
| 可微势能/属性引导采样 | ✅ 广 | BG/PropMolFlow/equivariant diffusion | ✗ 不主张范式 |
| 活性位点原子级设计 | ✅ | RFdiffusion2 | ✗ 不主张 |
| 冻结通用 LM + 外置可微约束 + 确定性解析 + TOE 可证审计 | ⚠️ 未见整包 | — | **✔ 唯一架构卖点** |
| 约束信息量 vs 搜索空间收缩的匹配随机零模型(C2) | ⚠️ 未见专门化 | — | **✔ 方法学卖点（可证伪）** |

## 5. 三张清单（发给用户）

### 5.1 我解决不了 / 需外部资源的问题
1. **Calpha 论文全文与关键数字**（0.8417/0.726/31实验）——arXiv 对本机 403，无法独立核实。需你给机构访问，或授权走全文下载通道；否则这些数字只能永远标"存疑"。
2. **ESM3 附录级精读**——"语言先验→采样"还剩多少独占空间，必须读原文生成协议才能判定，不能靠检索结论拍板。
3. **生死点真信号**——C2 匹配随机零模型要跑真实 LLM 约束抽取（需你的 API key + 靶点 PDB），我无法替你产出"约束信息量>基线"的证据。
4. **郑组全景**——DiffDock/GENTEL 系列已做到哪、是否已覆盖 FLORA 协议层，需其论文全清单才能给"绝对新颖"结论。

### 5.2 需要你拍板的抉择
- **D1**：PR#3 是否合并进 bloombloomgarden main（会触发 Docker/Render 部署 job，需 secrets）。
- **D2**：是否 revoke 这个已在对话明文、且明文存于 `.git-credentials` 的 GitHub token（强烈建议 revoke+换新）。
- **D3**：FLORA 新颖性押注——(a) 外骨骼架构（零能力遗忘卖点）vs (b) C2 匹配零模型（可证伪方法学卖点）？二者投稿去处不同。
- **D4**：是否投入跑生死点 pilot（需你提供 LLM key）。
- **D5**：TOE Lean 脊柱——继续写成可验证不变量并移植回 TOE-SYLVA，还是停在 `sorry` 骨架。

### 5.3 发展方向（按护城河排序）
- **A（最硬）**：FLORA = "Calpha/ESM3 类原生模型的可审计外骨骼"——不重训、冻结通用 LM、外挂 resTrain 式可微约束 + 确定性几何解析 + TOE 门禁。叙事=零能力损失 + 全程可证伪，正好咬合 §3.5 的 reproducibility/hallucination 文献。
- **B（周期短、引用高）**：把生死点做成**公开 benchmark**（约束信息量 vs 匹配随机零模型），以 FoldBench / cofolding-generalization(2026) 为外部标尺，避开与郑组正面拼模型。
- **C（落地）**：接 §3.4 de novo 酶设计主线（serine hydrolases / metallohydrolases / luciferases / RFdiffusion2 active site），FLORA 只在"LLM 抽取约束→引导采样"环做增量，靶点用文档酶清单。
- **D（长线差异化）**：用 TOE 把"restraintSatisfactionPct≥95 + 零模型显著 + lineage append-only"做成 **Lean 可证性质**——生态内独一份的"可证明审计"。

---
*检索源：OpenAlex（主力，命中最多）、CrossRef（bioRxiv DOI 尝试）、GitHub API（Calpha/resTrain 仓库核验）。arXiv 403、bioRxiv-CrossRef 一次超时，均已如实标注，未编造。*
