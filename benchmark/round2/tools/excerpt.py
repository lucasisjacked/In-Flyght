# Print a reading excerpt for one paper: title/abstract, then paragraphs with activation or response language, and figure legends.
import sys,re,os
f=sys.argv[1]; maxc=int(sys.argv[2]) if len(sys.argv)>2 else 12000
s=open(f,errors="ignore").read()
s=s.replace("­","").replace("ﬁ","fi").replace("ﬂ","fl")
# join hyphenated line breaks and lines into paragraphs
s=re.sub(r"-\n(?=[a-z])","",s)
paras=[re.sub(r"\s*\n\s*"," ",p).strip() for p in re.split(r"\n\s*\n",s)]
paras=[p for p in paras if len(p)>60]
# cut references/methods
out=[]
head=" ".join(paras[:6])[:1500]
print("== HEAD:",head,"\n")
ACT=re.compile(r"Chrimson|ReaChR|ChR2|channelrhodopsin|P2X2|TrpA1|optogenetic|photo-?activat|photo-?stimulat|light|ATP|activat|stimulat|current injection|depolariz",re.I)
RESP=re.compile(r"respon|excit|inhibit|hyperpolariz|depolariz|suppress|decreas|increas|no change|did not|EPSP|IPSP|GCaMP|ΔF|firing|spik",re.I)
stop=False;n=0
for p in paras[6:]:
    low=p.lower()
    if re.match(r"(references|star\s*\+?\s*methods|experimental procedures|materials and methods|methods)\b",low) and len(p)<40: stop=True
    if stop and not re.match(r"^(figure|fig\.)\s*\d",low): continue
    keep = re.match(r"^(figure|fig\.)\s*s?\d",low) or (ACT.search(p) and RESP.search(p) and re.search(r"fig",low))
    if keep:
        t=p if len(p)<1800 else p[:1800]+" [...]"
        if n+len(t)>maxc: print("== [TRUNCATED]"); break
        print("--",t); n+=len(t)
