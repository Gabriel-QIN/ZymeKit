# Foldseek

![Foldseek Banner](assets/banner.jpg)

**Foldseek** is an ultra-fast protein structure search and alignment engine that searches massive structure databases such as the PDB and AlphaFold DB orders of magnitude faster than traditional geometric aligners while maintaining high fold-retrieval sensitivity. By discretizing local 3D tertiary geometry into a compact structural alphabet, it makes large-scale remote-homology discovery practical within seconds.

Foldseek encodes each residue's 3D tertiary interaction environment into a discrete 20-state 3Di structural sequence, turning geometric database search into high-speed sequence search. It applies MMseqs2-style k-mer prefiltering to narrow millions of candidate structures down to plausible matches, followed by local Smith–Waterman alignment scored with a weighted combination of 3Di structural substitution scores ($S_{\text{3Di}}$) and amino acid substitution scores ($S_{\text{AA}}$), or optional TM-align scoring:

$$S_{\text{total}} = w_{\text{3Di}} S_{3\text{Di}} + w_{\text{AA}} S_{\text{AA}}$$

In enzyme discovery and engineering, Foldseek is used to discover remote structural homologs of uncharacterized or orphan enzymes across AlphaFold DB and RCSB PDB, transfer fold-level functional annotations across low sequence identity, and retrieve structural templates for active-site comparison and redesign.

**In ZymeKit:** This wrapper supports Foldseek Web API searches (`operation="web_search"`, default) against databases such as `afdb50` and `pdb100` in `3diaa` or `tmalign` mode, parallel structure downloads from RCSB PDB and AlphaFold DB (`operation="fetch_pdbs"`, with optional Biotite chain extraction), and local pairwise `foldseek easy-search` comparisons on two inline PDB structures (`operation="local_search"`).

## Installation & Model Weights
- **`web_search` and `fetch_pdbs`**: Python 3.10+ with `requests` (already installed in standard conda environments). No local binary or model weights required. Optional `biotite` enables single-chain extraction when `extract_chain=true`.
- **`local_search`**: requires the `foldseek` binary on `PATH` (tested with `foldseek=10.941cd33`).

Set `TOOL_PREFIX` to use a specific environment for both installation and `--check`. Online installation requires `HTTPS_PROXY` or `https_proxy`.

Run `./install.sh` in this directory to install `foldseek` from Bioconda into `$HOME/.conda/envs/enzyme-foldseek` if you need `local_search`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run foldseek --example
python zymekit.py run foldseek --file tools/structure_analysis/structure_search_and_alignment/foldseek/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/structure_analysis/structure_search_and_alignment/foldseek
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/steineggerlab/foldseek
- https://search.foldseek.com
- https://doi.org/10.1038/s41587-023-01773-0

**License**: GPL-3.0

**Citation**:
```bibtex
@article{vankempen2024foldseek,
  author = {van Kempen, Michel and Kim, Stephanie S. and Tumescheit, Charlotte and Mirdita, Milot and Lee, Jeongjae and Gilchrist, Cameron L. M. and S{\"o}ding, Johannes and Steinegger, Martin},
  title = {Fast and accurate protein structure search with {Foldseek}},
  journal = {Nature Biotechnology},
  year = {2024},
  doi = {10.1038/s41587-023-01773-0}
}
```
