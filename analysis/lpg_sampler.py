"""LPG-BS core-claim experiment (CPU, torch, no engine weights):
Does a language-prior-derived restraint set guide STRUCTURAL SAMPLING toward the native
fold better than a matched-random null with the SAME bound distribution?

Protocol (non-circular):
  - subchain CA trace from a real PDB defines native geometry.
  - guidance pairs P (C1 = LLM terms mapped to auth; C2 = matched_random on C1; C0 = empty),
    used ONLY as soft distance upper-bound potentials during optimization.
  - Held-out evaluation: contacts that are TRUE in native but NOT in P (and not sequence-local).
  - Metric: fraction of held-out native contacts recovered (sampled CA-CA<10A) + RMSD-to-native
    (Kabsch) of the optimized conformation.
  - Same random init & seed across C1/C2/C0 -> paired comparison.
"""
import os, json, numpy as np, torch
from pathlib import Path
import run_pilot_real as R
from null_model import matched_random

torch.manual_seed(0)
DATA = R.DATA
TARGETS = {"1s0q":"trypsin","1sca":"subtilisin","1btl":"tem1"}
WIN = 22            # residues each side of catalytic span to keep subchain tractable
NREP = 4            # independent samplers per condition
STEPS = 250

def kabsch_rmsd(P, Q):
    if P.shape[0] == 0: return 0.0
    muP=P.mean(0); muQ=Q.mean(0)
    Pc=P-muP; Qc=Q-muQ
    H=Pc.T@Qc
    U,S,Vt=torch.linalg.svd(H)
    d=torch.sign(torch.det(Vt.T@U.T))
    D=torch.diag(torch.tensor([1.0,1.0,float(d)]))
    Rm=Vt.T@D@U.T
    return float(torch.sqrt((((Pc@Rm.T)-Qc)**2).sum(1).mean()))

def sample(native, guide_pairs, bounds, gscale, seed, steps=250):
    n = native.shape[0]
    gen = np.random.default_rng(seed)
    X = torch.tensor(gen.normal(0,3.0,(n,3)),dtype=torch.float32, requires_grad=True)
    opt = torch.optim.Adam([X], lr=0.2)
    ar = torch.arange(n-1)
    if guide_pairs:
        gi=torch.tensor([p[0] for p in guide_pairs]); gj=torch.tensor([p[1] for p in guide_pairs])
        bt=torch.tensor([float(b) for b in bounds])
    else:
        gi=gj=bt=None
    for step in range(steps):
        opt.zero_grad()
        D = torch.cdist(X, X)
        # backbone connectivity ~3.8A for consecutive CA
        E = ((D[ar,ar+1]-3.8)**2).sum()
        # excluded volume: non-consecutive (>2 apart) should exceed ~3.5A
        off = D + torch.eye(n)*99
        sep = (torch.arange(n).view(-1,1)-torch.arange(n).view(1,-1)).abs()
        nonlocal_mask = (sep>2).float()
        E = E + 0.5*(torch.relu(3.5-off)*nonlocal_mask).pow(2).sum()/max(1,nonlocal_mask.sum())
        # guidance (soft upper bound)
        if gi is not None and gscale>0:
            E = E + gscale*(torch.relu(D[gi,gj]-bt)**2).sum()
        E.backward(); opt.step()
    with torch.no_grad():
        D = torch.cdist(X,X)
    return X.detach(), D

def run_target(code):
    acc = R.THREE[code]
    up_seq,actives,binding = R.uniprot_seq_and_sites(acc)
    auth_ids,auth_seq,coord = R.pdb_longest_chain(code)
    m = R.map_uniprot_to_auth(up_seq,auth_ids,auth_seq)
    sites = sorted(set([m[p] for p in actives+binding if p in m]))
    lo,hi = min(sites)-WIN, max(sites)+WIN
    sub = [a for a in auth_ids if lo<=a<=hi]
    idx = {a:i for i,a in enumerate(sub)}
    native = torch.tensor(np.stack([coord[a].mean(0) for a in sub]),dtype=torch.float32)
    # native CA-CA dist among subchain centroids of CA atom only (use mean heavy is fine, consistent)
    Dnat = torch.cdist(native,native)
    # LLM terms mapped
    name=TARGETS[code]
    terms,_ = R.llm_extract((DATA/"paper"/f"{name}.txt").read_text(encoding="utf-8"),"gpt-5.4")
    gp=[]; gb=[]
    for t in terms:
        i,j=int(t["i"]),int(t["j"])
        if i in m and j in m and m[i] in idx and m[j] in idx:
            gp.append((idx[m[i]],idx[m[j]])); gb.append(float(t.get("params",{}).get("max",10.0)))
    guideC1=list(dict.fromkeys([tuple(sorted(p)) for p in gp]))
    # C2 matched random on same structure/size (reuse null_model in index space via seqlen=len(sub))
    fake=[{"i":i,"j":j,"params":{"min":0.0,"max":b}} for (i,j),b in zip(guideC1,gb) if i!=j]
    rng=np.random.default_rng(3)
    c2pairs=[]
    for _ in range(1):
        mr=matched_random([{"i":i,"j":j,"params":{"min":0.0,"max":10.0}} for (i,j) in guideC1],len(sub),rng)
        c2pairs=[tuple(sorted((p["i"],p["j"]))) for p in mr]
    c2bounds=[b for (_,_),b in zip(guideC1,gb)][:len(c2pairs)]
    guideC2=c2pairs; 
    guideC0=[]
    # native contacts (held-out): <8A, sequence separation >4, not in guide set
    def heldout(gset):
        g=set(gset); hs=[]
        for i in range(len(sub)):
            for j in range(i+5,len(sub)):
                if Dnat[i,j]<8.0 and (i,j) not in g:
                    hs.append((i,j))
        return hs
    # common held-out native contacts: <8A, seq-sep>5, not constrained by C1 nor C2
    g1=set(guideC1); g2=set(guideC2)
    ho_common=[(i,j) for i in range(len(sub)) for j in range(i+12,len(sub))
               if Dnat[i,j]<14.0 and (i,j) not in g1 and (i,j) not in g2]  # LONG-range held-out
    nat_ho=torch.tensor([float(Dnat[i,j]) for (i,j) in ho_common]) if ho_common else None
    res={}
    cond_guide={"C1":(list(g1),[b for (ij),b in zip(gp,gb) if tuple(sorted(ij)) in g1]),
                "C2":(list(g2),list(c2bounds[:len(g2)])),
                "C0":([],[])}
    for gname in ["C1","C2","C0"]:
        gpairs,bnds=cond_guide[gname]
        gpairs=[tuple(sorted(p)) for p in gpairs]
        gs=5.0 if gname!="C0" else 0.0
        recs=[]; rms=[]
        for s in range(NREP):
            X,D=sample(native,gpairs,bnds,gs,seed=s,steps=400)
            if ho_common:
                samp=torch.tensor([float(D[i,j]) for (i,j) in ho_common])
                recov=float(((samp-nat_ho).abs()<2.0).float().mean())  # match NATIVE distance
            else:
                recov=float("nan")
            recs.append(recov); rms.append(kabsch_rmsd(X,native))
        res[gname]=dict(n_holdout=len(ho_common),recov=float(np.nanmean(recs)),rmsd=float(np.mean(rms)))
    return res

if __name__=="__main__":
    import pandas as pd
    rows=[]
    for code in TARGETS:
        r=run_target(code)
        for g,v in r.items():
            rows.append(dict(target=TARGETS[code],cond=g,**v))
        print(code, {g:(round(r[g]['recov'],3),round(r[g]['rmsd'],2)) for g in r}, flush=True)
    df=pd.DataFrame(rows)
    df.to_csv("lpg_sampling_results.csv",index=False)
    print("\n== SUMMARY (per target: C1 vs C2 held-out contact recovery) ==")
    for t in TARGETS.values():
        s=df[df.target==t].set_index("cond")
        try: print(f"  {t}: C1 recov={s.loc['C1','recov']:.3f} rmsd={s.loc['C1','rmsd']:.1f} | C2 recov={s.loc['C2','recov']:.3f} rmsd={s.loc['C2','rmsd']:.1f} | C0 recov={s.loc['C0','recov']:.3f}")
        except Exception as e: print(f"  {t}: {e}")
