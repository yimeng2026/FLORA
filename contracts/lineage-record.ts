// contracts/lineage-record.ts
// L1 契约层 —— 谱系脊柱的记录单元：append-only、content-addressed、可回放。
// 失败记录与成功记录同等地位 —— 这是能回答「为什么这次不行」的唯一依据。

import type { GuidancePotentialSpec } from './guidance-potential-spec';
import type { AuditFinding, FightingRecord } from './restraint-adapter';
import type { ValidationReport } from './validation-report';

export type FailureClass =
  | 'SPEC_INVALID'        // 契约层拒绝（G0）
  | 'CONSTRAINT_WRONG'    // 约束本身错误（金丝雀可捕获）
  | 'CONSTRAINT_FIGHTING' // 与学到的流场对抗（cosSim 持续为负）
  | 'ENGINE_DROPPED'      // 引擎静默忽略（audit: dropped）
  | 'GEOMETRY_DEFECT'     // 碰撞 / Ramachandran 异常
  | 'PHYSICS_WRONG'       // 引擎层面失败，与引导无关
  | 'UNKNOWN';            // 归因分类器未覆盖，占比必须 < 10%

export interface LineageRecord {
  id: string;                 // content-addressed: sha256(canonical_json)
  parentId: string | null;    // 形成树，失败分支也保留
  spec: GuidancePotentialSpec;
  outcome: 'passed' | 'failed' | 'killed';
  failureClass?: FailureClass;   // 必填当 outcome !== 'passed'
  report: ValidationReport;
  audit: AuditFinding[];
  fighting: FightingRecord[];
  telemetry: unknown;         // smcTelemetry，含每检查点 min/mean 势能
  cost: { gpuSeconds: number; usd: number };
  createdAt: string;          // ISO-8601
}

// 不变量（Lean 刻画见 ../TOE/Contracts.lean）：
//   I1 id = sha256(canonical_json(record \ {id}))        —— content-addressed
//   I2 outcome != 'passed'  => failureClass 存在
//   I3 UNKNOWN 类占比 < 0.10（跨全库约束）
//   I4 append-only：不存在修改既有记录的操作，只能追加新 parentId 边
