# Foldseek

Perform ultra-fast protein structure search and pairwise alignment using the 3Di structural alphabet. and [Foldseek Web Server](https://search.foldseek.com).

## What It Does

**Foldseek** is an ultra-fast protein structure search and alignment engine that searches massive structure databases (such as PDB and AlphaFold DB) orders of magnitude faster than traditional aligners like Dali or TM-align while maintaining high fold-retrieval sensitivity. By discretizing local 3D geometry into the compact 3Di alphabet, it makes large-scale remote-homology discovery, structural annotation of uncharacterized enzymes, and hit retrieval practical within seconds.

**Supported operations in ZymeKit:**
- **`operation="web_search"`** (default when no local pair is supplied): submits a query PDB to `https://search.foldseek.com/api/ticket`, polls ticket status until `COMPLETE`, and returns ranked structural hits with E-values, scores, sequence identity, alignment coordinates, and extracted `target_id` values.
- **`operation="fetch_pdbs"`**: downloads hit PDB/mmCIF files in parallel via `ThreadPoolExecutor` from RCSB PDB (`files.rcsb.org`) and AlphaFold DB (`alphafold.ebi.ac.uk`), with retries, atomic writes, and optional Biotite chain extraction.
- **`operation="local_search"`**: compares two inline PDB structures using a locally installed `foldseek` binary (`easy-search --exhaustive-search 1 --alignment-type 2`).

## How It Works

Foldseek encodes each residue's 3D tertiary interaction environment into a discrete 20-state 3Di structural sequence, turning complex geometric search into high-speed sequence search. It applies MMseqs2-style k-mer prefiltering to rapidly narrow millions of candidate structures down to plausible matches, followed by local Smith–Waterman alignment scored with a weighted combination of 3Di structural substitution scores ($S_{\text{3Di}}$) and amino-acid substitution scores ($S_{\text{AA}}$). This hybrid scoring preserves high sensitivity across low-sequence-identity folds at near-sequence-search speed.

$$S_{\text{total}} = w_{\text{3Di}} S_{3\text{Di}} + w_{\text{AA}} S_{\text{AA}}$$

## Installation & Model Weights
- **`web_search` and `fetch_pdbs`**: Python 3.10+ with `requests` (already installed in standard conda environments). No local binary or model weights required. Optional `biotite` enables single-chain extraction when `extract_chain=true`.
- **`local_search`**: requires the `foldseek` binary on `PATH` (tested with `foldseek=10.941cd33`).

Set `TOOL_PREFIX` to use a specific environment for both installation and `--check`. Online installation requires `HTTPS_PROXY` or `https_proxy`.

Run `./install.sh` in this directory to install `foldseek` from Bioconda into `$HOME/.conda/envs/enzyme-foldseek` if you need `local_search`.

## Quickstart
```python
# 1. Web API structure search (default)
from api import run
result = run(
    operation="web_search",
    query_path="examples/1ubi.pdb",
    databases=["pdb100"],
    max_hits=10,
)

# 2. Parallel PDB/mmCIF download
fetched = run(
    operation="fetch_pdbs",
    identifiers=["1ubi", "P0CG48"],
    output_dir="./fetched_structures",
    max_workers=4,
)

# 3. Local pairwise search (requires foldseek binary on PATH)
from example import request
pairwise = run(operation="local_search", **request)
```

```bash
# Standalone CLI via stdin JSON
python api.py < examples/request.json

# Interactive notebook
jupyter notebook example.ipynb
```

## Parameters & Outputs
See `schema.json` for full parameter definitions and defaults.

| Operation | Required Inputs | Key Outputs |
|---|---|---|
| `web_search` | `query_pdb` or `query_path` | `ticket_id`, `status`, `download_url`, `total_hits_by_database`, `hits` |
| `fetch_pdbs` | `identifiers`, `output_dir` | `requested`, `available`, `failed`, `files`, `failures` |
| `local_search` | `first`, `second` | `hits` (`aligned_length`, `query_tm`, `target_tm`, `rmsd_angstrom`, `evalue`) |

When `operation` is omitted, `identifiers` dispatches to `fetch_pdbs`, `first` + `second` dispatches to `local_search`, and everything else defaults to `web_search`.

## Limitations & Troubleshooting
- `web_search` submits query coordinates to the public Foldseek server (`search.foldseek.com`), which is subject to remote availability and rate limits. Use `proxy` or `HTTPS_PROXY` / `HTTP_PROXY` if behind a proxy.
- `fetch_pdbs` retrieves structures from RCSB PDB and AlphaFold DB (trying AFDB `v6`, `v4`, `v3`). Set `extract_chain=true` (requires `biotite`) to save single-chain PDB files for specific author chains (including multi-character mmCIF chains).
- `local_search` is CPU only and requires the `foldseek` binary on `PATH` and a writable temporary directory.

## Sources, License, and Citation

### Sources

```yaml
publication: https://doi.org/10.1038/s41587-023-01773-0
web_server: https://search.foldseek.com
reference_scripts:
  - https://github.com/Gabriel-QIN/unZipro/blob/master/script/foldseek_api.py
  - https://github.com/Gabriel-QIN/unZipro/blob/master/script/fetch_PDB_parallel.py
```

### License

```yaml
example: PDB 1UBI (RCSB PDB, CC0)
redistribution: Consult original and bundled dependency notices.
software: GPL-3.0 for the tested distribution
source: https://github.com/steineggerlab/foldseek
weights: none
```

### Citation

```bibtex
@article{foldseek,
  title={Fast and accurate protein structure search with Foldseek},
  doi={10.1038/s41587-023-01773-0}
}
```
