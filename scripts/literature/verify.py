"""Verify candidate papers in PubMed: key<TAB>query -> top hit metadata."""
import json, sys, time, urllib.request, urllib.parse
sys.path.insert(0, "/home/user/lit/scripts")
from pubmed_search import esearch, efetch
infile, outfile = sys.argv[1], sys.argv[2]
try: db = json.load(open(outfile))
except FileNotFoundError: db = {}
todo = []
for line in open(infile):
    line=line.rstrip("\n")
    if not line.strip() or line.startswith("#"): continue
    k, q = line.split("\t",1)
    if k in db: continue
    ids = esearch(q, 3); time.sleep(0.35)
    todo.append((k,q,ids))
allids = sorted({i for _,_,ids in todo for i in ids})
meta = efetch(allids) if allids else {}
for k,q,ids in todo:
    db[k] = {"q":q, "hits":[{f:meta[i][f] for f in ["pmid","title","journal","year","first_author","doi","pmc"]} for i in ids if i in meta]}
json.dump(db, open(outfile,"w"), indent=0)
for k,q,ids in todo:
    h = db[k]["hits"]
    if not h: print(f"!! {k}: NO HIT  [{q}]")
    else:
        x=h[0]; print(f"{k}: {x['first_author']} {x['year']} {x['journal']} | {x['title'][:90]} | {x['doi']} | {x['pmc']}" + (f"  (+{len(h)-1} more)" if len(h)>1 else ""))
