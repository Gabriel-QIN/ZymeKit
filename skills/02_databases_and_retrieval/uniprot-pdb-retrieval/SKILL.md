---
name: uniprot-pdb-retrieval
description: Programmatic CLI and API retrieval from UniProtKB, RCSB PDB, AlphaFold DB, and the local ZymeKit 26-database MCP registry — fetch sequences, catalytic residue annotations, EC numbers, crystal resolution, bound ligands, and cross-references directly in the terminal.
---

# UniProt, RCSB PDB & Local Database Retrieval

Use this skill to pull authoritative enzyme sequences, active-site / catalytic residue annotations, EC classifications, experimental crystal resolutions, and bound ligands directly from **UniProtKB**, **RCSB PDB**, **AlphaFold DB**, and **ZymeKit local MCP databases** without manual web browsing.

## 1. Local First: ZymeKit MCP Database Registry

Before hitting external APIs for bulk searches, query the local ZymeKit MCP database registry (`26` pre-indexed sequence, metagenomic, Foldseek, and reaction databases):
- MCP tools: `list_databases()`, `search_databases(query)`, `get_database_info(db_key)`
- Python API:
```python
from tools.databases import list_databases, get_database_info
print(get_database_info("afdb_foldseek"))
print(get_database_info("logan"))
```

## 2. UniProtKB REST API (Sequences, Active Sites, EC, Cross-Refs)

### Fetch Single Entry with Catalytic Residues, Binding Sites & PDB Cross-Refs
```bash
ACC="A0A0K8P6T7"  # IsPETase
curl -s "https://rest.uniprot.org/uniprotkb/${ACC}.json" | python3 -c '
import sys, json
d = json.load(sys.stdin)
name = d.get("proteinDescription", {}).get("recommendedName", {}).get("fullName", {}).get("value")
ecs = [e["value"] for e in d.get("proteinDescription", {}).get("recommendedName", {}).get("ecNumbers", [])]
seq = d.get("sequence", {}).get("value", "")
print(f"Accession: {d[\"primaryAccession\"]} | Organism: {d[\"organism\"][\"scientificName\"]} | Len: {len(seq)} aa")
print(f"Name: {name} | EC: {ecs}")
for f in d.get("features", []):
    if f["type"] in ("Active site", "Binding site", "Disulfide bond", "Signal"):
        loc = f["location"]
        print(f"  [{f[\"type\"]}] {loc[\"start\"][\"value\"]}-{loc[\"end\"][\"value\"]}: {f.get(\"description\", \"\")}")
pdbs = [x["id"] for x in d.get("uniProtKBCrossReferences", []) if x["database"] == "PDB"]
print(f"PDB IDs ({len(pdbs)}): {pdbs[:12]}")
'
```

### Query UniProtKB by EC Number, Organism, or Reviewed Status (FASTA / TSV)
```bash
# Reviewed Swiss-Prot entries for EC 3.1.1.101 (PET hydrolases)
curl -sG "https://rest.uniprot.org/uniprotkb/search" \
  --data-urlencode 'query=(ec:3.1.1.101) AND (reviewed:true)' \
  --data-urlencode 'fields=accession,id,protein_name,organism_name,length,ec,ft_act_site,xref_pdb' \
  --data-urlencode 'format=tsv' \
  --data-urlencode 'size=25'
```

## 3. RCSB PDB REST & Search v2 API (Resolution, Chains, Ligands, Coordinates)

### Fetch Experimental Metadata + Bound Ligands for a PDB ID
```bash
PDB="6ANE"
curl -s "https://data.rcsb.org/rest/v1/core/entry/${PDB}" | python3 -c '
import sys, json
d = json.load(sys.stdin)
res = d.get("rcsb_entry_info", {}).get("resolution_combined", [])
method = d.get("exptl", [{}])[0].get("method")
title = d.get("struct", {}).get("title")
nonpoly = d.get("rcsb_entry_info", {}).get("nonpolymer_bound_components", [])
print(f"PDB: {d[\"rcsb_id\"]} | Method: {method} | Resolution: {res} A")
print(f"Title: {title}")
print(f"Bound non-polymer components: {nonpoly}")
'
```

### Download Clean Coordinates (mmCIF / PDB) & Canonical FASTA
```bash
PDB="6ANE"
curl -fsSL "https://files.rcsb.org/download/${PDB}.cif" -o "${PDB}.cif"
curl -fsSL "https://files.rcsb.org/download/${PDB}.pdb" -o "${PDB}.pdb"
curl -fsSL "https://www.rcsb.org/fasta/entry/${PDB}" -o "${PDB}.fasta"
```

### Search RCSB PDB by EC Number + Resolution Cutoff (`<= 2.0 A`)
```bash
curl -s -X POST "https://search.rcsb.org/rcsbsearch/v2/query" \
  -H "Content-Type: application/json" \
  -d '{
    "query": {
      "type": "group",
      "logical_operator": "and",
      "nodes": [
        {"type": "terminal", "service": "text", "parameters": {"attribute": "rcsb_polymer_entity.rcsb_ec_lineage.id", "operator": "exact_match", "value": "3.1.1.101"}},
        {"type": "terminal", "service": "text", "parameters": {"attribute": "rcsb_entry_info.resolution_combined", "operator": "less_or_equal", "value": 2.0}}
      ]
    },
    "return_type": "entry",
    "request_options": {"paginate": {"start": 0, "rows": 20}}
  }'
```

## 4. AlphaFold DB Structure Fetch by UniProt Accession
```bash
ACC="A0A0K8P6T7"
curl -s "https://alphafold.ebi.ac.uk/api/prediction/${ACC}" | python3 -c '
import sys, json
for e in json.load(sys.stdin):
    print(e["entryId"], "pLDDT:", e.get("globalMetricValue"), "CIF:", e["cifUrl"], "PAE:", e.get("paeDocUrl"))
'
```

## 5. Residue Numbering Hygiene (Critical for Enzyme Engineering)

- **Always verify UniProt vs PDB `auth_seq_id` offset** before locking catalytic triads or mapping mutations (e.g., signal peptide cleavage often shifts PDB numbering by 25–30 residues relative to UniProt).
- Always strip crystallographic waters (`HOH`), buffer ions (`GOL`, `EDO`, `SO4`), and alternate conformations (`altloc != 'A'`) when preparing docking/design inputs, while **explicitly preserving catalytic metal ions (`ZN`, `MG`, `FE`, `CA`) and cofactors (`HEM`, `FAD`, `NAD`, `PLP`)**.
