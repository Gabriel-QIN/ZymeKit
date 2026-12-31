# antiSMASH

![antiSMASH Banner](assets/banner.jpg)

**antiSMASH** (antibiotics & Secondary Metabolite Analysis Shell) is a comprehensive genome-mining pipeline for detecting, classifying, and annotating secondary metabolite biosynthetic gene clusters (BGCs) in bacterial and fungal genomes.

antiSMASH identifies core biosynthetic enzymes and signature domains across NRPS, PKS, RiPP, terpene, siderophore, and hybrid pathways using profile HMM rules, and optionally compares detected regions against curated reference clusters in the MIBiG repository via KnownClusterBlast and ClusterCompare.

In enzyme discovery and natural product engineering, antiSMASH maps biosynthetic gene clusters to product classes, highlights core and tailoring enzymes within cluster boundaries, and prioritizes novel enzymatic scaffolds for heterologous expression and pathway engineering.

**In ZymeKit:** This wrapper runs local `antismash` 7.x BGC detection (`operation="annotate"`) against offline databases configured via `ANTISMASH_DATA`, returning detected regions (`region_id`, `product_types`, `start`, `end`, `most_similar_cluster`, `enzymes`), and also supports `operation="inspect_report"` to parse existing antiSMASH JSON or GenBank outputs.

## Installation & Model Weights

antiSMASH 7.x and its reference databases are configured via `ANTISMASH_DATA` and `PATH`. Run `./install.sh --check` to verify `antismash --version`, database prerequisites, and `test_api.py`:

```bash
export ANTISMASH_DATA="/path/to/databases/antismash"
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-antismash"
./install.sh
conda activate "$TOOL_PREFIX"
download-antismash-databases --database-dir "$ANTISMASH_DATA"
./install.sh --check
```

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run antismash --example
python zymekit.py run antismash --file tools/functional_annotation/protein_family_classification/antismash/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/protein_family_classification/antismash
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `sequence_input` | `string / null` | no | `None` | DNA sequence in FASTA or GenBank format (inline text or readable file path) for `operation='annotate'`. |
| `operation` | `string` | no | `'annotate'` | Run local antiSMASH annotation (`annotate`) or parse an existing report (`inspect_report`). |
| `input_format` | `string` | no | `'auto'` | Input format (`auto`, `fasta`, or `genbank`). |
| `taxon` | `string` | no | `'bacteria'` | Taxonomic classification (`bacteria` or `fungi`). |
| `genefinding_tool` | `string` | no | `'prodigal'` | Gene prediction tool (`prodigal`, `prodigal-m`, `glimmerhmm`, `none`). |
| `minimal` | `boolean` | no | `True` | Run core detection modules quickly (`--minimal`). |
| `cb_knownclusters` | `boolean` | no | `False` | Enable KnownClusterBlast comparisons against MIBiG (`--cb-knownclusters`). |
| `cpus` | `integer` | no | `2` | CPU thread count passed to `--cpus` (`1` to `32`). |
| `timeout` | `integer` | no | `300` | Subprocess timeout in seconds (`10` to `1800`). |
| `report` | `string / null` | no | `None` | Existing antiSMASH JSON or GenBank report text/path for `operation='inspect_report'`. |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` | Operation executed (`annotate` or `inspect_report`). |
| `tool` | `string` | Constant identifier `'antiSMASH'`. |
| `antismash_version` | `string` | antiSMASH version recorded in the output JSON. |
| `inference_executed` | `boolean` | `True` for `annotate`; `False` for `inspect_report`. |
| `taxon` | `string` | Taxonomic setting (`bacteria` or `fungi`). |
| `record_count` | `integer` | Number of sequence records processed. |
| `region_count` | `integer` | Total BGC regions identified across all records. |
| `product_counts` | `object` | Counts of identified regions grouped by product type. |
| `regions` | `array` | Detected regions with coordinates, product types, KnownClusterBlast match, and contained CDS enzymes. |

## Limitations & Troubleshooting

**Hardware:** CPU only. Full genome assemblies with `--minimal=False` and KnownClusterBlast take longer and benefit from higher `cpus` and `timeout`.

For unannotated FASTA contigs, set `genefinding_tool='prodigal'` (bacteria) or `'glimmerhmm'` (fungi); `genefinding_tool='none'` is intended for annotated GenBank inputs.

**Troubleshooting:**

If `FileNotFoundError` reports missing `ANTISMASH_DATA`, set `ANTISMASH_DATA` to the directory populated by `download-antismash-databases --database-dir ...` and verify with `antismash --databases "$ANTISMASH_DATA" --check-prereqs`.

## Sources & Citation

**Source**:
- https://antismash.secondarymetabolites.org/
- https://github.com/antismash/antismash
- https://doi.org/10.1093/nar/gkad344

**License**: AGPL-3.0

**Citation**:
```bibtex
@article{blin2023antismash7,
  author = {Blin, Kai and Shaw, Simon and Augustijn, Hannah E. and Reitz, Zachary L. and Biermann, Friederike and Alanjary, Mohammad and Fetter, Artem and Terlouw, Barbara R. and Metcalf, William W. and Helfrich, Eric J. N. and van Wezel, Gilles P. and Medema, Marnix H. and Weber, Tilmann},
  title = {{antiSMASH} 7.0: new and improved predictions for detection, regulation, chemical structures and visualisation},
  journal = {Nucleic Acids Research},
  year = {2023},
  volume = {51},
  number = {W1},
  pages = {W46--W50},
  doi = {10.1093/nar/gkad344}
}
```
