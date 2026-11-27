"""Run many PubMed queries via E-utilities; save PMIDs + metadata to JSON."""
import json, sys, time, urllib.request, urllib.parse, xml.etree.ElementTree as ET
BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
def get(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(url, timeout=40) as r: return r.read()
        except Exception as e:
            time.sleep(2 + 2*i)
    raise RuntimeError(url)
def esearch(q, n):
    u = BASE + "esearch.fcgi?" + urllib.parse.urlencode({"db":"pubmed","term":q,"retmax":n,"retmode":"json","sort":"relevance"})
    return json.loads(get(u))["esearchresult"]["idlist"]
def efetch(pmids):
    out = {}
    for i in range(0, len(pmids), 150):
        chunk = pmids[i:i+150]
        u = BASE + "efetch.fcgi?" + urllib.parse.urlencode({"db":"pubmed","id":",".join(chunk),"retmode":"xml"})
        root = ET.fromstring(get(u)); time.sleep(0.4)
        for art in root.findall(".//PubmedArticle"):
            pmid = art.findtext(".//PMID")
            title = "".join(art.find(".//ArticleTitle").itertext()) if art.find(".//ArticleTitle") is not None else ""
            jour = art.findtext(".//Journal/ISOAbbreviation") or art.findtext(".//Journal/Title") or ""
            year = art.findtext(".//PubDate/Year") or (art.findtext(".//PubDate/MedlineDate") or "")[:4]
            au = art.find(".//AuthorList/Author/LastName")
            doi = pmc = ""
            for aid in art.findall("./PubmedData/ArticleIdList/ArticleId"):
                if aid.get("IdType") == "doi": doi = aid.text or ""
                if aid.get("IdType") == "pmc": pmc = aid.text or ""
            ab = " ".join("".join(x.itertext()) for x in art.findall(".//Abstract/AbstractText"))
            out[pmid] = dict(pmid=pmid, title=title, journal=jour, year=year, first_author=au.text if au is not None else "", doi=doi, pmc=pmc, abstract=ab)
    return out
if __name__ == "__main__":
    qfile, outfile, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
    queries = [l.strip() for l in open(qfile) if l.strip() and not l.startswith("#")]
    try: db = json.load(open(outfile))
    except FileNotFoundError: db = {"hits":{}, "meta":{}}
    for q in queries:
        if q in db["hits"]: continue
        db["hits"][q] = esearch(q, n); time.sleep(0.4)
    allp = sorted({p for v in db["hits"].values() for p in v} - set(db["meta"]))
    db["meta"].update(efetch(allp))
    json.dump(db, open(outfile, "w"))
    print(len(db["hits"]), "queries,", len(db["meta"]), "papers")
