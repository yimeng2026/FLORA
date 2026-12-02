// engine/folding-loop.route.ts
// 闭环编排状态机：把「大模型先验推理 → GPU 可微引导折叠 → 确定性审计 → 分级自愈」
// 串成受控状态机，沿用 /api/kimi-control 的 confirm: true 安全门禁。
// 在 bloombloomgarden 中对应 src/app/api/research/bio-folding-loop/route.ts。

import { NextRequest, NextResponse } from 'next/server';
// 实际项目里从 '@/lib/bio-guidance' 导入；FLORA 内用相对路径独立可读。
import type { GuidancePotentialSpec, InpaintingMask } from '../contracts/guidance-potential-spec';

interface BioLoopRequest {
  objective: string;                 // 自然语言研究目标
  chains: Array<{ id: string; sequence: string }>;
  ligands?: Array<{ id: string; smiles: string }>;
  maxIterations?: number;            // 默认 3，防止算力失控
  confirm?: boolean;                 // 写/重算力操作显式确认
}

interface ValidationReport {
  clashScore: number;
  ramachandranOutliersPct: number;
  restraintSatisfactionPct: number;
  corePlddt: number;
  localDefects: Array<{ chain: string; start: number; end: number; reason: string }>;
}

const BIO_SERVICE_URL = process.env.BIO_SERVICE_URL || 'http://127.0.0.1:8100';

// 量化验收门禁（极端完美主义硬指标）
function passesAcceptanceGates(v: ValidationReport): boolean {
  return (
    v.clashScore < 10.0 &&
    v.ramachandranOutliersPct < 1.5 &&
    v.restraintSatisfactionPct >= 95.0 &&
    v.corePlddt >= 80.0 &&
    v.localDefects.length === 0
  );
}

async function callBioService<T>(endpoint: string, payload: unknown): Promise<T> {
  const res = await fetch(`${BIO_SERVICE_URL}${endpoint}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`BioService ${endpoint} failed: ${res.status} ${await res.text()}`);
  return res.json() as Promise<T>;
}

// 调用通用大模型（Kimi 集群）把「自然语言目标 + 数据库先验」编译/修正为 GuidancePotentialSpec
async function compileOrRefineGuidance(params: {
  objective: string;
  chains: Array<{ id: string; sequence: string }>;
  dbContext: unknown;
  previousAudit?: { validation: ValidationReport; analysis: unknown; spec: GuidancePotentialSpec };
}): Promise<GuidancePotentialSpec> {
  const kimiUrl = process.env.GARDEN_BACKEND_URL || 'http://127.0.0.1:3001';
  const prompt = params.previousAudit
    ? `上一轮折叠未通过验收门禁。请根据几何审计与冲突项修正 GuidancePotentialSpec（放宽矛盾约束或加强缺陷区权重），严格输出合法 JSON。\n目标: ${params.objective}\n上一轮审计: ${JSON.stringify(params.previousAudit)}`
    : `请结合以下数据库检索先验，将研究目标编译为可微势能引导规范 GuidancePotentialSpec（每条 term 必须含 rationale + citation + precisionClass），严格输出合法 JSON。\n目标: ${params.objective}\n序列: ${JSON.stringify(params.chains)}\n先验: ${JSON.stringify(params.dbContext)}`;

  const res = await fetch(`${kimiUrl}/api/dialog/complete`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${process.env.GARDEN_AGENT_TOKEN || ''}`,
    },
    body: JSON.stringify({
      systemPrompt: '你是计算结构生物学专家，仅输出符合 GuidancePotentialSpec v1 的纯 JSON。',
      message: prompt,
      responseFormat: 'json_object',
    }),
  });
  if (!res.ok) throw new Error(`LLM guidance compile failed: ${res.status}`);
  const data = await res.json();
  return JSON.parse(data.content) as GuidancePotentialSpec;
}

export async function POST(req: NextRequest) {
  const body = (await req.json()) as BioLoopRequest;

  if (!body.confirm) {
    return NextResponse.json(
      { success: false, error: 'GPU folding loop requires explicit confirm: true' },
      { status: 400 }
    );
  }

  const maxIter = Math.min(Math.max(body.maxIterations ?? 3, 1), 5);
  const lineageTrace: Array<Record<string, unknown>> = [];

  // Stage 1: 先验检索
  const dbContext = await callBioService('/db-query', {
    sequences: body.chains,
    ligands: body.ligands ?? [],
  });

  let guidanceSpec = await compileOrRefineGuidance({
    objective: body.objective,
    chains: body.chains,
    dbContext,
  });

  let currentPdbPath = '';
  let inpaintMask: InpaintingMask | undefined;

  for (let iter = 1; iter <= maxIter; iter++) {
    // Stage 2: 可微引导折叠（或局部掩码重绘）
    const foldResult = await callBioService<{
      pdbPath: string; plddtMean: number; corePlddt: number; smcTelemetry: unknown[];
    }>('/fold', {
      chains: body.chains,
      ligands: body.ligands ?? [],
      guidance: guidanceSpec,
      inpaint: inpaintMask,
      relaxWithOpenMM: true,
    });
    currentPdbPath = foldResult.pdbPath;

    // Stage 3: 确定性几何解析 + 物理合理性审计
    const [analysis, validation] = await Promise.all([
      callBioService<Record<string, unknown>>('/analyze', {
        pdbPath: currentPdbPath,
        tasks: ['dssp', 'contact_map', 'pockets', 'vectors'],
      }),
      callBioService<ValidationReport>('/validate', {
        pdbPath: currentPdbPath,
        guidance: guidanceSpec,
        corePlddt: foldResult.corePlddt,
      }),
    ]);

    const passed = passesAcceptanceGates(validation);
    lineageTrace.push({
      iteration: iter,
      pdbPath: currentPdbPath,
      guidanceSpec,
      inpaintMask: inpaintMask ?? null,
      smcTelemetry: foldResult.smcTelemetry,
      validation,
      passed,
    });

    if (passed) {
      return NextResponse.json({
        success: true, status: 'CONVERGED', iterations: iter,
        finalPdbPath: currentPdbPath, analysis, validation, lineageTrace,
      });
    }

    // Stage 4: 分级自愈路由
    if (
      validation.restraintSatisfactionPct >= 95.0 &&
      validation.clashScore >= 10.0 &&
      validation.localDefects.length === 0
    ) {
      // 情况 A：全局拓扑正确但存在轻微原子碰撞 -> 仅做 OpenMM 约束弛豫
      const relaxed = await callBioService<{ pdbPath: string }>('/relax', {
        pdbPath: currentPdbPath, guidance: guidanceSpec,
      });
      currentPdbPath = relaxed.pdbPath;
      inpaintMask = undefined;
    } else if (
      validation.localDefects.length > 0 &&
      validation.ramachandranOutliersPct < 1.5
    ) {
      // 情况 B：主链几何正常但存在局部口袋/Loop 缺陷 -> 锁定核心区，局部掩码重绘
      const defectSet = new Set(
        validation.localDefects.flatMap((d) =>
          Array.from({ length: d.end - d.start + 1 }, (_, i) => `${d.chain}:${d.start + i}`)
        )
      );
      const fixedResidues: NonNullable<InpaintingMask['fixedResidues']> = [];
      for (const ch of body.chains) {
        let segStart: number | null = null;
        for (let r = 1; r <= ch.sequence.length; r++) {
          const isDefect = defectSet.has(`${ch.id}:${r}`);
          if (!isDefect && segStart === null) segStart = r;
          if ((isDefect || r === ch.sequence.length) && segStart !== null) {
            const segEnd = isDefect ? r - 1 : r;
            if (segEnd >= segStart) fixedResidues.push({ chain: ch.id, start: segStart, end: segEnd });
            segStart = null;
          }
        }
      }
      inpaintMask = {
        fixedResidues,
        resampleResidues: validation.localDefects.map(({ chain, start, end }) => ({ chain, start, end })),
        initialPdbPath: currentPdbPath,
        noiseLevel: 0.65,
      };
    } else {
      // 情况 C：拉氏图畸变或约束满足度低 -> 语言先验存在冲突，由 LLM 退火修正势能规范
      inpaintMask = undefined;
      guidanceSpec = await compileOrRefineGuidance({
        objective: body.objective,
        chains: body.chains,
        dbContext,
        previousAudit: { validation, analysis, spec: guidanceSpec },
      });
    }
  }

  return NextResponse.json({
    success: false, status: 'MAX_ITERATIONS_REACHED',
    iterations: maxIter, finalPdbPath: currentPdbPath, lineageTrace,
  });
}
