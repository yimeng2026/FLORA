# engine/service.py
# 外部生物计算微服务一体化入口（端口 8100）。
# 挂载：/analyze + /validate（analyze_validate.router）、/fold（guided_folding）、
#       /relax（OpenMM 约束弛豫）、/db-query（UniProt/RCSB 检索）。
# 与 folding-loop.route.ts 的调用契约一一对应。
#
# 运行：uvicorn service:app --host 0.0.0.0 --port 8100
# 部署后端别自研：bio-fold 优先 Boltz-2 / Chai-1 / Protenix；若走自研 flow-matching 头，
# 用 guided_folding.guided_flow_matching_sample。此处给出契约清晰的骨架与真实 db-query。
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import numpy as np
import torch

from analyze_validate import router as av_router
from guided_folding import guided_flow_matching_sample

app = FastAPI(title="FLORA bio_service")
app.include_router(av_router)

SEQ_EMB_DIM = 1280  # ESM2-3B 残基特征维度，按实际编码器调整


class ChainInput(BaseModel):
    id: str
    sequence: str


class LigandInput(BaseModel):
    id: str
    smiles: str


class FoldRequest(BaseModel):
    chains: List[ChainInput]
    ligands: List[LigandInput] = []
    guidance: Optional[Dict[str, Any]] = None
    inpaint: Optional[Dict[str, Any]] = None
    relaxWithOpenMM: bool = False


class RelaxRequest(BaseModel):
    pdbPath: str
    guidance: Optional[Dict[str, Any]] = None


class DbQueryRequest(BaseModel):
    sequences: List[ChainInput]
    ligands: List[LigandInput] = []


def _encode(chains: List[ChainInput], device: str = "cpu") -> torch.Tensor:
    """占位：接 ESM2-3B / SaProt / ESM C 时替换为真实特征编码。"""
    total = sum(len(c.sequence) for c in chains)
    return torch.randn(total, SEQ_EMB_DIM, device=device)


def _residue_index_map(chains: List[ChainInput]) -> Dict[tuple, int]:
    m, idx = {}, 0
    for c in chains:
        for pos in range(1, len(c.sequence) + 1):
            m[(c.id, pos, "CA")] = idx
            idx += 1
    return m


@app.post("/fold")
def fold(req: FoldRequest):
    # 结构头：换成 SimpleFold / 复现头 / 或路由到 Boltz-2 适配器（adapters/）
    structure_head = None  # TODO: 注入具体模型
    seq_emb = _encode(req.chains)
    rmap = _residue_index_map(req.chains)
    coords, telemetry = guided_flow_matching_sample(
        structure_head=structure_head,
        seq_embeddings=seq_emb,
        guidance_spec=req.guidance or {"terms": []},
        residue_index_map=rmap,
    )
    pdb_path = _write_pdb(req.chains, coords, rmap)
    per_res = _pseudo_plddt(coords, rmap)
    return {
        "pdbPath": pdb_path,
        "cifPath": pdb_path.replace(".pdb", ".cif"),
        "plddtPerResidue": per_res,
        "corePlddt": float(np.mean(list(per_res.values())[:60])) if per_res else 0.0,
        "ptm": 0.0,  # 引擎侧计算
        "smcTelemetry": telemetry,
    }


@app.post("/relax")
def relax(req: RelaxRequest):
    """情况 A：仅做 OpenMM 带约束能量最小化（不重跑折叠）。"""
    try:
        from openmm import app as omm_app
        from openmm import unit, MonteCarloBarostat
        pdb = omm_app.PDBFile(req.pdbPath)
        forcefield = omm_app.ForceField("amber14-all.xml", "amber14/tip3p.xml")
        system = forcefield.createSystem(pdb.topology, nonbondedMethod=omm_app.NoCutoff,
                                         constraints=omm_app.HBonds)
        integrator = omm_app.LangevinIntegrator(300 * unit.kelvin, 1 / unit.picosecond, 1 * unit.femtosecond)
        simulation = omm_app.Simulation(pdb.topology, system, integrator)
        simulation.context.setPositions(pdb.positions)
        simulation.minimizeEnergy(maxIterations=500)
        out = req.pdbPath.replace(".pdb", "_relaxed.pdb")
        with open(out, "w") as f:
            omm_app.PDBFile.writeFile(simulation.topology, simulation.context.getState(getPositions=True).positions, f)
        return {"pdbPath": out}
    except Exception as e:  # OpenMM 未装时降级为原路径并记录
        return {"pdbPath": req.pdbPath, "relaxSkipped": True, "reason": str(e)}


@app.post("/db-query")
def db_query(req: DbQueryRequest):
    """封装 UniProt / RCSB PDB / PubChem / ChEMBL，供大模型折叠前检索同源结构、注释与突变位点。"""
    import json, urllib.request
    out: Dict[str, Any] = {}
    for c in req.chains[:1]:
        url = f"https://rest.uniprot.org/uniprotkb/search?query={c.sequence[:20]}&format=json&fields=accession,protein_name,ft_act_site&size=5"
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                out["uniprot"] = json.load(r)
        except Exception as e:
            out["uniprotError"] = str(e)
    return out


# —— 占位辅助（真实实现用 BioPython / MDAnalysis 写文件与算 pLDDT）——
def _write_pdb(chains, coords, rmap) -> str:
    path = f"/tmp/flora_fold_{abs(hash(str(list(rmap))))}.pdb"
    # TODO: 按 rmap 顺序把 coords 写入 PDB ATOM 记录
    return path


def _pseudo_plddt(coords, rmap) -> Dict[str, float]:
    return {}
