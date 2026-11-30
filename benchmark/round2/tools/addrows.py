# Append benchmark rows (Part 1) for one paper. Usage: python3 addrows.py <json file>
import json,csv,sys,os
COLS=["row_id","paper_key","source_doi","figure_panel","stim_cell_type","stim_driver_or_ids","readout_cell_type","readout_driver_or_ids","stim_method","stim_details","readout_method","outcome_sign","effect_size","effect_units","evidence","n_animals","stats_reported","flywire_names_given","include","exclude_reason","interaction","notes"]
OUT="/home/user/work/rows_part1.csv"
d=json.load(open(sys.argv[1]))
import unicodedata
_ix={unicodedata.normalize("NFC",o["key"]):o for o in json.load(open("/home/user/work/index.json"))}
_k=unicodedata.normalize("NFC",d["paper_key"])
assert _k in _ix, "paper_key not in index: "+_k
if _ix[_k]["doi"]:
    if d.get("doi","").lower()!=_ix[_k]["doi"].lower(): print("DOI from index:",_ix[_k]["doi"],"(given",d.get("doi"),")")
    d["doi"]=_ix[_k]["doi"]
key=d["paper_key"]; doi=d["doi"]
rows=[]
if os.path.exists(OUT):
    rows=[r for r in csv.DictReader(open(OUT)) if r["paper_key"]!=key]
com=d.get("common",{})
for i,r in enumerate(d["rows"],1):
    r={**com,**r}; r.setdefault("include","yes"); r.setdefault("exclude_reason",""); r.setdefault("interaction","no")
    r["row_id"]=f"{key}_{i:03d}"; r["paper_key"]=key; r["source_doi"]=doi
    for c in COLS: r.setdefault(c,"")
    rows.append({c:r[c] for c in COLS})
w=csv.DictWriter(open(OUT,"w",newline=""),fieldnames=COLS); w.writeheader(); w.writerows(rows)
# paper log
L="/home/user/work/papers_checked.csv"
LC=["paper_key","doi","decision","n_rows","reason"]
lg=[r for r in csv.DictReader(open(L))] if os.path.exists(L) else []
lg=[r for r in lg if r["paper_key"]!=key]
lg.append(dict(paper_key=key,doi=doi,decision=d.get("decision","rows" if d["rows"] else "rejected"),n_rows=str(len(d["rows"])),reason=d.get("reason","")))
w=csv.DictWriter(open(L,"w",newline=""),fieldnames=LC); w.writeheader(); w.writerows(lg)
print(key,len(d["rows"]),"rows; total",len(rows))
