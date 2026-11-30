import sys,re,os
import xml.etree.ElementTree as ET
for f in sys.argv[1:]:
    t=ET.parse(f); r=t.getroot()
    def txt(e): return re.sub(r"\s+"," "," ".join(e.itertext())).strip()
    parts=[]
    tg=r.find(".//article-title"); parts.append(txt(tg) if tg is not None else "")
    ab=r.find(".//abstract"); 
    if ab is not None: parts.append("ABSTRACT. "+txt(ab))
    body=r.find(".//body")
    if body is not None:
        for e in body.iter():
            if e.tag=="p" and not any(a.tag in("caption","fig") for a in []):
                parts.append(txt(e))
    for fig in r.iter("fig"):
        lab=fig.find("label"); cap=fig.find("caption")
        parts.append(f"{txt(lab) if lab is not None else 'Figure'}. {txt(cap) if cap is not None else ''}")
    out="/home/user/work/txt2/"+os.path.splitext(os.path.basename(f))[0]+".txt"
    open(out,"w").write("\n\n".join(parts))
