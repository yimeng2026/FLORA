import subprocess,os,urllib.request,itertools,random,glob
import numpy as np,pandas as pd
subprocess.run('pip -q install biopython uv',shell=True)
if not os.path.exists('/content/bz/bin/boltz'):
    subprocess.run('uv venv --python 3.11 /content/bz',shell=True,check=True)
    subprocess.run('uv pip install --python /content/bz/bin/python boltz',shell=True,check=True)
from Bio.PDB import MMCIFParser
CAND={"HIS","ASP","GLU","SER","CYS","THR","TYR","LYS"}
TG={'trypsin':'P00760','tem1':'P62593'}

def seq(a):
    t=urllib.request.urlopen(f'https://rest.uniprot.org/uniprotkb/{a}.fasta',timeout=30).read().decode()
    return ''.join(l.strip() for l in t.splitlines() if not l.startswith('>'))

def wy(n,s,ct):
    L=['version: 1','sequences:','  - protein:','      id: A',f'      sequence: "{s}"','      msa: empty']
    if ct:
        L.append('constraints:')
        for c in ct:
            L+=['  - contact:',f'      token1: [A, {c[0]}]',f'      token2: [A, {c[1]}]','      max_distance: 6.0']
    open(f'/content/{n}.yaml','w').write('\n'.join(L)+'\n')

def run(y,od):
    if len(glob.glob(f'{od}/**/*_model_*.cif',recursive=True))>=3:
        print('skip',od); return
    print('predict',y,flush=True)
    subprocess.run(f'/content/bz/bin/boltz predict /content/{y} --out_dir {od} --accelerator gpu --recycling_steps 3 --diffusion_samples 3 --override',shell=True)

def load(c):
    st=MMCIFParser(QUIET=True).get_structure('m',c)
    return max(st[0],key=lambda x:len([r for r in x if r.id[0]==' ']))

def hv(r):
    return np.array([a.get_coord() for a in r if a.element!='H'])

def md(A,B):
    if len(A)==0 or len(B)==0: return None
    return float(np.min(np.linalg.norm(A[:,None]-B[None],axis=2)))

def triad(c):
    ch=load(c);res=[r for r in ch if r.id[0]==' ' and r.resname in CAND];P=[]
    for a,b in itertools.combinations(res,2):
        if abs(a.id[1]-b.id[1])<8: continue
        d=md(hv(a),hv(b))
        if d is not None and d<6.0: P.append((a.id[1],b.id[1]))
    return P

S={k:seq(v) for k,v in TG.items()}
for k in TG:
    wy(f'{k}_C0',S[k],None); run(f'{k}_C0.yaml',f'/content/out_{k}_C0')
TRI={}
for k in TG:
    f0=glob.glob(f'/content/out_{k}_C0/**/*_model_0.cif',recursive=True)
    if not f0: print(k,'noC0'); continue
    P=triad(f0[0])
    if P: TRI[k]=P; print(k,'triad',P)
    else: print(k,'NO-TRIAD')
for k,P in TRI.items():
    random.seed(0);real=set(P);rp=[];t=0
    while len(rp)<len(P) and t<5000:
        t+=1;a,b=sorted(random.sample(range(1,len(S[k])+1),2))
        if abs(a-b)<5 or (a,b) in real: continue
        rp.append((a,b))
    wy(f'{k}_C1',S[k],[list(x) for x in P]); wy(f'{k}_C2',S[k],[list(x) for x in rp])
    run(f'{k}_C1.yaml',f'/content/out_{k}_C1'); run(f'{k}_C2.yaml',f'/content/out_{k}_C2')
rows=[]
for k,P in TRI.items():
    for c in ['C1','C2','C0']:
        vals=[]
        for cif in glob.glob(f'/content/out_{k}_{c}/**/*_model_*.cif',recursive=True):
            ch=load(cif);res={r.id[1]:r for r in ch}
            ds=[md(hv(res[a]),hv(res[b])) for a,b in P if a in res and b in res]
            ds=[d for d in ds if d is not None]
            if ds: vals.append(np.mean(ds))
        rows.append((k,c,len(vals),round(np.mean(vals),2) if vals else None,round(np.std(vals),2) if len(vals)>1 else None))
df=pd.DataFrame(rows,columns=['target','cond','n_samp','mean_heavy_dist','std'])
print(df.to_string(index=False))
for k in TRI:
    s={r['cond']:r['mean_heavy_dist'] for _,r in df[df.target==k].iterrows()}
    if all(v is not None for v in s.values()):
        print(f"{k}: C1<C2 {'Y' if s['C1']<s['C2'] else 'N'} | C1<C0 {'Y' if s['C1']<s['C0'] else 'N'}")
