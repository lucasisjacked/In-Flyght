import csv, json, sys, time, urllib.request, re
rows=list(csv.DictReader(open("data/master_classified.tsv"),delimiter="\t"))
res={}
try: res=json.load(open("data/pmc_s3.json"))
except FileNotFoundError: pass
for r in rows:
    p=r["pmcid"]; p=(p if not p or p.startswith("PMC") else "PMC"+p.strip("/"))
    if not p or p in res: continue
    u=f"https://pmc-oa-opendata.s3.amazonaws.com/?list-type=2&prefix={p}."
    for t in range(3):
        try: x=urllib.request.urlopen(u,timeout=40).read().decode(); break
        except Exception: time.sleep(2); x=""
    keys=re.findall(r"<Key>([^<]+)</Key>",x)
    res[p]={"pdf":[k for k in keys if k.endswith(".pdf")],"n":len(keys),"imgs":len([k for k in keys if re.search(r"\.(jpg|png|gif|tif)$",k)])}
    time.sleep(0.15)
json.dump(res,open("data/pmc_s3.json","w"),indent=0)
import collections
c=collections.Counter()
for r in rows:
    if r["access"]!="PMC": continue
    pp=r["pmcid"]; pp=(pp if pp.startswith("PMC") else "PMC"+pp.strip("/")); s=res.get(pp,{})
    c["pdf" if s.get("pdf") else ("files_no_pdf" if s.get("n") else "none")]+=1
print(c)
