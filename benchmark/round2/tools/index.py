import csv,re,os,unicodedata,json
man=list(csv.DictReader(open("/mnt/user-data/uploads/FlightCheck_papers/manifest.csv",encoding="utf-8-sig")))
cand=list(csv.DictReader(open("/home/user/flightcheck/benchmark/candidates_round2.tsv"),delimiter="\t"))
def norm(s): return unicodedata.normalize("NFC",s)
bycite={}
for c in cand: bycite[norm(c["cite"]).strip()]=c
out=[]
miss=[]
for m in man:
    if not m["saved_to"]: continue
    p=norm(m["saved_to"]).replace("\\","/")
    if p.startswith("pmc/"):
        key="PMCHTML_"+p.split("/")[1]
    else:
        key=os.path.splitext(p.split("/")[-1])[0]
    c=bycite.get(norm(m["paper"]).strip())
    if c is None: miss.append(m["paper"])
    out.append(dict(key=key,paper=m["paper"],group=m["group"].strip(),prio=m["priority"],doi=c["doi"] if c else "",area=c["area"] if c else "",part=c["part"] if c else "",expect=c["expect"] if c else ""))
json.dump(out,open("/home/user/work/index.json","w"),indent=0,ensure_ascii=False)
print(len(out),"missing cand match:",miss)
txt=set(os.path.splitext(f)[0] for f in os.listdir("/home/user/work/txt"))
keys=set(norm(o["key"]) for o in out)
print("txt without index:",[t for t in txt if norm(t) not in keys])
print("index without txt:",len([o for o in out if norm(o["key"]) not in set(norm(t) for t in txt)]))
from collections import Counter
print(Counter(o["part"] for o in out), Counter(o["prio"] for o in out))
