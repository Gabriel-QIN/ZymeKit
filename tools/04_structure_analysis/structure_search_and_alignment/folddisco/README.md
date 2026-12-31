# Folddisco

![Folddisco Banner](assets/banner.jpg)

**Folddisco** is a fast 3D structural motif and catalytic site search engine that finds discontinuous residue constellations (such as enzyme catalytic triads, metal-binding sites, and active-site geometries) across large protein structure databases.

Folddisco encodes pairwise residue geometries (distances and relative orientations) into discrete geometric hashes stored in an inverted index. At query time, it retrieves candidate structures matching the query motif's geometric hashes, performs C-alpha graph matching and RMSD/TM-score superposition, and ranks hits by inverse document frequency (IDF), matched node count, and structural RMSD.

In enzyme discovery and protein engineering, Folddisco enables rapid screening of PDB or AlphaFoldDB libraries for convergent catalytic triads, remote active-site homologs, and novelty verification of de novo designed enzyme active sites.

**In ZymeKit:** Executes the local `folddisco` binary via `api.py` and `schema.json` to index directories of PDB/mmCIF structures (`index`), query prebuilt inverted indexes (`query`), or run both steps in one call (`index_and_query`).

## Installation & Model Weights

Install the precompiled release binary:

```bash
./install.sh
./install.sh --check
```

Or point to an existing binary with `FOLDDISCO_BIN=/path/to/folddisco`. Folddisco is a deterministic geometric hashing tool and requires no neural network weights or GPU.

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify folddisco
python zymekit.py run folddisco --example
python zymekit.py run folddisco --file tools/structure_analysis/structure_search_and_alignment/folddisco/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

```bash
cd tools/structure_analysis/structure_search_and_alignment/folddisco
FOLDDISCO_BIN=/path/to/folddisco python api.py < examples/request.json
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `string` | No | `"index_and_query"` | One of `"index"`, `"query"`, or `"index_and_query"`. |
| `pdb_dir` | `string` | Conditional | `null` | Directory of PDB/mmCIF structures or Foldcomp DB (required for `index` and `index_and_query`). |
| `index_path` | `string` | Conditional | `null` | Index prefix path (required for `query`; optional for `index`/`index_and_query`). |
| `query_pdb` | `string` | Conditional | `null` | Query PDB/mmCIF structure path containing the motif. |
| `motif_residues` | `string` | Conditional | `null` | Comma-separated motif residue list (e.g. `"A179,A204,A289"`). |
| `query_file` | `string` | No | `null` | Batch query file alternative to `query_pdb` + `motif_residues`. |
| `out_dir` | `string` | No | `null` | Output directory for index files and TSV hit table. |
| `threads` | `integer` | No | `4` | Number of CPU threads. |
| `distance_tol` | `number` | No | `0.5` | Distance tolerance in Angstroms. |
| `angle_tol` | `number` | No | `5.0` | Angle tolerance in degrees. |
| `ca_distance` | `number` | No | `1.0` | C-alpha distance threshold in Angstroms. |
| `rmsd_threshold` | `number` | No | `null` | Optional maximum RMSD cutoff in Angstroms. |
| `top_n` | `integer` | No | `null` | Optional maximum number of hits returned. |
| `per_structure` | `boolean` | No | `false` | Aggregate hits per target structure. |
| `sensitive` | `boolean` | No | `false` | Enable sensitive search mode for deformed motifs. |
| `aa_subst` | `string` | No | `null` | Optional substitution mode (`"blosum62"`, `"group"`, `"size"`). |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` | Executed operation name. |
| `index_path` | `string` | Prefix path of the Folddisco index used. |
| `output_tsv` | `string` | Path to the Folddisco TSV results file. |
| `n_hits` | `integer` | Number of matched motif hits. |
| `hits` | `array<object>` | Parsed hit records (`tid`, `node_count`, `idf`, `rmsd`, `matching_residues`, `query_residues`). |

## Limitations & Troubleshooting

- Runs on CPU only; multi-threading scales with `-t`/`threads`.
- Query motifs require at least 2–3 residues with valid backbone coordinates in `query_pdb`.
- If `folddisco` is not on `PATH`, set `FOLDDISCO_BIN` or run `./install.sh`.

## Sources & Citation

**Source**:
- https://github.com/steineggerlab/folddisco

**License**: MIT

**Citation**:
```bibtex
@article{kim2025folddisco,
  title = {Folddisco: fast and sensitive structural motif search across large protein databases},
  author = {Kim, Hyunbin and Steinegger, Martin},
  journal = {bioRxiv},
  year = {2025}
}
```
