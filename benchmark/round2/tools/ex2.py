# compact excerpt: title, legend openings, and sentences that pair a manipulation with a response
import sys,re
f=sys.argv[1]; maxc=int(sys.argv[2]) if len(sys.argv)>2 else 7000; leg=int(sys.argv[3]) if len(sys.argv)>3 else 350
s=open(f,errors="ignore").read().replace("­","")
s=re.sub(r"-\n(?=[a-z])","",s); flat=re.sub(r"\s*\n\s*"," ",s)
print("==",flat[:500])
# legends
out=[];n=0
for m in re.finditer(r"(?:^|\s)((?:Figure|Fig\.)\s*S?\d{1,2}\.\s+[A-Z][^\n]{0,%d})"%leg,flat):
    t=m.group(1)
    if t[:12] in [x[:12] for x in out]: continue
    out.append(t)
print("== LEGENDS"); 
for t in out: print("L:",t); n+=len(t)
sent=re.split(r"(?<=[.!?])\s+(?=[A-Z(])",flat)
ACT=re.compile(r"Chrimson|ReaChR|ChR2|P2X2|TrpA1|optogenetic|photo-?activat|photo-?stimulat|activation of|activating|stimulation of|stimulating|activated|depolariz\w+ (the|an?|one) ",re.I)
RESP=re.compile(r"inhibit|hyperpolariz|suppress|decreas|reduc|no (detectable|significant|obvious)? ?(change|response|effect)|did not|not (respond|affect|change)|excit|depolariz|increas|respond",re.I)
print("== SENTENCES")
seen=set()
for x in sent:
    if len(x)>700 or len(x)<40: continue
    if ACT.search(x) and RESP.search(x) and re.search(r"Fig",x):
        k=x[:60]
        if k in seen: continue
        seen.add(k)
        if n+len(x)>maxc: print("[TRUNC]"); break
        print("S:",x); n+=len(x)
