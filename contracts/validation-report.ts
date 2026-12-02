// contracts/validation-report.ts
// L1 契约层 —— 确定性几何与物理审计的输出。全部数值来自 BioPython/NumPy，
// 不经过 LLM，杜绝「模型直接读 PDB 坐标产生空间幻觉」。

export interface ValidationReport {
  version: 1;
  targetId: string;
  engineId: string;
  engineVersion: string;

  // G1 数值指标（硬门禁）
  clashScore: number;                 // 每 1000 重原子中 VDW 重叠 >0.4Å 的非键合原子对数，目标 < 10.0
  ramachandranOutliersPct: number;    // 拉氏图异常率，目标 < 1.5%
  restraintSatisfactionPct: number;   // 语言先验约束满足度，目标 >= 95%
  corePlddt: number;                  // 核心结构域 pLDDT，目标 >= 80
  localDefects: Array<{ chain: string; start: number; end: number; reason: string }>;

  // 校准上下文 —— 门禁阈值依赖于此
  //   不同引擎 pLDDT 分布完全不同，用一套阈值跨引擎判合格 = 用一把尺子量两种东西。
  calibrationSetId: string;
  thresholds: Record<string, number>;  // 该引擎的校准阈值，非全局

  // 谱系
  lineageId: string;                   // 指向 LineageRecord（content-addressed）
}
