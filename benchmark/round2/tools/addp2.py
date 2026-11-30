import json,csv,sys,os
COLS=["p2_id","paper_key","source_doi","figure_or_table","cell_types","category","quantity","value","units","method","n","notes"]
OUT="/home/user/work/part2_parameters.csv"
d=json.load(open(sys.argv[1]))
import unicodedata
_ix={unicodedata.normalize("NFC",o["key"]):o for o in json.load(open("/home/user/work/index.json"))}
_k=unicodedata.normalize("NFC",d["paper_key"])
assert _k in _ix, "paper_key not in index: "+_k
if _ix[_k]["doi"]:
    if d.get("doi","").lower()!=_ix[_k]["doi"].lower(): print("DOI from index:",_ix[_k]["doi"],"(given",d.get("doi"),")")
    d["doi"]=_ix[_k]["doi"]; key=d["paper_key"]
rows=[r for r in csv.DictReader(open(OUT)) if r["paper_key"]!=key] if os.path.exists(OUT) else []
com=d.get("common",{})
for i,r in enumerate(d["rows"],1):
    r={**com,**r}; r["p2_id"]=f"{key}_p{i:02d}"; r["paper_key"]=key; r["source_doi"]=d["doi"]
    rows.append({c:r.get(c,"") for c in COLS})
w=csv.DictWriter(open(OUT,"w",newline=""),fieldnames=COLS); w.writeheader(); w.writerows(rows)
print(key,len(d["rows"]),"part2 rows; total",len(rows))
