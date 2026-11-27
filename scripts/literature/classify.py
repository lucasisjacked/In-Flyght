import json, csv, collections
oa=json.load(open("data/openalex.json"))
rows=list(csv.DictReader(open("data/master.tsv"),delimiter="\t"))
SELF_PREFIX=("10.7554/","10.1371/","10.3389/","10.1038/s44318")
PRE_PREFIX=("10.1101/","10.64898/","10.21203/")
out=[]
for r in rows:
    d=r["doi"]; dl=d.lower(); o=oa.get(dl,{})
    urls=o.get("oa_urls") or []
    pmc=o.get("pmcid") or ""
    if dl.startswith(SELF_PREFIX): acc="SELF"
    elif dl.startswith("10.1038/") and o.get("is_oa") and o.get("oa_status") in ("gold","hybrid","diamond","bronze"): acc="SELF"
    elif dl.startswith(PRE_PREFIX): acc="PREPRINT"
    elif pmc: acc="PMC"
    elif o.get("is_oa"): acc="FREE_ELSEWHERE"
    else: acc="PAYWALL"
    r.update(access=acc, pmcid=pmc.replace("https://www.ncbi.nlm.nih.gov/pmc/articles/",""), oa_status=o.get("oa_status",""), venue=o.get("venue",""), oa_title=o.get("title",""), oa_urls=" ".join(u for u in urls if u))
    out.append(r)
with open("data/master_classified.tsv","w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(out[0].keys()),delimiter="\t"); w.writeheader(); w.writerows(out)
c=collections.Counter((r["access"],r["prio"]) for r in out)
for k in sorted(c): print(k,c[k])
print(collections.Counter(r["access"] for r in out))
# title sanity check: flag rows where the OpenAlex title shares few words with my description
for r in out:
    if r["access"]=="FREE_ELSEWHERE": print("FREE:",r["cite"],"|",r["oa_status"],"|",r["oa_urls"][:150])
