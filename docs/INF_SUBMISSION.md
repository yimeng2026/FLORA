# INF_SUBMISSION — 真引擎远程计算提交包（待你授权）

> 本机无 NVIDIA GPU、torch 为 CPU 构建，且 HuggingFace 权重下载被出口代理阻断。
> 唯一能拿到**引擎级证据**的路径是 INF Science 远程算力平台（连接器 `inf-drug-discovery`，
> 当前 `installed=false / status=disabled`，需你 OAuth 登录 + 它是**按用量付费**平台）。
> 我不会擅自安装/连接/扣费——下面是要你拍板的一次授权。

## 你需要做的（一次性）
1. 在 QwenWork 连接器里**安装并授权 INF Drug Discovery**（OAuth 登录 INF Science 账号）。
2. 到额度页确认有余额：https://science.infly.cn/wallet （任务费从 INF 账户扣，非本助手平台）。
3. 回我"可以提交"，我就按下面 brief 调 `start_task`（结构预测与分析专家）。

## 本轮目标（第一阶段：建立引擎基线 + 验证 FLORA 几何管线）
对 4 个真实酶靶点做共折叠结构预测，拿到引擎预测结构后，用 FLORA `analysis/geometry.py`
的确定性几何解析核对：预测结构的催化残基接触是否与 PDB 实验几何一致（界面/pocket 置信度）。
这一步**只跑结构预测**，不依赖外部约束，安全、可立即执行。

## 拟提交内容（expert: structure-analysis）
- brief（要点）：
  - 目标：预测下列蛋白/复合物 3D 结构并给出 pLDDT/界面置信度；
  - 输入：见 attachments 的序列与组分定义；
  - 范围：本轮只做结构预测与置信度报告，不做改造；
  - 完成标准：每个靶点返回 PDB/CIF + 置信度 JSON。
- attachments（kind=text，≤20000 字符合计）：
  - `targets.fasta`：trypsin(P00760)、subtilisin(P00782)、TEM-1(P62593)、AChE 完整单体(改用 P04058 全长或 4EY7 链)。
  - `restraints_c1.json`：`analysis/data/cache/` 里的 C1 约束（供第二阶段注入用）。

## 第二阶段（需第一阶段产物，后续再确认费用）
把 C1/C2 约束注入一个接受外部 restraints 的折叠后端（resTrain 之于 AF2 的思路），对比"加约束 vs 不加"
对 TM-score / 催化 pocket 回收率的影响——这才是 §4.5 里 CPU toy 证不了的**最终生死证据**。
提交前先核对结构预测专家是否支持自定义距离约束输入；不支持则改由 protein-peptide-design 专家做骨架设计验证。

## 费用与风险
- 平台费按实际用量扣 INF 账户；复杂作业可能几十分钟到数小时。
- 我会先只提交**第一阶段**一个最小任务，回执 task_id + 进度链接，不批量烧钱。
- token/key 已在对话明文出现：INF OAuth 后建议同样轮换 relay key；GitHub token 也尽快 revoke。
