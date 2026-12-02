// contracts/guidance-potential-spec.ts
// L1 契约层 —— 大模型与 GPU 折叠引擎之间的严格契约。
// 大模型只需输出符合本 Schema 的 JSON，即可被外部引擎编译为可微损失函数。

export type RestraintType =
  | 'distance_bound'      // 两原子/残基 距离上下界（Cα / 侧链质心）
  | 'angle_bound'         // 三点夹角或二面角约束（如 α螺旋/β折叠）
  | 'pocket_enclosure'    // 配体/底物被指定口袋残基包围度
  | 'interface_contact'   // 多链复合物界面最小接触数
  | 'rg_compaction';      // 回转半径（控制紧致度或伸展度）

export type PrecisionClass = 'exact' | 'bounded' | 'vague';

export interface AtomSelector {
  chain: string;           // 如 "A"
  resIndex: number;        // 1-based 残基序号
  atomName?: string;       // 默认 "CA"，可选 "CB" / "SG" / "COM"(侧链质心)
}

export interface PotentialTerm {
  id: string;              // "T-a3f9"
  type: RestraintType;
  weight: number;          // 类型化校准后，见 calib/weights.json
  selectors: AtomSelector[];
  params: {
    min?: number;          // 单位: Å 或 度
    max?: number;
    target?: number;
    kFlatBottom?: number;  // 平底势能陡峭度，避免过度扭曲正常键长
  };
  precisionClass: PrecisionClass;
  rationale: string;       // 必填，G0 门禁强制：生物物理/文献依据
  citation: string;        // 必填：PMID / DOI / UniProt AC
  sourceSpan?: string;     // 文献原句，用于审计回溯
}

export interface InpaintingMask {
  fixedResidues: Array<{ chain: string; start: number; end: number }>;
  resampleResidues: Array<{ chain: string; start: number; end: number }>;
  initialPdbPath: string;
  noiseLevel: number;      // 局部重绘注入噪声强度 t_inpaint ∈ (0, 1]
}

export interface GuidancePotentialSpec {
  version: 1;
  targetId: string;
  sequenceHash: string;    // sha256(SEQRES)，防止错配（R4 校验）
  terms: PotentialTerm[];
  guidanceScale: number;   // 全局引导强度 λ_0
  schedule: 'cosine_warmup' | 'late_stage' | 'constant';
  smcParticles: number;    // 粒子数 K（默认 4~8）
  smcCheckpoints: number[];// 归一化时间点 ∈ (0,1]，如 [0.35, 0.7]
  inpainting?: InpaintingMask;
}

// ------------------------------------------------------------------
// 硬约束（G0 门禁，逐条校验；不交给 LLM 自觉）
//   R1 每个 term 必须有 rationale 且长度 >= 20 字符
//   R2 vague 类 weight <= 0.2 × max(weight) 且不得为 exact 几何类型
//   R3 所有 citation 必须可解析 (PMID 存在 / DOI 可解析 / UniProt AC 存在)
//   R4 selectors 必须落在序列范围内，且 sequenceHash 匹配
//   R5 smcCheckpoints 单调递增且 ∈ (0,1]
// 不变量的 Lean 刻画见 ../TOE/Contracts.lean
// ------------------------------------------------------------------
