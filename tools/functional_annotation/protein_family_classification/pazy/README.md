# PAZy

![PAZy Banner](assets/banner.jpg)

**PAZy** (The Plastics-Active Enzymes Database) is an actively curated reference resource cataloging biochemically characterized enzymes with experimental activity or structural evidence against synthetic and bio-based plastic polymers.

PAZy organizes curated polymer-degrading enzymes across polymer classes—including PET, PUR, PA, PE, PBAT, PHA, PBS, PEF, PLA, NR, PC, PP, PS, and PVC—together with amino acid sequences, UniProtKB/PDB/RefSeq/GenBank cross-references, taxonomic metadata, oligomer-only annotations, and peer-reviewed literature DOIs.

In enzyme discovery and protein engineering, PAZy serves as a benchmark panel for identifying plastic-active homologs, comparing candidate hydrolases and oxidoreductases against known PETases and cutinases, and filtering polymer-specific templates by sequence similarity.

**In ZymeKit:** This wrapper performs completely offline lookups, metadata filtering (`polymer`, `accession`, `ec_number`, `organism`, `query`), and optional 4-mer Jaccard plus global sequence identity matching (`sequence`) against a local PAZy snapshot configured via `PAZY_DATA`, with zero network requests at runtime.

## Installation & Model Weights

Run `./install.sh --check` with `PAZY_DATA` pointing to your local PAZy snapshot directory containing `proteins.json`. The core API requires only the Python standard library (Python 3.10+).

```bash
export PAZY_DATA="/path/to/databases/pazy"
./install.sh --check
```

To create a dedicated Conda environment instead, set `TOOL_PREFIX` and `HTTPS_PROXY` and run `./install.sh`:

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-pazy"
./install.sh
conda activate "$TOOL_PREFIX"
./install.sh --check
```

### Snapshot Download

Download the official PAZy snapshot files (`proteins.json`, `proteins.fasta`, `proteins.csv`, `substrates.json`, `filters.json`, `organisms.json`, `literature.json`) from `https://api.pazy.eu/api/` into `$PAZY_DATA`:

```bash
mkdir -p "$PAZY_DATA"
curl -sL "https://api.pazy.eu/api/proteins/json/" -o "$PAZY_DATA/proteins.json"
curl -sL "https://api.pazy.eu/api/proteins/fasta/" -o "$PAZY_DATA/proteins.fasta"
curl -sL "https://api.pazy.eu/api/proteins/csv/" -o "$PAZY_DATA/proteins.csv"
curl -sL "https://api.pazy.eu/api/substrates/" -o "$PAZY_DATA/substrates.json"
curl -sL "https://api.pazy.eu/api/filters/" -o "$PAZY_DATA/filters.json"
curl -sL "https://api.pazy.eu/api/organisms/" -o "$PAZY_DATA/organisms.json"
curl -sL "https://api.pazy.eu/api/literature/" -o "$PAZY_DATA/literature.json"
```

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run pazy --example
python zymekit.py run pazy --file tools/functional_annotation/protein_family_classification/pazy/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/protein_family_classification/pazy
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `polymer` | `string / null` | no | `None` | Polymer substrate abbreviation or name filter (e.g., `PET`, `PUR`, `PA`, `PE`, `PBAT`, `PHA`, `PBS`, `PEF`, `PLA`, `PCL`). |
| `accession` | `string / null` | no | `None` | Exact database accession filter (UniProtKB, PDB, RefSeq_Protein, or GenBank/ENA CDS). |
| `ec_number` | `string / null` | no | `None` | Optional EC number or class prefix filter when present in snapshot metadata. |
| `organism` | `string / null` | no | `None` | Case-insensitive organism, domain, or phylum substring filter. |
| `query` | `string / null` | no | `None` | Case-insensitive substring search across enzyme names, accessions, organisms, substrates, and literature. |
| `sequence` | `string / null` | no | `None` | Optional query protein sequence for offline 4-mer Jaccard and global sequence identity ranking. |
| `verified_only` | `boolean` | no | `False` | Restrict results to experimentally verified PAZy entries. |
| `exclude_oligomer_only` | `boolean` | no | `False` | When filtering by polymer, exclude entries supported only by oligomer activity. |
| `min_identity` | `number` | no | `0.0` | Minimum global sequence identity threshold (`0.0` to `1.0`) when `sequence` is provided. |
| `limit` | `integer` | no | `20` | Maximum number of matched enzyme records to return (`1` to `200`). |

| Output Field | Type | Description |
|---|---|---|
| `database` | `string` | Constant identifier `'PAZy'`. |
| `inference_executed` | `boolean` | Always `False` for offline snapshot lookup. |
| `total_records` | `integer` | Total curated entries in the loaded PAZy snapshot. |
| `matched_count` | `integer` | Total entries matching all active filters. |
| `returned_count` | `integer` | Number of records returned after applying `limit`. |
| `available_polymers` | `array` | Sorted list of polymer abbreviations present in the snapshot. |
| `records` | `array` | Matched enzyme records with sequence, taxonomy, substrates, PDB IDs, literature DOIs, and optional similarity scores. |

## Limitations & Troubleshooting

**Hardware:** CPU only. All 505+ snapshot records are loaded in memory.

Coverage reflects the downloaded local snapshot; public PAZy JSON exports omit explicit EC number fields for most entries, so filtering by `ec_number` returns zero matches unless EC annotations are present in the snapshot metadata.

**Troubleshooting:**

If `FileNotFoundError` reports missing `proteins.json`, verify `PAZY_DATA` points to the snapshot directory and contains `proteins.json`.

## Sources & Citation

**Source**:
- https://www.pazy.eu/
- https://www.pazy.eu/api-docs
- https://doi.org/10.1093/nar/gkag1026
- https://doi.org/10.1002/prot.26325

**Citation**:
```bibtex
@article{feuerriegel2026pazy,
  author = {Feuerriegel, Golo and Ackers, Bjarne and P{\'e}rez-Garc{\'i}a, Pablo and Pleiss, J{\"u}rgen and Streit, Wolfgang R.},
  title = {{PAZy}: an expanded and actively maintained database of experimentally validated plastic-active enzymes},
  journal = {Nucleic Acids Research},
  year = {2026},
  doi = {10.1093/nar/gkag1026}
}

@article{buchholz2022pazy,
  author = {Buchholz, Patrick C. F. and Feuerriegel, Golo and Zhang, Hongli and Perez-Garcia, Pablo and Nover, Lena-Luisa and Chow, Jennifer and Streit, Wolfgang R. and Pleiss, J{\"u}rgen},
  title = {Plastics degradation by hydrolytic enzymes: The plastics-active enzymes database--{PAZy}},
  journal = {Proteins: Structure, Function, and Bioinformatics},
  year = {2022},
  volume = {90},
  number = {7},
  pages = {1443--1456},
  doi = {10.1002/prot.26325}
}
```
