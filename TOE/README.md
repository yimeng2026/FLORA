# TOE × FLORA：把契约不变量写成可证明的形式

FLORA 的 L1 契约层有若干**硬不变量**（`contracts/` 里的 R1–R5、`docs/` 里的 I1–I4）。
在工程实现里它们靠 `engine/bio-guidance.ts` 的 `gateG0()` 逐条校验——但这仍是「跑脚本」。

[`TOE-SYLVA`](https://github.com/yimeng2026/TOE-SYLVA) 的介入点正在于此：
**把「审计」从「运行时检查」升级为「可证明的性质」。**

## 为什么这件事归 TOE 管

- FLORA 的差异化不是折叠引擎（resTrain / Boltz-2 已占），而是**契约 + 谱系脊柱的可审计性**。
- 可审计性的最高形态是形式化：给定一份 `GuidancePotentialSpec`，「G0 会不会放过它」应当是一个
  **可判定（decidable）命题**，而不是依赖某段 JS 代码没写 bug。
- 这与 [`garden-ecosystem`](https://github.com/yimeng2026/garden-ecosystem) 的「离线优先可审计证据」、
  [`PFE`](https://github.com/yimeng2026/PFE) 的「数值可审计」同属一条脊柱：**用 TOE-SYLVA 的形式化地基，
  把整条链从「我相信它对了」抬到「我证明了它不会错到哪去」。**

## 刻画的三组性质

1. **G0 健全性**：`gateG0 spec = accept` ⇒ 每条 term 都有 rationale / 可解析 citation / 在范围内的 selectors，
   且 checkpoint 单调。即「被放行的 spec 一定满足硬约束」。
2. **谱系 content-addressed**：`LineageRecord.id = sha256(canonicalJson(record))` 是单射 ⟹ 谱系天然是 Merkle 树，
   append-only 下不可能出现「两个不同内容共享同一 id」。
3. **失败必可分类**：`outcome ≠ passed ⇒ ∃ failureClass`，且 `UNKNOWN` 类在合法谱系中占比可被约束 `< 0.10`。

## 现状（诚实标注）

**v0.4 (2026-12-02) 里程碑**：`Contracts.lean` 已从 skeleton 升级为**本机编译通过的可证不变量**。

- 工具链：lean v4.36.0 + `import Std`（**不依赖 Mathlib**，因本机未装）。
- `lean Contracts.lean` → exit 0，**0 个 `sorry`、0 个 `axiom`、无 warning**。
- 已证 12 条命题/示例，分三组：
  1. **G0 门禁**：`g0_soundness`（放行 ⟹ 每条 term 满足 R1–R4）、`g0_hash_match`（放行 ⟹ sequenceHash 与外部哈希一致）。
  2. **打分/零模型**：`hits_le_total`（命中 ≤ 总数）、`signal_from_pilot`（C2=0 时 C1>0 ⟹ C1 严格占优）——直接对应生死点。
  3. **Lineage 树**：`size_pos` / `append_grows` / `no_self_loop` / `viewIds_append`（append-only、无环、可审计前缀，全部由归纳类型构造性证明）。
  4. **G1 桥接**：`g1_nat_criterion` 及三靶点整数化示例（trypsin/subtilisin/tem1 最保守下界均满足生死判据）。

**边界与未尽事项**：
- 这是**契约/谱系层**的形式化；折叠引擎内部几何/能量正确性未证（属 resTrain / 引擎域）。
- citation 非空是布尔检查；真正的 citation 联网校验需外部 oracle，未纳入。
- 接进 [`TOE-SYLVA`](https://github.com/yimeng2026/TOE-SYLVA) 的 lake 工程后，可加 Mathlib 把 ℚ 精度上界（≤1）等也形式化；当前用 Nat/整数化规避了对 norm_num 的依赖。
- `#print axioms` 复核（接入后）应只依赖 Lean 核心公理。
