// contracts/restraint-adapter.ts
// L1 契约层 —— 引擎适配器接口。任何引擎想进生产，必须实现本接口，
// 且必须实现 audit()：反向申报每条 term 的真实生效情况。

import type { GuidancePotentialSpec } from './guidance-potential-spec';
import type { ValidationReport } from './validation-report';

export interface SamplerTrace { /* 引擎回传的去噪轨迹，含每步 v_theta 与 ∇E */ }

export type AuditStatus =
  | 'applied'      // 完全生效
  | 'dropped'      // 引擎静默忽略  ← 最危险
  | 'overridden'   // 被引擎内部逻辑覆盖
  | 'degraded';    // 部分生效（如仅约束链间）

export interface AuditFinding {
  termId: string;
  status: AuditStatus;
  evidence: string;        // 引擎返回的原始字段/日志片段
}

export interface FightingRecord {
  termId: string;
  checkpoint: number;
  cosSim: number;          // cos(∇E_guidance, v_θ)，< 0 即对抗
  consecutiveNegatives: number;  // >= 3 触发 fighting 标记
}

export interface RestraintAdapter<E extends { Restraints: unknown }> {
  engine: E['engineId'];
  license: 'MIT' | 'Apache-2.0' | 'non-commercial';
  compile(spec: GuidancePotentialSpec, ctx?: StructureContext): E['Restraints'];

  /** 反向审计：必须如实申报每条 term 的实际生效情况。
   *  没有 audit() 的适配器不得进入生产 —— 这是防止
   *  "看起来在引导、其实引擎没听" 这类静默失败的唯一手段。 */
  audit(restraints: E['Restraints'], report: ValidationReport): AuditFinding[];

  /** 对抗诊断：返回每个 term 的梯度-速度场夹角余弦；
   *  一份数据两用 —— 既是安全边界，也是失败归因信号。 */
  fightingDiagnostic(trace: SamplerTrace): FightingRecord[];
}

export interface StructureContext {
  entityCount: number;
  chainLengths: Record<string, number>; // chainId -> 残基数
}

// route(task): EnginePlan[]  —— 按「任务 × 许可 × 难度」三维决策，
// 返回有序候选而非单个，并强制 fallback。例：
//   商用 + 多链 + 高难度 → [OpenFold3, Protenix(扩展采样), Boltz-2]
