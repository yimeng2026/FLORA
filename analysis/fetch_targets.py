"""
fetch_targets.py —— 下载 pilot/selftest 需要的 RCSB 晶体结构 (cif)。
用法: python fetch_targets.py --out data/pdb
data/ 已在 .gitignore 中，不入库。
"""
import argparse, urllib.request
from pathlib import Path

IDS = ["1s0q", "1sca", "1btl", "1ea4"]  # trypsin / subtilisin / TEM-1 / AChE

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/pdb")
    args = ap.parse_args()
    Path(args.out).mkdir(parents=True, exist_ok=True)
    for i in IDS:
        dst = Path(args.out) / f"{i}.cif"
        if dst.exists():
            print(f"skip {i}: exists"); continue
        url = f"https://files.rcsb.org/download/{i.upper()}.cif"
        try:
            urllib.request.urlretrieve(url, dst)
            print(f"ok   {i}: {dst.stat().st_size//1024} KB")
        except Exception as e:
            print(f"fail {i}: {e}")
