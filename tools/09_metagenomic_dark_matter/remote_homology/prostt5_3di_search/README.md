# ProstT5 3Di Remote Search

![ProstT5 3Di Remote Search Banner](assets/banner.jpg)

**ProstT5 3Di Remote Search** translates query and target amino-acid sequences directly into Foldseek 3Di structural alphabet tokens without full 3D structure folding, enabling remote structural homology detection below the 30% sequence-identity twilight zone.

When local ProstT5 checkpoints are mounted, the workflow runs offline `<AA2fold>` encoder–decoder translation (`local_files_only=True`) over each sequence (up to 510 residues, mapping rare `U/Z/O/B` residues to `X`) using greedy decoding to generate lowercase 3Di strings. Query–target pairs are ranked by 3Di 3-mer Jaccard similarity $J_{3\text{Di}}$ alongside a fast 5-mer amino-acid sequence identity proxy $\hat{I}_{5\text{-mer}}$, flagging candidates that exhibit structural token conservation despite twilight-zone sequence divergence:

$$J_{3\text{Di}}(q, t) = \frac{|K_3(s_q^{3\text{Di}}) \cap K_3(s_t^{3\text{Di}})|}{|K_3(s_q^{3\text{Di}}) \cup K_3(s_t^{3\text{Di}})|}, \qquad \mathrm{remote\_homolog}(q, t) \iff \left(J_{3\text{Di}}(q, t) \ge 0.12\right) \land \left(\hat{I}_{5\text{-mer}}(q, t) < 0.30\right)$$

In metagenomic dark-matter enzyme discovery, ProstT5 3Di Remote Search rescues divergent glycoside hydrolase (GH10/GH11) xylanases, $\alpha/\beta$-hydrolase PETases, and unannotated esterases from non-redundant cluster representatives that fail conventional BLAST or DIAMOND homology screens. Detecting fold-level similarity directly from sequence narrows large environmental libraries to structurally plausible catalytic scaffolds prior to Merizo domain splitting and 3D catalytic triad auditing.

**In ZymeKit:** The standalone wrapper runs offline local ProstT5 `<AA2fold>` translation when `PROSTT5_3DI_SEARCH_DATA` or `PROSTT5_DATA` points to a verified checkpoint (`config.json`, `spiece.model`, and `pytorch_model.bin` or `model.safetensors`). If weights are absent and `backend="auto"` with `allow_hmmer_fallback=true`, it transparently falls back to local `hmmbuild --symfrac 0` + `hmmsearch --max` profile scanning and records `backend_used="hmmer_max_fallback"` and `weights_status="WEIGHTS_MISSING"`; otherwise missing weights raise `WEIGHTS_MISSING`, and missing HMMER binaries raise `BACKEND_UNAVAILABLE`. The wrapper emits NDJSON lifecycle events (`VALIDATING`, `READY_TO_EXECUTE`, `EXECUTING`, `EVALUATING`, `SUCCEEDED_FULL`) and writes `results.json` and `events.ndjson` when `output_dir` (`--out`) is specified.

## Installation & Model Weights

- **Check environment**: `bash install.sh --check`
- **Install Python dependencies**: `bash install.sh` or `pip install -r requirements.txt` (`torch>=2.1`, `transformers>=4.40`, `sentencepiece>=0.1.99`).
- **Optional HMMER fallback**: `conda install -c bioconda hmmer` to provide `hmmbuild` and `hmmsearch` on `PATH`.
- **Model weights**: Download [Rostlab/ProstT5](https://huggingface.co/Rostlab/ProstT5) into a local directory containing `config.json`, `spiece.model`, and `pytorch_model.bin` (or `model.safetensors`), then export `PROSTT5_3DI_SEARCH_DATA` (or `PROSTT5_DATA`):

```bash
export PROSTT5_3DI_SEARCH_DATA="/path/to/ProstT5"
```

The wrapper enforces `local_files_only=True` and never downloads weights at runtime.

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify prostt5_3di_search
python zymekit.py run prostt5_3di_search --example
python zymekit.py run prostt5_3di_search --file tools/09_metagenomic_dark_matter/remote_homology/prostt5_3di_search/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["backend_used"], result["weights_status"], result["hit_count"])
```

```bash
cd tools/09_metagenomic_dark_matter/remote_homology/prostt5_3di_search
python api.py --file examples/request.json
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `query_fasta_path` | `string \| null` | Conditional | `null` | Path to a query protein FASTA file (mutually exclusive with `query_sequences`). |
| `query_sequences` | `string \| null` | Conditional | `null` | Inline query protein FASTA text (mutually exclusive with `query_fasta_path`). |
| `target_fasta_path` | `string \| null` | Conditional | `null` | Path to a target protein FASTA file (mutually exclusive with `target_sequences`). |
| `target_sequences` | `string \| null` | Conditional | `null` | Inline target protein FASTA text (mutually exclusive with `target_fasta_path`). |
| `backend` | `string` | No | `"auto"` | Execution backend: `"auto"`, `"prostt5"`, or `"hmmer_max"`. |
| `allow_hmmer_fallback` | `boolean` | No | `true` | Allow transparent fallback to `hmmsearch --max` in `"auto"` mode when ProstT5 weights are absent; if `false`, fails with `WEIGHTS_MISSING`. |
| `device` | `string` | No | `"auto"` | Inference device for ProstT5 (`"auto"`, `"cpu"`, or `"cuda"`). |
| `top_k` | `integer` | No | `10` | Maximum top-ranked hits retained per query (`1`–`200`). |
| `output_dir` | `string \| null` | No | `null` | Optional output directory for writing `results.json` and `events.ndjson`. |

| Output Field | Type | Description |
|---|---|---|
| `tool` | `string` | Fixed tool identifier (`"prostt5_3di_search"`). |
| `backend_used` | `string` | Actual backend executed (`"prostt5_3di"` or `"hmmer_max_fallback"`). |
| `weights_status` | `string` | Local checkpoint audit status (`"LOCAL_CHECKPOINT_VERIFIED"`, `"WEIGHTS_MISSING"`, or `"BYPASSED_BY_USER"`). |
| `query_count` | `integer` | Number of query protein records searched. |
| `target_count` | `integer` | Number of target protein records searched. |
| `hit_count` | `integer` | Total hits returned across all queries. |
| `query_3di_sequences` | `object` | Mapping of `query_id` to predicted 3Di token strings under `prostt5_3di` (empty `{}` under `hmmer_max_fallback`). |
| `hits` | `array` | Ranked hit objects (`query_id`, `target_id`, `structural_3di_similarity`, `sequence_kmer_identity`, `remote_homolog_candidate`; plus `hmmer_bitscore` and `hmmer_evalue` under `hmmer_max_fallback`). |
| `lifecycle_events` | `array` | Ordered NDJSON stage event objects emitted during execution. |

## Limitations & Troubleshooting

- **Sequence Length & Hardware:** ProstT5 truncates inputs to 510 residues to fit T5's 512-token context budget; CUDA GPU is recommended for large query/target sets.
- **Missing Weights vs. Fallback:** To require strict 3Di translation without HMMER fallback, set `backend="prostt5"` or `allow_hmmer_fallback=false` and configure `PROSTT5_3DI_SEARCH_DATA`.
- **HMMER Fallback Requirements:** Fallback mode requires both `hmmbuild` and `hmmsearch` on `PATH`; otherwise `BACKEND_UNAVAILABLE` is returned.

## Sources & Citation

**Source**:
- https://github.com/mheinzinger/ProstT5
- https://huggingface.co/Rostlab/ProstT5
- https://doi.org/10.1093/nargab/lqae150

**License**: MIT

**Citation**:
```bibtex
@article{Heinzinger2024,
  author = {Heinzinger, Michael and Weissenow, Konstantin and Gomez Sanchez, Joaquin and Henkel, Adrian and Mirdita, Milot and Steinegger, Martin and Rost, Burkhard},
  title = {Bilingual language model for protein sequence and structure},
  journal = {NAR Genomics and Bioinformatics},
  year = {2024},
  volume = {6},
  number = {4},
  pages = {lqae150},
  doi = {10.1093/nargab/lqae150}
}
```
