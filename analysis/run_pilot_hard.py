"""Harder pilot: add decoy candidate residues (random non-catalytic) into BOTH the
residue pool (for gold) and the prompt (so LLM can be fooled), to de-trivialize C1 vs C2.
Also bootstrap CI on (prec_c1 - prec_c2)."""
import os, json, numpy as np, pandas as pd
from pathlib import Path
import run_pilot_real as R
from null_model import matched_random

DATA = R.DATA
N_DECOY = 25
rng_master = np.random.default_rng(0)

def run_all():
    recs=[]
    for code,acc in R.THREE.items():
        up_seq,actives,binding = R.uniprot_seq_and_sites(acc)
        auth_ids,auth_seq,coord = R.pdb_longest_chain(code)
        m = R.map_uniprot_to_auth(up_seq,auth_ids,auth_seq)
        sites = sorted(set(actives+binding))
        site_map = {p:m[p] for p in sites if p in m}
        # pick decoy UniProt positions (well-spaced, mapped, not near any active site in sequence)
        decoy_up=[]
        for p in range(20,len(up_seq)-20):
            if p not in site_map:
                decoy_up.append(p)
        rng=np.random.default_rng(hash(code)%99999)
        decoy = rng.choice(decoy_up, size=min(N_DECOY,len(decoy_up)), replace=False).tolist()
        all_up = sorted(sites+decoy)
        # gold: true <8A contacts among ALL mapped (sites+decoys)
        all_auth = sorted({m[p] for p in all_up if p in m})
        gold = R.gold_pairs(all_auth, coord, cutoff=8.0)
        # prompt with decoys included
        txt = (DATA/"paper"/{"1s0q":"trypsin","1sca":"subtilisin","1btl":"tem1"}[code]+".txt").read_text(encoding="utf-8") if False else None
        paper_names={"1s0q":"trypsin","1sca":"subtilisin","1btl":"tem1"}
        base_txt=(DATA/"paper"/f"{paper_names[code]}.txt").read_text(encoding="utf-8")
        # augment prompt: list candidate residues (catalytic + decoys, unlabeled)
        cand_line="\n\n候选残基(UniProt编号，可能含噪声，请仅对有空间接触者给距离上界):\n"+ \
                  " ".join(f"{p}:{up_seq[p-1]}" for p in all_up)
        prompt_txt = base_txt + cand_line
        # cache key differs -> new LLM call
        terms,usage=R.llm_extract(prompt_txt,"gpt-5.4")
        mapped=[]
        for t in terms:
            i,j=int(t["i"]),int(t["j"])
            if i in m and j in m: mapped.append({**t,"i":m[i],"j":m[j]})
        p1,r1=R.score(mapped,gold) if mapped else (0,0)
        c2s=[R.score(matched_random(mapped,len(up_seq),np.random.default_rng(10+k)),gold) for k in range(30)]
        p2=float(np.mean([x[0] for x in c2s]))
        # bootstrap CI over term-level hit vector
        hits=np.array([_hit(t,gold) for t in mapped],dtype=float)
        boot=[rng_master.choice(hits,len(hits),replace=True).mean() for _ in range(2000)] if len(hits) else [0]
        lo,hi=np.percentile(boot,[2.5,97.5]) if len(hits) else (0,0)
        recs.append(dict(target=code,n_cand=len(all_up),n_terms=len(terms),n_mapped=len(mapped),
                         n_gold=len(gold),prec_c1=round(p1,3),ci=f"[{lo:.2f},{hi:.2f}]",prec_c2=round(p2,3),
                         ratio=(round(p1/max(p2,1e-9),2) if p2>0 else None)))
        print("TARGET",{k:recs[-1][k] for k in recs[-1]})
    return pd.DataFrame(recs)

def _hit(t,gold,tol=1.5):
    i,j=int(t["i"]),int(t["j"]); g=gold.get((min(i,j),max(i,j)))
    if g is None: return 0.0
    lo=float(t.get("params",{}).get("min",0.0)); hi=float(t.get("params",{}).get("max",99))
    return 1.0 if (lo-tol<=g<=hi+tol) else 0.0

if __name__=="__main__":
    os.environ.setdefault("OPENAI_BASE_URL","https://api.relayrouter.app/v1")
    df=run_all()
    df.to_csv("pilot_hard_results.csv",index=False)
    print("\n== HARD SUMMARY ==\n",df.to_string(index=False))
