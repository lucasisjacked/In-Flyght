"""Europe PMC search (full text + metadata). Saves lite records per query."""
import json, sys, time, urllib.request, urllib.parse
BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?"
def get(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r: return json.loads(r.read())
        except Exception as e: time.sleep(3+3*i)
    raise RuntimeError(url)
def search(q, cap):
    out, cursor = [], "*"
    while len(out) < cap:
        u = BASE + urllib.parse.urlencode({"query":q,"format":"json","resultType":"lite","pageSize":min(1000,cap),"cursorMark":cursor})
        d = get(u); res = d.get("resultList",{}).get("result",[])
        out += res
        nc = d.get("nextCursorMark")
        if not res or not nc or nc == cursor: break
        cursor = nc
    return d.get("hitCount",0), out[:cap]
if __name__ == "__main__":
    qfile, outfile, cap = sys.argv[1], sys.argv[2], int(sys.argv[3])
    try: db = json.load(open(outfile))
    except FileNotFoundError: db = {"hits":{}, "recs":{}}
    for line in open(qfile):
        line = line.strip()
        if not line or line.startswith("#"): continue
        tag, q = line.split("\t", 1)
        if tag in db["hits"]: continue
        n, res = search(q, cap)
        keys = []
        for r in res:
            k = r.get("doi") or r.get("pmid") or r.get("id")
            k = k.lower(); keys.append(k)
            db["recs"].setdefault(k, {f:r.get(f) for f in ["id","source","pmid","pmcid","doi","title","authorString","journalTitle","pubYear","isOpenAccess","inEPMC","hasPDF","pubType"]})
        db["hits"][tag] = {"q":q, "n":n, "keys":keys}
        print(f"{n:6d} hits ({len(keys)} kept)  {tag}"); sys.stdout.flush()
        json.dump(db, open(outfile,"w"))
    print(len(db["recs"]), "unique records")
