---
name: bio-literature-search
description: Live literature search, preprint tracking (bioRxiv/medRxiv), PubMed/Europe PMC/OpenAlex/Semantic Scholar queries, citation-graph traversal, and structured abstract/DOI extraction tailored to enzymology, structural biology, and AI4Bio.
---

# Bio-Literature & Preprint Search

Use this skill for precision retrieval of peer-reviewed papers and cutting-edge life-science / AI4Bio preprints (**bioRxiv**, **medRxiv**, **PubMed**, **Europe PMC**, **Semantic Scholar**, **OpenAlex**) instead of noisy generic web searches.

## 1. Source Selection Matrix

| Need | Primary Source | API / Query Strategy |
| --- | --- | --- |
| Latest AI4Bio / protein design preprints (last 1–30 days) | **bioRxiv / medRxiv** + **Europe PMC** | Europe PMC `SRC:PPR` query (supports full Boolean & keyword filtering without slow date-window scans) or bioRxiv API `https://api.biorxiv.org/details/biorxiv/{start}/{end}` |
| Curated biomedical & enzymology literature | **PubMed / NCBI E-utilities** | `esearch.fcgi` + `efetch.fcgi` / `esummary.fcgi` with MeSH / `[tiab]` filters |
| Citation graphs, influential citations, TL;DR & paper embeddings | **Semantic Scholar Graph API** | `https://api.semanticscholar.org/graph/v1/paper/search` & `/paper/{id}/citations`, `/references` |
| Open-access full text, bibliometrics & institution/author tracking | **OpenAlex** + **Europe PMC** | `https://api.openalex.org/works?search=...` and `https://www.ebi.ac.uk/europepmc/webservices/rest/search` |

## 2. Standard CLI Recipes (Copy-Paste Ready)

### A. Precision bioRxiv + Peer-Reviewed Search via Europe PMC (Fastest & Most Reliable)
```bash
# Search bioRxiv preprints + published papers for enzyme engineering / AI4Bio
curl -sG "https://www.ebi.ac.uk/europepmc/webservices/rest/search" \
  --data-urlencode 'query=(TITLE:"enzyme design" OR TITLE:"PETase") AND (SRC:PPR OR PUB_YEAR:[2024 TO 2026])' \
  --data-urlencode 'format=json' \
  --data-urlencode 'resultType=core' \
  --data-urlencode 'pageSize=10' \
  | python3 -c '
import sys, json
for r in json.load(sys.stdin)["resultList"]["result"]:
    pub = r.get("journalTitle") or r.get("bookOrReportDetails", {}).get("publisher", "preprint")
    print(f"[{r.get(\"pubYear\")}] {r.get(\"title\")} | {pub} | DOI:{r.get(\"doi\")} | Cited:{r.get(\"citedByCount\")}")
'
```

### B. PubMed Search + Abstract Extraction (NCBI E-utilities)
```bash
QUERY='("protein language model"[tiab] OR "inverse folding"[tiab]) AND enzyme[tiab] AND 2024:2026[dp]'
PMIDS=$(curl -sG "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi" \
  --data-urlencode "db=pubmed" --data-urlencode "term=$QUERY" \
  --data-urlencode "retmax=10" --data-urlencode "retmode=json" \
  | python3 -c 'import sys,json; print(",".join(json.load(sys.stdin)["esearchresult"]["idlist"]))')
curl -s "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id=${PMIDS}&retmode=xml"
```

### C. Semantic Scholar Citation Network & Influential Citations
```bash
# Search papers and inspect citation counts, venue, year, and open-access PDF
curl -sG "https://api.semanticscholar.org/graph/v1/paper/search" \
  --data-urlencode "query=de novo enzyme design transition state" \
  --data-urlencode "fields=title,year,venue,citationCount,influentialCitationCount,externalIds,abstract,openAccessPdf" \
  --data-urlencode "limit=10"
```

```bash
# Forward citation graph (who cited a seminal paper by DOI)
curl -s "https://api.semanticscholar.org/graph/v1/paper/DOI:10.1126/science.add2187/citations?fields=title,year,venue,citationCount,externalIds&limit=25"
```

### D. OpenAlex Bibliometrics & Concept Filtering
```bash
curl -sG "https://api.openalex.org/works" \
  --data-urlencode "search=thermostable xylanase directed evolution" \
  --data-urlencode "filter=from_publication_date:2023-01-01" \
  --data-urlencode "sort=cited_by_count:desc" \
  --data-urlencode "per-page=10"
```

## 3. Verification & Anti-Hallucination Rules

1. **Never fabricate DOIs, PMIDs, journal names, or citation counts.** Every cited paper must be verified directly from an API JSON/XML response in the current session.
2. **Distinguish preprints from peer-reviewed papers explicitly** (e.g., tag `bioRxiv preprint, 2025` vs `Nature, 2025`). If a bioRxiv paper has since been published, report the peer-reviewed DOI alongside the preprint.
3. **Extract quantitative metrics verbatim** from abstracts/full text (e.g., ΔTm, kcat/Km fold-change, sample size N, benchmark split) and preserve exact units.
4. **Output format for literature briefs**:
   - Citation (`First Author et al., Year, Venue, DOI`)
   - Method / Architecture (1 line)
   - Key Quantitative Result (exact numbers & controls)
   - Relevance to current ZymeScientist / enzyme engineering task
