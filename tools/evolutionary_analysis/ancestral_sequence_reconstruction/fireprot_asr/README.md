# FireProt-ASR

![FireProt-ASR Banner](assets/banner.jpg)

**FireProt-ASR** is an automated phylogenetic and ancestral sequence reconstruction workflow designed to generate ancestral protein scaffolds with enhanced thermostability and retained catalytic function.

Starting from a target query protein and a library of homologous sequences (or an existing multiple sequence alignment), the workflow removes extreme-length fragments and redundant homologs, aligns the retained dataset with MAFFT, infers a maximum-likelihood phylogenetic tree and empirical Bayes marginal ancestral states using IQ-TREE (`--ancestral`), and resolves ancestral gaps from clade-level residue occupancy before ranking ancestral candidates along the query lineage by posterior confidence.

In enzyme discovery and protein engineering, FireProt-ASR eliminates manual curation bottlenecks in ancestral reconstruction, producing ranked ancestral variants ready for stability screening and experimental resurrection.

**In ZymeKit:** This wrapper runs a completely offline Python pipeline orchestrating local `mafft` and `iqtree` binaries (resolved via `PATH`, `FIREPROT_ASR_MAFFT`, and `FIREPROT_ASR_IQTREE`) with built-in sequence dereplication, clade gap-consensus handling, and candidate ranking, returning reconstructed ancestral sequences, per-node posterior confidence summaries, aligned FASTA, and labeled Newick trees.

## Installation & Model Weights

FireProt-ASR uses the Python standard library plus local `mafft` and `iqtree` executables. Run `./install.sh --check` when both binaries are on `PATH` (or configured via `FIREPROT_ASR_MAFFT` / `FIREPROT_ASR_IQTREE`), or install a dedicated Conda prefix:

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-fireprot-asr"
./install.sh
conda activate "$TOOL_PREFIX"
./install.sh --check
```

Substitution rate matrices are built into IQ-TREE; no external model weights or network access are required.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run fireprot_asr --example
python zymekit.py run fireprot_asr --file tools/evolutionary_analysis/ancestral_sequence_reconstruction/fireprot_asr/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/evolutionary_analysis/ancestral_sequence_reconstruction/fireprot_asr
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `query_sequence` | `string / null` | no | `None` | Target protein sequence (amino acids) to anchor lineage tracking and candidate ranking. |
| `query_id` | `string` | no | `'Query'` | Identifier assigned to `query_sequence` in the alignment and tree. |
| `homologs_fasta` | `string / null` | no | `None` | Unaligned homologous protein sequences in FASTA format. |
| `aligned_fasta` | `string / null` | no | `None` | Optional pre-aligned MSA in FASTA format (skips dereplication and MAFFT alignment). |
| `outgroup` | `string / null` | no | `None` | Optional taxon ID passed to IQ-TREE `-o` for outgroup rooting. |
| `identity_threshold` | `number` | no | `0.9` | Redundancy dereplication identity threshold (`0.5` to `1.0`). |
| `min_length_ratio` | `number` | no | `0.5` | Minimum homolog length relative to `query_sequence` (`0.1` to `1.0`). |
| `max_length_ratio` | `number` | no | `1.5` | Maximum homolog length relative to `query_sequence` (`1.0` to `3.0`). |
| `model` | `string` | no | `'LG'` | IQ-TREE substitution model (`LG`, `JTT`, `WAG`, `Q.pfam`, `MFP`). |
| `gamma_categories` | `integer / null` | no | `4` | Discrete gamma rate categories (`+G`) for fixed models (`2` to `16`, or `None`). |
| `gap_threshold` | `number` | no | `0.5` | Minimum fraction of non-gap clade tips required to retain a residue at an ancestral site. |
| `posterior_threshold` | `number` | no | `0.8` | Posterior probability cutoff for high-confidence ancestral site counts. |
| `threads` | `integer` | no | `1` | Worker threads passed to MAFFT and IQ-TREE (`1` to `32`). |
| `seed` | `integer` | no | `1` | Random seed passed to IQ-TREE. |
| `timeout` | `integer` | no | `180` | Subprocess timeout in seconds (`5` to `900`). |

| Output Field | Type | Description |
|---|---|---|
| `pipeline` | `string` | Pipeline identifier (`FireProt-ASR (MAFFT + IQ-TREE --ancestral)`). |
| `inference_executed` | `boolean` | Always `True` after IQ-TREE ASR completes. |
| `model_used` | `string` | Substitution model applied (resolved from `.iqtree` when `MFP` is selected). |
| `input_sequence_count` | `integer` | Total sequences before filtering and dereplication. |
| `retained_sequence_count` | `integer` | Sequences retained for tree and ASR inference. |
| `alignment_length` | `integer` | Number of columns in the multiple sequence alignment. |
| `aligned_fasta` | `string` | Multiple sequence alignment used for IQ-TREE. |
| `tree_newick` | `string` | Labeled Newick tree generated by IQ-TREE. |
| `ancestral_fasta` | `string` | Ungapped ancestral sequences ordered by stability rank. |
| `query_lineage_nodes` | `array` | Internal node IDs tracing the query sequence back to the tree root. |
| `top_candidate` | `object / null` | Summary of the highest-ranked ancestral candidate. |
| `ancestors` | `array` | Ranked ancestral nodes with sequences, posterior confidence metrics, and query comparison. |

## Limitations & Troubleshooting

**Hardware:** CPU only. At least 4 non-redundant sequences are required for IQ-TREE ancestral state reconstruction.

Note that unlike the public FireProt-ASR web portal, this offline workflow does not query remote BLAST databases or fold structures with FoldX/Rosetta; supply `homologs_fasta` or `aligned_fasta` directly.

**Troubleshooting:**

If `FileNotFoundError` reports missing `mafft` or `iqtree`, add their bin directory to `PATH` or set `FIREPROT_ASR_MAFFT` and `FIREPROT_ASR_IQTREE`.

## Sources & Citation

**Source**:
- https://loschmidt.chemi.muni.cz/fireprotasr/
- https://doi.org/10.1093/bib/bbaa337

**Citation**:
```bibtex
@article{musil2021fireprotasr,
  author = {Musil, Milos and Khan, Rayyan Tariq and Beier, Andy and Stourac, Jan and Konegger, Hannes and Damborsky, Jiri and Bednar, David},
  title = {{FireProtASR}: A Web Server for Fully Automated Ancestral Sequence Reconstruction},
  journal = {Briefings in Bioinformatics},
  year = {2021},
  volume = {22},
  number = {4},
  pages = {bbaa337},
  doi = {10.1093/bib/bbaa337}
}
```
