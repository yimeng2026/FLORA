# FREE_OPTIONS — 不花钱拿到引擎级证据

你没钱，INF（付费平台）跳过。以下都免费：

## A. 免费云 GPU + 开源 Boltz-1（能做"约束 A/B"，最对口）
- 文件：`analysis/free_boltz_ab.ipynb`（上传即跑）。
- 平台：**Kaggle**（每周 30h 免费 T4/P100，注册即可，无需信用卡）或 **Colab** 免费 GPU。
- 逻辑：Boltz-1 开源(MIT)、权重公开、原生支持把接触约束写进输入 YAML。
  对每个酶跑 3 次：C1(催化接触约束) / C2(随机接触约束) / C0(无约束)，
  比较预测结构里催化三联体是否真正形成(<8Å) + pLDDT。
  **C1 ≫ C2/C0 ⇒ 语言先验能引导真引擎采样 ⇒ 生死点通过。**
- 注意：Boltz 约束 YAML 若报 schema 错，按其 README 微调一行格式（notebook 已注明链接）。

## B. 免费 HuggingFace Spaces（零安装、零 GPU 配置，但只给结构、不吃自定义约束）
- Chai-1 / ESMFold / ColabFold 等公开 Space，网页贴序列即可出预测结构，免费(排队限速)。
- 用途：拿**独立预测结构**，再用 FLORA `analysis/geometry.py` 核对催化接触——
  即"C1 约束在另一个预训练模型的预测上是否也成立"（不依赖 PDB）。
- 局限：这些 Space 不接受外部距离约束，做不了 A/B，只补"独立结构源"。

## C. 本机（已穷尽，结论：不行）
见 `LOCAL_FEASIBILITY.md`：Arc 无 CUDA、torch 是 CPU 版、Boltz/Chai/Protenix 权重 gated、
ESMFold 依赖装不上且不吃约束。→ 本机跑不了真引擎。

## 推荐顺序
1. 先跑 **A**（Kaggle 免费 GPU notebook）——它直接产出你要的最终证据，且免费。
2. 想要更省事、只要结构：用 **B** 的 Space 手动提交几个靶点，把 PDB 发我，我用 geometry.py 本地核对。
3. 全程不碰 INF、不花钱。

> 安全提醒不变：relay key 与 GitHub token 已在对话明文出现，建议轮换。
