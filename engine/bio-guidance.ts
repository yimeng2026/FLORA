// engine/bio-guidance.ts
// 契约校验层：把 contracts/ 里的注释不变量 R1–R5 变成可运行的 G0 门禁。
// 在 bloombloomgarden 中对应 src/lib/bio-guidance.ts；此处独立可读。

import type {
  GuidancePotentialSpec,
  PotentialTerm,
} from '../contracts/guidance-potential-spec';

export * from '../contracts/guidance-potential-spec';

export interface G0Violation {
  rule: 'R1' | 'R2' | 'R3' | 'R4' | 'R5';
  termId?: string;
  message: string;
}

// citation 是否「看起来」可解析；真实实现应联网校验 PMID/DOI/UniProt。
function citationResolvable(c: string): boolean {
  return /^(PMID[: ]?\d+|\d{4}\/[^\s]+|PMCD?\d+|[OPQ][0-9][A-Z0-9]{3}[0-9]|[A-NR-Z][0-9]([A-Z][a-Z0-9]{2}[0-9]){1,2})/i.test(
    c?.trim() ?? ''
  );
}

export function validateSpec(
  spec: GuidancePotentialSpec,
  seqLen: Record<string, number>, // chainId -> 残基数
  sequenceHashActual: string
): G0Violation[] {
  const v: G0Violation[] = [];

  if (spec.sequenceHash !== sequenceHashActual) {
    v.push({ rule: 'R4', message: 'sequenceHash 与实际 SEQRES 不匹配，拒绝以防错配' });
  }

  if (!Array.isArray(spec.smcCheckpoints) || spec.smcCheckpoints.length === 0) {
    v.push({ rule: 'R5', message: 'smcCheckpoints 不能为空' });
  }
  spec.smcCheckpoints.forEach((cp, i) => {
    if (cp <= 0 || cp > 1) v.push({ rule: 'R5', message: `checkpoint ${cp} 越界 (0,1]` });
    if (i > 0 && cp <= spec.smcCheckpoints[i - 1])
      v.push({ rule: 'R5', message: `checkpoint 非单调递增 @ ${i}` });
  });

  const maxW = Math.max(0, ...spec.terms.map((t) => t.weight));
  for (const t of spec.terms) {
    // R1 rationale 必填且 >= 20 字符
    if (!t.rationale || t.rationale.trim().length < 20) {
      v.push({ rule: 'R1', termId: t.id, message: 'rationale 缺失或过短(<20)' });
    }
    // R2 vague 类降权且不得为 exact 几何类型
    if (t.precisionClass === 'vague') {
      if (maxW > 0 && t.weight > 0.2 * maxW)
        v.push({ rule: 'R2', termId: t.id, message: 'vague 权重超过 0.2×max' });
      if (t.type === 'angle_bound')
        v.push({ rule: 'R2', termId: t.id, message: 'vague 不得用于精确几何约束(angle_bound)' });
    }
    // R3 citation 可解析
    if (!citationResolvable(t.citation)) {
      v.push({ rule: 'R3', termId: t.id, message: `citation 无法解析: ${t.citation}` });
    }
    // R4 selectors 落在序列范围内
    for (const s of t.selectors) {
      const len = seqLen[s.chain];
      if (len == null) v.push({ rule: 'R4', termId: t.id, message: `未知链 ${s.chain}` });
      else if (s.resIndex < 1 || s.resIndex > len)
        v.push({ rule: 'R4', termId: t.id, message: `resIndex ${s.resIndex} 越界 链${s.chain}` });
    }
  }
  return v;
}

// G0 门禁：有任一违规即拒绝，不进引擎。
export function gateG0(spec: GuidancePotentialSpec, seqLen: Record<string, number>, hash: string) {
  const violations = validateSpec(spec, seqLen, hash);
  return { pass: violations.length === 0, violations };
}
