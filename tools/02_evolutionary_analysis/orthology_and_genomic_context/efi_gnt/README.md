# EFI-GNT

![EFI-GNT Banner](assets/banner.jpg)

**EFI-GNT** is the Enzyme Function Initiative Genome Neighborhood Tool, a genomic-context analysis companion to EFI-EST that leverages the co-localization of functionally linked genes in prokaryotic operons and fungal gene clusters. It helps infer biochemical pathways and substrate specificity for uncharacterized enzymes by examining their conserved chromosomal neighbors.

In the full EFI-GNT workflow, sequence clusters from an EFI-EST sequence similarity network are mapped onto bacterial, archaeal, and fungal genomes to collect 5'- and 3'-flanking genes within a defined genomic window. These flanking genomic contexts are aggregated into Genome Neighborhood Diagrams (GNDs) and Genome Neighborhood Networks (GNNs) summarizing co-occurring Pfam families.

In enzyme discovery and engineering, EFI-GNT reveals partner enzymes, transporters, and transcriptional regulators that repeatedly co-occur with a target family, accelerating pathway elucidation and hypothesis generation for unknown enzyme reactions.

**In ZymeKit:** This wrapper is a GND report reader only that loads 1 to 100 supplied neighborhood records into a temporary SQLite database and runs the official Perl EFI-GNT GND reader (`reader.pl`) to return per-record neighbor observation counts in input order. It does not query genome databases or infer new gene neighborhoods.

## Installation & Model Weights

Use Linux x86_64 with Conda, Bash, curl, tar and sha256sum. Run from this directory and set HTTPS_PROXY for downloads.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-efi_gnt"
./install.sh
export PYTHON_BIN="$TOOL_PREFIX/bin/python"
./install.sh --check
```

For a prepared environment, run only `./install.sh --check`. It uses `$TOOL_PREFIX/bin/python` when the prefix is set, otherwise `PYTHON_BIN` or the active `python`. The check runs the bundled tests offline. Relative paths for `TOOL_PREFIX` and `SOURCE_ARCHIVE` start in the caller's working directory. Installation adds missing source files and leaves existing files in place.

The [Conda package list](requirements.txt) specifies Python 3.10, Perl, DBI, the SQLite driver and JSON support. The installer extracts GND Reader, Schema and Sequence Type modules to `opt/evolution/EST/lib` under the prefix. No model weights or external database are required.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run efi_gnt --example
python zymekit.py run efi_gnt --file tools/evolutionary_analysis/orthology_and_genomic_context/efi_gnt/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/evolutionary_analysis/orthology_and_genomic_context/efi_gnt
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `records` | `array` | yes | `—` | GND records in the original order. No sequence or database lookup. |
| `timeout` | `integer` | no | `30` | Perl reader timeout in seconds. |

| Output Field | Type | Description |
|---|---|---|
| `records` | `array` |  |

## Limitations & Troubleshooting

This summary cannot infer new neighbors, search genomes or handle tables larger than the documented limits. Duplicate neighbor IDs count as separate observations.

For Perl module errors, verify that the prefix contains DBI and DBD::SQLite. If the reader fails to load, check that reader.pl was copied with api.py and the prefix contains the pinned modules.

## Sources & Citation

**Source**:
- https://efi.igb.illinois.edu/efi-gnt/
- https://github.com/EnzymeFunctionInitiative/EST
- https://doi.org/10.1021/acs.biochem.9b00735

**License**: GPL-3.0-only

**Citation**:
```bibtex
@article{zallot2019efi,
  title = {The {EFI} Web Resource for Genomic Enzymology Tools: Leveraging Protein, Genome, and Metagenome Databases to Discover Novel Enzymes and Metabolic Pathways},
  author = {Zallot, R{\'e}mi and Oberg, Nils and Gerlt, John A.},
  journal = {Biochemistry},
  year = {2019},
  volume = {58},
  number = {41},
  pages = {4169--4182},
  doi = {10.1021/acs.biochem.9b00735}
}
```
