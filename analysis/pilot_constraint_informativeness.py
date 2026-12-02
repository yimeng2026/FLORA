"""
Pilot: 约束信息性试跑（对应预注册 G1 / §8 第 2 件事）
—— 整套方案的生死点：median(ratio_prec) 是否 >= 1.5。
这一步不跑任何折叠引擎，纯计算，20 个酶，两周内告诉你 G1 会不会死。

依赖: numpy pandas biopython openai(或本地/Kimi LLM)
用法: python pilot_constraint_informativeness.py --targets targets.example.tsv --out pilot_results/
"""
import argparse, json
import numpy as np
import pandas as pd
from pathlib import Path
from Bio.PDB import MMCIFParser
from Bio.PDB.Polypeptide import is_aa

from null_model import matched_random  # C2 匹配随机零模型
from geometry import geometry_catalytic_pairs, explicit_catalytic_pairs


# ---- 1. 金标准: 从 PDB 提取催化几何（不经 LLM）----
def catalytic_gold(pdb_path: str, catalytic_resids: set) -> dict:
    """返回 {(resA,resB): min_atom_distance} 基于残基间最近原子距离。"""
    s = MMCIFParser(QUIET=True).get_structure("x", pdb_path)[0]
    coords = {}
    for res in s.get_residues():
        if not is_aa(res, standard=True):
            continue
        key = (res.parent.id, res.id[1])
        coords[key] = np.array([a.get_coord() for a in res])
    out = {}
    keys = list(coords)
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            if keys[i][1] not in catalytic_resids or keys[j][1] not in catalytic_resids:
                continue
            d = np.min(np.linalg.norm(coords[keys[i]][:, None, :] - coords[keys[j]][None, :, :], axis=-1))
            out[(min(keys[i][1], keys[j][1]), max(keys[i][1], keys[j][1]))] = round(float(d), 2)
    return out


# ---- 2. LLM 抽取 → GuidancePotentialSpec terms ----
SYSTEM = """你是计算结构生物学专家。从给定文献与 UniProt 注释中抽取残基对距离约束。
严格输出 JSON 数组，每项字段:
{"type":"distance_bound","i":<int>,"j":<int>,"params":{"min":<float>,"max":<float>},
 "precisionClass":"exact|bounded|vague","rationale":"<一句话依据>","citation":"<PMID或UniProt AC>"}
规则:
- 只抽取有明确物理依据的残基对（催化三联体/二硫键/氢键网络/金属配位）
- "疏水核心相互作用" 等模糊描述必须标 vague
- 不得推测未在文献出现的残基对
- 输出前自检: 每个 rationale 必须能定位到具体句子
"""


def llm_extract(paper_text: str, uniprot_json: str, model: str = "gpt-5") -> list:
    import openai
    c = openai.OpenAI()
    r = c.chat.completions.create(
        model=model, response_format={"type": "json_object"},
        messages=[{"role": "system", "content": SYSTEM},
                  {"role": "user", "content": f"文献:\n{paper_text}\n\nUniProt:\n{uniprot_json}"}])
    return json.loads(r.choices[0].message.content)["terms"]


# ---- 3. 评分: C1 vs C2（匹配随机）----
def score(terms, gold, tol=1.5):
    tp = fp = 0
    for t in terms:
        i, j = t["i"], t["j"]
        g = gold.get((min(i, j), max(i, j)))
        if g is None:
            fp += 1; continue
        if t["params"]["min"] - tol <= g <= t["params"]["max"] + tol:
            tp += 1
        else:
            fp += 1
    prec = tp / max(tp + fp, 1)
    rec = tp / max(len(gold), 1)
    return prec, rec, tp, fp


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--targets", default="targets.example.tsv")
    ap.add_argument("--out", default="pilot_results")
    ap.add_argument("--dry-run", action="store_true", help="不调用 LLM，仅校验管线与金标准")
    args = ap.parse_args()
    Path(args.out).mkdir(parents=True, exist_ok=True)

    rows = []
    for _, t in pd.read_csv(args.targets, sep="\t").iterrows():
        # 金标准：优先按 auth 编号；若该 PDB 编号/链不符则回退到「几何催化簇」（编号无关）
        gold = explicit_catalytic_pairs(t.pdb_path, {int(x) for x in str(t.catalytic).split(",")})
        seqlen = int(t.length)
        if len(gold) == 0:
            gold, seqlen, _ = geometry_catalytic_pairs(t.pdb_path)
        if args.dry_run:
            c1 = []
        else:
            c1 = llm_extract(Path(t.paper).read_text(), Path(t.uniprot).read_text())
        p1, r1, _, _ = score(c1, gold)
        rng = np.random.default_rng(42)
        c2_scores = [score(matched_random(c1, seqlen, rng), gold) for _ in range(20)]
        p2 = np.mean([s[0] for s in c2_scores]); r2 = np.mean([s[1] for s in c2_scores])
        rows.append(dict(target=t.id, n_terms=len(c1), gold=len(gold),
                         prec_c1=p1, rec_c1=r1, prec_c2=p2, rec_c2=r2,
                         ratio_prec=p1 / max(p2, 1e-9), ratio_rec=r1 / max(r2, 1e-9),
                         n_vague=sum(x.get("precisionClass") == "vague" for x in c1)))
    df = pd.DataFrame(rows)
    df.to_csv(f"{args.out}/informativeness.csv", index=False)
    print(df[["target", "ratio_prec", "ratio_rec"]].describe())
    verdict = "PASS" if df.ratio_prec.median() >= 1.5 else ("WEAK" if df.ratio_prec.median() >= 1.0 else "KILL")
    print(f"\n判据 G1: median(ratio_prec) = {df.ratio_prec.median():.2f}  => {verdict}")
