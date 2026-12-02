"""
geometry.py —— 编号无关的催化几何提取（金标准 ground truth，不经 LLM）

实测发现：不同 PDB 的 auth 编号/链不一致（1S0Q 非正准 57/102/195；1EA4 为多聚体、
链 A 非催化链）。所以 FLORA 的金标准不依赖人工编号，改为「几何催化簇」：
取最长链，在 {HIS,ASP,GLU,SER,CYS,THR,TYR} 中找空间相邻(<max_dist)但序列远离(|i-j|≥min_sep)
的残基对 —— 这正是活性位点催化几何的特征。
"""
import numpy as np
from Bio.PDB import MMCIFParser

CAND = {"HIS", "ASP", "GLU", "SER", "CYS", "THR", "TYR"}


def longest_chain(model):
    best, n = None, 0
    for ch in model:
        c = len([r for r in ch if r.id[0] == " "])
        if c > n:
            n, best = c, ch
    return best, n


def load_model(cif_path):
    return MMCIFParser(QUIET=True).get_structure("x", cif_path)[0]


def geometry_catalytic_pairs(cif_path, max_dist=5.0, min_sep=8):
    """返回 {(i,j): min_heavy_atom_dist}（空间相邻但序列远离），与 (chain, seqlen)。"""
    model = load_model(cif_path)
    ch, seqlen = longest_chain(model)
    res = [r for r in ch if r.id[0] == " " and r.resname in CAND]
    coords = [np.array([a.get_coord() for a in r if a.element != "H"]) for r in res]
    gold = {}
    for i in range(len(res)):
        for j in range(i + 1, len(res)):
            if abs(res[i].id[1] - res[j].id[1]) < min_sep:
                continue
            d = float(np.min(np.linalg.norm(coords[i][:, None, :] - coords[j][None, :, :], axis=-1)))
            if d < max_dist:
                a, b = sorted((res[i].id[1], res[j].id[1]))
                gold[(a, b)] = round(d, 2)
    return gold, seqlen, ch.id


def explicit_catalytic_pairs(cif_path, catalytic_resids):
    """原方案：给定 auth 编号直接提取（编号正确时更精确）。返回 {(i,j):dist}。"""
    model = load_model(cif_path)
    coords = {}
    for res in model.get_residues():
        if res.id[0] != " ":
            continue
        coords[res.id[1]] = np.array([a.get_coord() for a in res if a.element != "H"])
    keys = [k for k in coords if k in catalytic_resids]
    out = {}
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            d = float(np.min(np.linalg.norm(coords[keys[i]][:, None, :] - coords[keys[j]][None, :, :], axis=-1)))
            out[tuple(sorted((keys[i], keys[j])))] = round(d, 2)
    return out
