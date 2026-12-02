// engine/tools-bio.ts
// bloombloomgarden 集成点：在 src/lib/tools.ts 现有 10 类 ToolName 基础上新增生物工具组，
// 并定义各工具在 garden_catalog 中的输入/输出契约与权限级别。

// —— 1. ToolName 扩展（追加到现有联合类型）——
export type BaseToolName =
  | 'web-search'
  | 'market-data'
  | 'code-exec'
  | 'web-scraper'
  | 'github'
  | 'pdf-parser'
  | 'chart-gen'
  | 'sql-query'
  | 'knowledge-graph'
  | 'ontology';

export type BioToolName =
  | 'bio-db-query'
  | 'bio-fold'
  | 'bio-structure-analyze'
  | 'bio-validate';

export type ToolName = BaseToolName | BioToolName;

// —— 2. garden_catalog 契约 ——
// 权限级别沿用 /api/kimi-control 的读写隔离（allowWrites / confirm: true）。
export interface CatalogEntry {
  name: BioToolName;
  permission: 'read' | 'write-heavy';
  needsConfirm: boolean;
  input: string;   // 输入契约（TS 类型名）
  output: string;  // 输出契约（JSON 摘要）
}

export const BIO_CATALOG: CatalogEntry[] = [
  {
    name: 'bio-db-query',
    permission: 'read',
    needsConfirm: false,
    input: `{ db: 'uniprot'|'rcsb'|'pubchem'|'chembl', query, limit }`,
    output: '序列、已知实验 PDB ID、结合位点注释、文献 DOI',
  },
  {
    name: 'bio-fold',
    permission: 'write-heavy', // 涉及 GPU 算力
    needsConfirm: true,        // 在 /api/kimi-control 设为 confirm: true
    input: `{ sequences: ChainInput[], ligands?: LigandInput[], guidance?: GuidancePotentialSpec, inpaint?: InpaintingMask, relaxWithOpenMM: boolean }`,
    output: 'pdbPath, cifPath, plddtPerResidue, ptm, smcTelemetry',
  },
  {
    name: 'bio-structure-analyze',
    permission: 'read',
    needsConfirm: false,
    input: `{ pdbPath, tasks: ('dssp'|'contact_map'|'pockets'|'distances'|'vectors'|'cath_domain')[], querySelectors? }`,
    output: '精确数值(Å/度)、二级结构序列、口袋中心与体积、片段矢量夹角（彻底替代 LLM 盲猜三维坐标）',
  },
  {
    name: 'bio-validate',
    permission: 'read',
    needsConfirm: false,
    input: `{ pdbPath, guidance?: GuidancePotentialSpec }`,
    output: 'clashScore, ramachandranOutliersPct, bondLengthZMax, restraintSatisfactionPct, localDefects',
  },
];

// —— 3. 接入方式 ——
// 1) 把 /api/research/bio-folding-loop 写入 bloombloomgarden 的 openapi.yaml；
// 2) 运行 `node scripts/generate-kimi-operations.mjs`，让 garden_catalog 自动发现该闭环能力；
// 3) 安全边界：多轮「折叠→分析→验证→重绘」闭环封装为独立编排端点，由后端 swarm/hierarchical
//    控制状态机与预算上限（最多 3 轮重绘、K≤8），而非单次对话无状态循环无限消耗 GPU。
