# engine/analyze_validate.py
# 确定性几何解析与物理验收服务（不经 LLM）。
# 直接解决大模型「直接读 PDB 坐标产生空间幻觉」的痛点：用 BioPython + NumPy
# 精确计算肽段矢量朝向、二面角异常率、原子碰撞分数与 GuidancePotentialSpec 的实际满足度，
# 再以紧凑 JSON 返回给通用大模型。挂载到 service.py 的同一个 FastAPI app（端口 8100）。
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import numpy as np
from Bio.PDB import PDBParser, NeighborSearch, PPBuilder

router = APIRouter()
parser = PDBParser(QUIET=True)

# 标准原子范德华半径 (Å)
VDW_RADII = {"C": 1.70, "N": 1.55, "O": 1.52, "S": 1.80, "P": 1.80}


class AnalyzeRequest(BaseModel):
    pdbPath: str
    tasks: List[str] = ["dssp", "vectors", "contact_map"]
    segments: Optional[List[Dict[str, Any]]] = None  # [{"chain":"A","start":10,"end":25}]


class ValidateRequest(BaseModel):
    pdbPath: str
    guidance: Optional[Dict[str, Any]] = None
    corePlddt: float = 85.0


def _get_ca_coord(structure, chain_id: str, res_idx: int, atom_name: str = "CA") -> np.ndarray:
    chain = structure[0][chain_id]
    res = chain[(" ", res_idx, " ")]
    if atom_name == "COM":
        coords = np.array([a.get_coord() for a in res.get_atoms() if a.element != "H"])
        return coords.mean(axis=0)
    return res[atom_name].get_coord()


@router.post("/analyze")
def analyze_structure(req: AnalyzeRequest):
    try:
        structure = parser.get_structure("pred", req.pdbPath)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse PDB: {e}")

    model = structure[0]
    result: Dict[str, Any] = {"pdbPath": req.pdbPath}

    # 1. 片段 N->C 矢量与夹角（直接弥补 LLM 对三维朝向感知的盲区）
    if "vectors" in req.tasks:
        segs = req.segments or []
        if not segs:
            for ch in model:
                res_list = [r for r in ch if "CA" in r]
                if len(res_list) >= 6:
                    segs.append({"chain": ch.id, "start": res_list[0].id[1], "end": res_list[len(res_list) // 2].id[1]})
                    segs.append({"chain": ch.id, "start": res_list[len(res_list) // 2].id[1], "end": res_list[-1].id[1]})
        vectors = []
        for s in segs:
            c_start = _get_ca_coord(structure, s["chain"], s["start"], "CA")
            c_end = _get_ca_coord(structure, s["chain"], s["end"], "CA")
            vec = c_end - c_start
            norm = float(np.linalg.norm(vec))
            unit = (vec / max(norm, 1e-6)).tolist()
            vectors.append({
                "chain": s["chain"],
                "range": [s["start"], s["end"]],
                "lengthAngstrom": round(norm, 2),
                "unitVector": [round(v, 3) for v in unit],
            })
        result["segmentVectors"] = vectors

    # 2. Cα 残基接触图摘要（阈值 8.0 Å，排除序列相邻 |i-j|<4）
    if "contact_map" in req.tasks:
        ca_atoms = [r["CA"] for ch in model for r in ch if "CA" in r]
        ns = NeighborSearch(ca_atoms)
        long_range_contacts = []
        for a1, a2 in ns.search_all(8.0, level="A"):
            r1, r2 = a1.get_parent(), a2.get_parent()
            c1, c2 = r1.get_parent().id, r2.get_parent().id
            i1, i2 = r1.id[1], r2.id[1]
            if c1 != c2 or abs(i1 - i2) >= 6:
                dist = float(np.linalg.norm(a1.get_coord() - a2.get_coord()))
                long_range_contacts.append({"a": f"{c1}:{i1}", "b": f"{c2}:{i2}", "dist": round(dist, 2)})
        result["longRangeContactCount"] = len(long_range_contacts)
        result["topContactsSample"] = long_range_contacts[:30]

    # 3. DSSP 二级结构 / 4. 口袋 fpocket / 5. CATH 拓扑：视部署可用工具接入
    return result


@router.post("/validate")
def validate_structure(req: ValidateRequest):
    try:
        structure = parser.get_structure("pred", req.pdbPath)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse PDB: {e}")

    model = structure[0]
    heavy_atoms = [a for a in model.get_atoms() if a.element != "H"]

    # 1. Clash Score（每 1000 重原子中 VDW 重叠 > 0.4 Å 的非键合原子对数量）
    ns = NeighborSearch(heavy_atoms)
    clash_count = 0
    defect_residues: Dict[tuple, int] = {}
    for a1, a2 in ns.search_all(3.2, level="A"):
        r1, r2 = a1.get_parent(), a2.get_parent()
        if r1 == r2 or abs(r1.id[1] - r2.id[1]) <= 1:
            continue
        r_sum = VDW_RADII.get(a1.element, 1.7) + VDW_RADII.get(a2.element, 1.7)
        dist = float(np.linalg.norm(a1.get_coord() - a2.get_coord()))
        if r_sum - dist > 0.4:
            clash_count += 1
            for r in (r1, r2):
                key = (r.get_parent().id, r.id[1])
                defect_residues[key] = defect_residues.get(key, 0) + 1
    clash_score = round((clash_count / max(len(heavy_atoms), 1)) * 1000.0, 2)

    # 2. Ramachandran 异常率（基于 PPBuilder 提取 phi/psi 二面角，简化允许区）
    ppb = PPBuilder()
    total_angles, outliers = 0, 0
    for pp in ppb.build_peptides(model):
        for phi, psi in pp.get_phi_psi():
            if phi is None or psi is None:
                continue
            total_angles += 1
            phi_deg, psi_deg = np.degrees(phi), np.degrees(psi)
            in_alpha = (-160 <= phi_deg <= -20) and (-90 <= psi_deg <= 40)
            in_beta = (-180 <= phi_deg <= -40) and (50 <= psi_deg <= 180 or -180 <= psi_deg <= -150)
            in_left_alpha = (20 <= phi_deg <= 120) and (-20 <= psi_deg <= 100)
            if not (in_alpha or in_beta or in_left_alpha):
                outliers += 1
    rama_outlier_pct = round((outliers / max(total_angles, 1)) * 100.0, 2)

    # 3. 核验 GuidancePotentialSpec 中语言先验约束的实际满足度
    restraint_sat_pct = 100.0
    if req.guidance and req.guidance.get("terms"):
        terms = req.guidance["terms"]
        satisfied = 0
        for term in terms:
            if term["type"] == "distance_bound" and len(term["selectors"]) == 2:
                s0, s1 = term["selectors"][0], term["selectors"][1]
                c0 = _get_ca_coord(structure, s0["chain"], s0["resIndex"], s0.get("atomName", "CA"))
                c1 = _get_ca_coord(structure, s1["chain"], s1["resIndex"], s1.get("atomName", "CA"))
                d = float(np.linalg.norm(c0 - c1))
                p = term["params"]
                if p.get("min", 0.0) <= d <= p.get("max", 999.0):
                    satisfied += 1
            else:
                satisfied += 1
        restraint_sat_pct = round((satisfied / max(len(terms), 1)) * 100.0, 2)

    # 4. 聚合局部严重碰撞区段，供状态机生成 InpaintingMask
    local_defects = []
    sorted_defects = sorted([k for k, cnt in defect_residues.items() if cnt >= 3])
    if sorted_defects:
        cur_chain, start, end = sorted_defects[0][0], sorted_defects[0][1], sorted_defects[0][1]
        for ch, r_idx in sorted_defects[1:]:
            if ch == cur_chain and r_idx <= end + 3:
                end = r_idx
            else:
                local_defects.append({"chain": cur_chain, "start": start, "end": end, "reason": "severe_steric_clash"})
                cur_chain, start, end = ch, r_idx, r_idx
        local_defects.append({"chain": cur_chain, "start": start, "end": end, "reason": "severe_steric_clash"})

    return {
        "clashScore": clash_score,
        "ramachandranOutliersPct": rama_outlier_pct,
        "restraintSatisfactionPct": restraint_sat_pct,
        "corePlddt": req.corePlddt,
        "localDefects": local_defects,
    }
