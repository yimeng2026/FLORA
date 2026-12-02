"""Real pilot on live UniProt text -> relay LLM -> PDB geometric gold.
Handles the UniProt<->PDB auth numbering via sequence alignment (the field's real trap).
Gold = pairwise min-heavy-atom distances among mapped catalytic/binding residues that are
actually close in 3D. C1 = LLM terms; C2 = matched_random (keeps LLM bounds, randomizes pairs).
"""
import os, sys, json, time, urllib.request, urllib.error
import numpy as np
from pathlib import Path
from Bio.PDB import MMCIFParser
from Bio.PDB.Polypeptide import is_aa
from Bio.Align import PairwiseAligner, substitution_matrices

AA3to1 = {
 "ALA":"A","ARG":"R","ASN":"N","ASP":"D","CYS":"C","GLN":"Q","GLU":"E","GLY":"G",
 "HIS":"H","ILE":"I","LEU":"L","LYS":"K","MET":"M","PHE":"F","PRO":"P","SER":"S",
 "THR":"T","TRP":"W","TYR":"Y","VAL":"V"}
THREE = {'1s0q':'P00760','1sca':'P00782','1btl':'P62593'}  # 1ea4 dropped: chains too short
DATA = Path(__file__).parent / "data"
BASE = os.environ.get("OPENAI_BASE_URL", "https://api.relayrouter.app/v1").rstrip("/")
KEY  = os.environ.get("OPENAI_API_KEY", "")
MODELS = ["gpt-5.4","gpt-5","gpt-5.1","claude-sonnet-5"]

def uniprot_seq_and_sites(acc):
    d = json.load(open(DATA/"uniprot"/f"{acc}.json", encoding="utf-8"))
    seq = d["sequence"]["value"]
    actives, binding = [], []
    for f in d.get("features", []):
        if f["type"] == "Active site":
            s = f["location"]["start"]["value"]
            actives.append(s)
        elif f["type"] == "Binding site" and f.get("ligand",{}).get("name","").lower().find("ca(") < 0:
            for p in range(f["location"]["start"]["value"], (f["location"]["end"] or {}).get("value", f["location"]["start"]["value"]) + 1):
                binding.append(p)
    return seq, sorted(set(actives)), sorted(set(binding))

def pdb_longest_chain(code):
    st = MMCIFParser(QUIET=True).get_structure("x", str(DATA/"pdb"/f"{code}.cif"))
    best, bestn = None, 0
    for ch in st[0]:
        aa = [r for r in ch if is_aa(r, standard=True) and r.id[0]==" "]
        if len(aa) > bestn:
            bestn, best = len(aa), aa
    ids  = [r.id[1] for r in best]
    seq1 = "".join(AA3to1.get(r.get_resname(),"X") for r in best)
    coord = {r.id[1]: np.array([a.get_coord() for a in r]) for r in best}
    return ids, seq1, coord

def map_uniprot_to_auth(up_seq, auth_ids, auth_seq):
    al = PairwiseAligner(); al.open_gap_score=-11; al.extend_gap_score=-1
    al.substitution_matrix = substitution_matrices.load("BLOSUM62"); al.mode="global"
    a = al.align(up_seq, auth_seq)[0]
    m = {}
    for (us,ue),(as_,ae) in zip(a.aligned[0], a.aligned[1]):
        for k in range(ue-us):
            upos = us+k+1
            apos = auth_ids[as_+k]
            if up_seq[us+k]==auth_seq[as_+k] or auth_seq[as_+k]=="X":
                m[upos]=apos
    return m

def gold_pairs(auth_positions, coord, cutoff=10.0):
    gold={}
    ps=[p for p in auth_positions if p in coord]
    for i in range(len(ps)):
        for j in range(i+1,len(ps)):
            d=float(np.min(np.linalg.norm(coord[ps[i]][:,None,:]-coord[ps[j]][None,:,:],axis=-1)))
            if d<=cutoff:
                gold[(min(ps[i],ps[j]),max(ps[i],ps[j]))]=round(d,2)
    return gold

SYSTEM = """你是计算结构生物学专家。给定的 UniProt 注释含某酶的催化/底物结合残基编号（UniProt 编号系）。
请把这些残基翻译成残基对距离约束（仍用 UniProt 编号），严格输出 JSON:
{"terms":[{"i":<int>,"j":<int>,"params":{"min":0.0,"max":<float>},"precisionClass":"exact|bounded","rationale":"<依据>"}]}
规则:
- 只连接同一催化/底物口袋内应发生空间接触的残基对（如催化三联体两两相连）。
- max 给物理合理的重原子最小距离上界（催化残基侧链相互作用通常 3-12 Å）。
- 金属/钙结合位点若与催化无关则忽略。
- 每个 rationale 引用注释里的具体条目。
"""

def llm_extract(text, model, tries=6):
    cache=DATA/"cache"/f"{model}_{hash(text)%999999999}.json"
    cache.parent.mkdir(exist_ok=True)
    if cache.exists():
        try:
            c=json.load(open(cache,encoding="utf-8")); return c["terms"],c.get("usage")
        except Exception: pass
    body={"model":model,"response_format":{"type":"json_object"},"temperature":0,
          "messages":[{"role":"system","content":SYSTEM},
                      {"role":"user","content":"UniProt 注释:\n"+text}]}
    last=None
    for t in range(tries):
        try:
            req=urllib.request.Request(BASE+"/chat/completions",data=json.dumps(body).encode(),
                 headers={"Authorization":"Bearer "+KEY,"Content-Type":"application/json"})
            r=json.load(urllib.request.urlopen(req,timeout=120))
            out=json.loads(r["choices"][0]["message"]["content"])
            terms=out.get("terms",out if isinstance(out,list) else [])
            json.dump({"terms":terms,"usage":r.get("usage")},open(cache,"w",encoding="utf-8"))
            return terms, r.get("usage")
        except Exception as e:
            last=e; time.sleep(3*(t+1))
    raise last

def score(terms, gold, tol=1.5):
    tp=fp=0
    for t in terms:
        i,j=int(t["i"]),int(t["j"]); key=(min(i,j),max(i,j))
        g=gold.get(key)
        if g is None: fp+=1; continue
        lo=float(t.get("params",{}).get("min",0.0)); hi=float(t.get("params",{}).get("max",99))
        if lo-tol<=g<=hi+tol: tp+=1
        else: fp+=1
    return tp/max(tp+fp,1), tp/max(len(gold),1)

if __name__=="__main__":
    from null_model import matched_random
    rows=[]
    for code,acc in THREE.items():
        up_seq,actives,binding = uniprot_seq_and_sites(acc)
        auth_ids,auth_seq,coord = pdb_longest_chain(code)
        m = map_uniprot_to_auth(up_seq, auth_ids, auth_seq)
        up_sites = actives + binding
        auth_sites = sorted({m[p] for p in up_sites if p in m})
        gold = gold_pairs(auth_sites, coord)
        # LLM in UniProt frame
        paper = (DATA/"paper"/f"{code[0]}").with_suffix(".txt")
        name={"1s0q":"trypsin","1sca":"subtilisin","1btl":"tem1"}[code]
        paper = DATA/"paper"/f"{name}.txt"
        txt = paper.read_text(encoding="utf-8")
        model=None; terms=[]; usage=None; err=None
        for cand in MODELS:
            try:
                terms,usage = llm_extract(txt,cand); model=cand; break
            except Exception as e:
                err=e
        mapped=[]
        for t in terms:
            i,j=int(t["i"]),int(t["j"])
            if i in m and j in m:
                mapped.append({**t,"i":m[i],"j":m[j]})
        p1,r1=score(mapped,gold) if mapped else (0,0)
        rng=np.random.default_rng(7)
        c2=[score(matched_random(mapped,len(up_seq),rng),gold) for _ in range(20)] if mapped else [(0,0)]
        p2=np.mean([x[0] for x in c2]); r2=np.mean([x[1] for x in c2])
        rows.append(dict(target=name,model=model,n_upsites=len(up_sites),
                         n_mapped_sites=len(auth_sites),n_terms=len(terms),n_mapped=len(mapped),
                         n_gold=len(gold),prec_c1=round(p1,3),prec_c2=round(p2,3),
                         ratio_prec=round(p1/max(p2,1e-9),2),err=str(err) if err else ""))
        print("TARGET",rows[-1])
    import pandas as pd
    df=pd.DataFrame(rows); df.to_csv("pilot_real_results.csv",index=False)
    med=df[df.ratio_prec>0].ratio_prec.median()
    print("\n== SUMMARY =="); print(df[["target","model","n_terms","n_mapped","n_gold","prec_c1","prec_c2","ratio_prec"]].to_string(index=False))
    print(f"\nmedian(ratio_prec)={med:.2f}  G1 verdict:", "PASS" if med>=1.5 else ("WEAK" if med>=1.0 else "KILL"))
