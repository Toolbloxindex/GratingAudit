"""Optional preparation only. Sequential HTTPS read from the pinned public snapshot."""
import argparse,csv,hashlib,re
from pathlib import Path
from urllib.request import urlopen
HERE=Path(__file__).resolve().parent
BASE="https://raw.githubusercontent.com/invrs-io/leaderboard/ed27c5c872940658e637ef37b6554e01785bd04c/"
GROUP="challenges/meta_atom_library/"
BOARD="3ac7006b12740cb70fb4c00e99d8077166bc78b9efd51c96980762423662331f"
def get(url):
    with urlopen(url,timeout=60) as res:
        if res.geturl()!=url:raise ValueError("Unexpected redirect")
        return res.read(500000)
def digest(b):
    return hashlib.sha256(b).hexdigest()
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw",type=Path,default=HERE/"raw",help="target directory for 0.json to 41.json")
    out=parser.parse_args().raw
    out.mkdir(exist_ok=True,parents=True)
    board=get(BASE+GROUP+"leaderboard.txt")
    if digest(board)!=BOARD:raise ValueError("Leaderboard digest mismatch")
    lines=board.decode().strip().splitlines()
    with (HERE/"source.csv").open(encoding="utf-8-sig") as f:rows=list(csv.DictReader(f))
    if len(lines)!=42 or len(rows)!=42:raise ValueError("Inventory mismatch")
    for i,(line,row) in enumerate(zip(lines,rows,strict=True)):
        path=dict(p.split("=") for p in line.split(", "))["path"]
        if not re.fullmatch(GROUP+r"solutions/[A-Za-z0-9_]+\.json",path):raise ValueError(path)
        if row["source"]!=BASE+path or int(row["index"])!=i:raise ValueError(i)
        target=out/(str(i)+".json")
        exists=target.exists()
        raw=target.read_bytes() if exists else get(BASE+path)
        if digest(raw)!=row["artifact_sha256"] or len(raw)!=int(row["source_bytes"]):raise ValueError(i)
        if not exists:
            with target.open("xb") as f:f.write(raw)
        print(i,digest(raw),flush=True)

