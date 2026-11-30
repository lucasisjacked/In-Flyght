import os,re,json,sys,unicodedata
T="/home/user/work/txt"
idx={unicodedata.normalize("NFC",o["key"]):o for o in json.load(open("/home/user/work/index.json"))}
ACT=r"CsChrimson|Chrimson|ReaChR|ChR2|channelrhodopsin|P2X2|TrpA1|optogenetic|photoactivat|photostimulat|light-?evoked|ATP application|activation of"
REC=r"GCaMP|whole-cell|patch[- ]clamp|current[- ]clamp|voltage[- ]clamp|calcium imaging|ΔF/F|DF/F|dF/F|EPSP|IPSP|EPSC|IPSC|membrane potential|firing rate|spike rate"
INH=r"inhibit|hyperpolariz|suppress|decreas"
LARVA=r"\blarva|larval"
rows=[]
for f in sorted(os.listdir(T)):
    k=unicodedata.normalize("NFC",os.path.splitext(f)[0])
    s=open(os.path.join(T,f),errors="ignore").read()
    o=idx.get(k,{})
    r=dict(key=k,paper=o.get("paper",""),prio=o.get("prio",""),part=o.get("part",""),area=o.get("area",""),
      words=len(s.split()),
      act=len(re.findall(ACT,s,re.I)),rec=len(re.findall(REC,s,re.I)),inh=len(re.findall(INH,s,re.I)),
      larva=len(re.findall(LARVA,s,re.I)),flywire=len(re.findall(r"FlyWire|hemibrain",s,re.I)))
    rows.append(r)
json.dump(rows,open("/home/user/work/screen.json","w"))
for r in sorted(rows,key=lambda r:(r["prio"],-r["act"])):
    print(f'{r["prio"]} {r["part"]:3} {r["area"][:10]:10} act{r["act"]:4} rec{r["rec"]:4} inh{r["inh"]:4} lv{r["larva"]:3} fw{r["flywire"]:3} w{r["words"]:6} {r["key"][:45]}')
