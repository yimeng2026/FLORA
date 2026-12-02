"""Build paper.txt inputs from UniProt JSON: function comments + active/binding-site features.
Keeps it independent from the PDB-derived gold (which is geometric distance)."""
import json
from pathlib import Path

BASE = Path(__file__).parent / "data"
MAP = {"P00760": "trypsin", "P00782": "subtilisin", "P62593": "tem1", "P04058": "ache"}

for acc, name in MAP.items():
    d = json.load(open(BASE / "uniprot" / f"{acc}.json", encoding="utf-8"))
    lines = [f"# {d.get('proteinDescription',{}).get('recommendedName',{}).get('fullName',{}).get('value',name)} ({acc})"]
    # function / catalytic activity comments
    for c in d.get("comments", []):
        t = c.get("commentType")
        if t in ("FUNCTION", "CATALYTIC ACTIVITY", "ACTIVITY REGULATION", "COFACTOR", "SUBUNIT"):
            for tx in c.get("texts", []) or []:
                lines.append(f"[{t}] {tx.get('value','')}")
            for r in c.get("reaction", {}).get("name", "") and [c["reaction"]["name"]] or []:
                lines.append(f"[REACTION] {r}")
    # features: active site / binding site / disulfide
    for f in d.get("features", []):
        ft = f.get("type")
        if ft in ("Active site", "Binding site", "Site", "Disulfide bond", "Modified residue"):
            loc = f.get("location", {})
            st = loc.get("start", {}).get("value")
            en = loc.get("end", {}).get("value")
            desc = f.get("description", "")
            lig = f.get("ligand", {}).get("name", "")
            pos = f"{st}" if st == en else f"{st}-{en}"
            lines.append(f"[{ft}] res {pos} {('ligand='+lig) if lig else ''} {desc}".strip())
    txt = "\n".join(lines)
    (BASE / "paper" / f"{name}.txt").write_text(txt, encoding="utf-8")
    print(f"wrote {name}.txt ({len(txt)} chars)")
    print("-----", name, "head -----")
    print("\n".join(lines[:14]))
    print("========================\n")
