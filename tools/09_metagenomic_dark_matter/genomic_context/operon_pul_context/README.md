# Operon & PUL Context Scanner

![Operon & PUL Context Scanner Banner](assets/banner.jpg)

**Operon & PUL Context Scanner** parses GFF3 and GenBank contig annotations offline and inspects the $\pm W$ flanking ORFs surrounding metagenomic enzyme candidates to quantify genomic neighborhood co-localization evidence.

The scanner extracts all `CDS` records per contig, sorts them by genomic start coordinate, and evaluates annotations across each candidate's $\pm W$ (`window_orfs`) flanking window against six curated marker classes spanning Polysaccharide Utilization Loci (`xylanase_pul`: `SusC`/`SusD`/`TonB`/`RagB` transporters with weight $1.5$, CAZyme GH/CE/CBM partners with weight $1.2$, and `AraC`/`XylR`/`HTCS` regulators with weight $0.9$) and polyester catabolic operons (`petase_cluster`: `MHETase`/`tphA`/`tphB`/`tphC`/`pca` partners with weight $1.5$, aromatic MFS/ABC/`tphK` transporters with weight $1.1$, and `LysR`/`IclR`/`MarR`/`TetR` regulators with weight $0.8$). Each distinct marker class detected in the window contributes its weight once to the candidate's operon synergy score:

$$S_{\text{synergy}}(c) = \sum_{m \in \mathcal{M}(c, W)} w_m, \qquad \mathrm{pul\_or\_operon\_supported}(c) \iff S_{\text{synergy}}(c) \ge 1.5$$

In metagenomic dark-matter enzyme discovery, genomic synteny supplies independent functional evidence when primary sequence identity drops below 30%. Co-localization of an unannotated ORF inside a `SusC`/`SusD` Polysaccharide Utilization Locus (PUL) alongside GH43/GH67 accessory hydrolases supports a hemicellulolytic xylanase role, while adjacency to MHETase and terephthalate degradation (`tphA`/`tphB`/`pca`) operons reinforces putative PETase discovery prior to wet-lab synthesis.

**In ZymeKit:** The standalone wrapper runs purely offline using the Python standard library on `.gff`/`.gbk` files or inline annotation text, emits NDJSON lifecycle events (`VALIDATING`, `READY_TO_EXECUTE`, `EXECUTING`, `EVALUATING`, `SUCCEEDED_FULL`, streamable via `--ndjson`), writes `operon_context.json`, `results.json`, and `events.ndjson` when `output_dir` (`--out`) is specified, and fails cleanly with `INVALID_INPUT` if no CDS features or matching `candidate_ids` are present.

## Installation & Model Weights

- **Check environment**: `bash install.sh --check`
- **Dependencies**: Pure Python standard library (`re`, `json`); no external binaries, third-party packages, or model weights are required.

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify operon_pul_context
python zymekit.py run operon_pul_context --example
python zymekit.py run operon_pul_context --file tools/09_metagenomic_dark_matter/genomic_context/operon_pul_context/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["candidate_contexts_count"], result["pul_supported_count"])
```

```bash
cd tools/09_metagenomic_dark_matter/genomic_context/operon_pul_context
python api.py --file examples/request.json
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `annotation_path` | `string \| null` | Conditional | `null` | Path to a GFF3 (`.gff`/`.gff3`) or GenBank (`.gbk`/`.gbff`/`.gb`) contig annotation file (provide exactly one of `annotation_path`, `gff_text`, or `genbank_text`). |
| `gff_text` | `string \| null` | Conditional | `null` | Inline GFF3 annotation text. |
| `genbank_text` | `string \| null` | Conditional | `null` | Inline GenBank annotation text. |
| `candidate_ids` | `array<string> \| null` | No | `null` | Target CDS `ID` / `locus_tag` identifiers to audit; defaults to the first parsed CDS record when `null`. |
| `window_orfs` | `integer` | No | `5` | Number of upstream and downstream flanking ORFs (`1`–`20`) inspected per candidate on the same contig. |
| `output_dir` | `string \| null` | No | `null` | Optional output directory for writing `operon_context.json`, `results.json`, and `events.ndjson`. |

| Output Field | Type | Description |
|---|---|---|
| `tool` | `string` | Fixed tool identifier (`"operon_pul_context"`). |
| `total_cds_parsed` | `integer` | Total `CDS` features parsed from the input annotation. |
| `window_orfs` | `integer` | Flanking ORF half-window size applied. |
| `candidate_contexts_count` | `integer` | Number of candidate genomic contexts extracted (`>= 1`). |
| `pul_supported_count` | `integer` | Number of candidates reaching `pul_or_operon_supported = true` (`synergy_score >= 1.5`). |
| `contexts` | `array` | Per-candidate context objects (`candidate_id`, `contig_id`, coordinates, `markers_detected`, `operon_systems_detected`, `synergy_score`, `pul_or_operon_supported`, and `neighbors`). |
| `lifecycle_events` | `array` | Ordered NDJSON stage event objects emitted during execution. |

## Limitations & Troubleshooting

- **Annotation Quality:** Marker detection relies on regex matching over GFF3 (`Name`, `gene`, `product`, `Dbxref`, `Note`) and GenBank (`locus_tag`, `gene`, `product`, `note`) qualifiers; unannotated `hypothetical protein` neighbors cannot contribute synergy points.
- **Contig Fragmentation:** Short metagenomic contigs truncate flanking windows at contig boundaries, reducing observable `neighbor_count`.
- **Candidate ID Matching:** Ensure `candidate_ids` match the GFF3 `ID`/`locus_tag`/`Name` or GenBank `locus_tag` field exactly; unmatched IDs return `INVALID_INPUT`.

## Sources & Citation

**Source**:
- https://github.com/Gabriel-QIN/ZymeKit

**License**: Apache-2.0
