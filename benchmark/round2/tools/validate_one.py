# Check one paper JSON (Part 1 or Part 2) without touching the combined CSVs.
import json,sys,unicodedata
ix={unicodedata.normalize("NFC",o["key"]) for o in json.load(open("/home/user/work/index.json"))}
P1=["figure_panel","stim_cell_type","stim_driver_or_ids","readout_cell_type","readout_driver_or_ids","stim_method","stim_details","readout_method","outcome_sign","effect_size","effect_units","evidence","n_animals","stats_reported","flywire_names_given","include","exclude_reason","interaction","notes"]
P2=["figure_or_table","cell_types","category","quantity","value","units","method","n","notes"]
CATS={"synaptic strength","membrane properties","transmitter/receptor identity","gap junctions","opto drive","activity dataset"}
ok=True
for f in sys.argv[1:]:
    ok=True
    d=json.load(open(f)); k=unicodedata.normalize("NFC",d.get("paper_key",""))
    def bad(m):
        global ok; ok=False; print("ERROR",f,m)
    if k not in ix: bad("paper_key not in index: "+k)
    is2=f.endswith("_p2.json")
    if not is2 and d.get("decision") not in ("rows","part2 only","rejected","needs file"): bad("decision must be rows / part2 only / rejected / needs file")
    if not is2 and not d.get("reason"): bad("reason missing")
    com=d.get("common",{})
    for i,r in enumerate(d.get("rows",[]),1):
        r={**com,**r}
        allowed=P2 if is2 else P1
        for c in r:
            if c not in allowed: bad(f"row {i}: unknown column {c}")
        if is2:
            if r.get("category") not in CATS: bad(f"row {i}: category must be one of {sorted(CATS)}")
            for c in ("figure_or_table","cell_types","quantity","value"):
                if not r.get(c): bad(f"row {i}: {c} empty")
        else:
            if r.get("outcome_sign","") not in ("+1","-1","0",""): bad(f"row {i}: outcome_sign must be +1, -1, 0 or empty")
            inc=r.get("include","yes")
            if inc not in ("yes","no","check"): bad(f"row {i}: include must be yes/no/check")
            if inc!="yes" and not r.get("exclude_reason"): bad(f"row {i}: exclude_reason needed when include is {inc}")
            if inc=="yes" and r.get("outcome_sign","")=="": bad(f"row {i}: include=yes needs a sign")
            for c in ("figure_panel","stim_cell_type","readout_cell_type","evidence","stim_method","readout_method"):
                if not r.get(c): bad(f"row {i}: {c} empty")
            if r.get("interaction","no") not in ("yes","no"): bad(f"row {i}: interaction must be yes/no")
            if len(r.get("evidence","").split())>30: bad(f"row {i}: evidence over 30 words; shorten or paraphrase")
    print("OK" if ok else "FAILED", f, len(d.get("rows",[])),"rows")
