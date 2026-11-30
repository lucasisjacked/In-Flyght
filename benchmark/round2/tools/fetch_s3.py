import json,os,re,sys,urllib.request,unicodedata,csv,time
idx=json.load(open("/home/user/work/index.json"))
cand={c["doi"].lower():c for c in csv.DictReader(open("/home/user/flightcheck/benchmark/candidates_round2.tsv"),delimiter="\t")}
have=set(unicodedata.normalize("NFC",os.path.splitext(f)[0]) for f in os.listdir("/home/user/work/txt2"))
out={}
for o in idx:
    k=unicodedata.normalize("NFC",o["key"])
    if k in have: continue
    p=cand.get(o["doi"].lower(),{}).get("pmc","")
    if not p: continue
    x=urllib.request.urlopen(f"https://pmc-oa-opendata.s3.amazonaws.com/?list-type=2&prefix={p}.",timeout=40).read().decode()
    keys=re.findall(r"<Key>([^<]+)</Key>",x)
    xml=[q for q in keys if q.endswith(".xml")]
    out[k]={"pmc":p,"keys":keys}
    if xml:
        data=urllib.request.urlopen("https://pmc-oa-opendata.s3.amazonaws.com/"+xml[-1],timeout=60).read()
        open(f"{k}.xml","wb").write(data)
    time.sleep(0.2)
json.dump(out,open("s3_keys.json","w"),indent=0)
print(len(out))
for k,v in out.items(): print(k, v["pmc"], len(v["keys"]), sum(1 for q in v["keys"] if q.endswith(".jpg")))
