# LOCAL_FEASIBILITY — 本机能否跑真折叠引擎（实测结论）

设备：SYLVA / Intel Core Ultra 5 225H / 32GB RAM / **Intel Arc 130T 16GB（非 NVIDIA）** / torch `2.12.0+cpu`。
出口：白名单式代理（arXiv 403、api.openai.com 000；HF/pypi/PyTorch-index 可达）。

## 实测逐条
| 引擎 | 权重可达 | 算子 | 本机结论 |
|---|---|---|---|
| Boltz-2 | HF **401 gated**（需 token+接受条款） | 主要 PyTorch | 权重下不动 |
| Protenix | HF **401 gated** | 含 CUDA 自定义 | 权重下不动 |
| Chai-1 | gated | CUDA-first | 不可行 |
| RFdiffusion | gated | **CUDA-only kernels** | Arc 上无解 |
| **ESMFold (ESM2-650M)** | **开放**(HF 307 可下) | 纯 PyTorch（CPU 可跑） | **卡在依赖**：`fair-esm`→`omegaconf/einops/fairscale` 装上，但 `openfold` PyPI 构建失败、需 git 版 + 额外重依赖 |

## 结论
- **本地跑"能接受外部距离约束的真折叠引擎"（Boltz/Chai/Protenix/RFdiffusion）不可行**：权重 gated + CUDA-only 算子 + Arc/XPU 移植风险。
- **唯一开放可本地跑的 ESMFold** 也卡在 `openfold` 传递依赖构建失败；即便强行装成，ESMFold **不接受外部约束输入**，无法证 §4.5 那条"约束→采样变好"。
- 因此**引擎级生死证据只能走 INF 远程平台**（见 `INF_SUBMISSION.md`，需你 OAuth + 费用确认）。

## 已诚实保留的本机成果
- 残基对层面的信息性证据（C1 精度 0.85–1.0 ≫ C2=0）已在 CPU 上用真 LLM+真 PDB 跑出（`PILOT_RESULTS.md` §2）。
- 几何/编号管线（UniProt↔PDB 映射、确定性催化簇）全部本机可复现。
- TOE Lean 不变量本机 lean v4.36 编译通过、0 sorry。
- CPU 引导采样对照 = 负结果（toy 势能无区分度），已记录并据此把下一步钉到引擎层。
