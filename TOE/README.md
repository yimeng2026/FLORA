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

`Contracts.lean` 是 **规格骨架（specification sketch）**：类型与命题是真的，证明多数为 `sorry`。
它的作用是把「我们要证什么」钉死，接进 TOE-SYLVA 的 tactic 框架后再逐步 `#print axioms` 清 sorry。
**不要把它当成已完成的证明来引用。**
