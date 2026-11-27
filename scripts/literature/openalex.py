import json, sys, time, urllib.request, urllib.parse
rows=[l.rstrip("\n").split("\t") for l in open(sys.argv[1])][1:]
out={}
try: out=json.load(open(sys.argv[2]))
except FileNotFoundError: pass
dois=[r[0] for r in rows if r[0].lower() not in out]
for i in range(0,len(dois),40):
    chunk=dois[i:i+40]
    f="doi:"+"|".join(chunk)
    u="https://api.openalex.org/works?"+urllib.parse.urlencode({"filter":f,"per-page":50,"select":"doi,title,publication_year,primary_location,open_access,ids,best_oa_location,locations"})
    for t in range(4):
        try: d=json.load(urllib.request.urlopen(u,timeout=60)); break
        except Exception as e: time.sleep(3)
    for w in d["results"]:
        k=w["doi"].replace("https://doi.org/","").lower()
        locs=w.get("locations") or []
        out[k]=dict(title=w["title"],year=w["publication_year"],venue=((w.get("primary_location") or {}).get("source") or {}).get("display_name"),
                    is_oa=w["open_access"]["is_oa"],oa_status=w["open_access"]["oa_status"],pmcid=(w.get("ids") or {}).get("pmcid"),
                    oa_urls=[l.get("pdf_url") or l.get("landing_page_url") for l in locs if l.get("is_oa")][:4])
    time.sleep(0.3)
json.dump(out,open(sys.argv[2],"w"),indent=0)
missing=[r[0] for r in rows if r[0].lower() not in out]
print(len(out),"found; missing:",missing)
