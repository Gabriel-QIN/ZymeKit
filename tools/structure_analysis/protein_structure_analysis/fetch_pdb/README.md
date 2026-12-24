# Fetch PDB

## Overview

Retrieve one public RCSB Protein Data Bank structure by accession, check the file and summarize the first coordinate model by author chain. Request the complete coordinate text or a first-model chain export when needed. Python, CLI and MCP requests default to offline mode.

## Background

The original `fetch_pdb` entry delegated several structure providers to the legacy application. This independent implementation covers direct RCSB PDB and PDBx/mmCIF retrieval. Gemmi reads atom sites and author chain identifiers. The reader checks the stated accession, record boundaries, source atom counts and finite Cartesian coordinates before caching a downloaded record.

## Applications

Review the source of an archived structure, verify chain availability or retain an exact copy of the coordinate file with a SHA-256 digest. File integrity alone cannot establish physical or experimental quality.

## Installation

From this directory on Linux x86-64, verify an existing environment with [install.sh](install.sh). It runs the [offline tests](test_api.py) on CPU and does not contact RCSB.

```bash
./install.sh --check
```

For a separate environment, configure `HTTPS_PROXY` for package downloads and use the following commands.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-fetch-pdb"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

With no explicit prefix, the installer tries the active interpreter first. It leaves existing environments unchanged. Both the reused Python 3.13.12 environment and a clean Python 3.13.18 Conda environment passed with Gemmi 0.7.5.

Both commands resolve a relative `TOOL_PREFIX` from the caller’s working directory. An explicit prefix selects Python from its `bin` directory and overrides `PYTHON_BIN`. Reuse requires no proxy. The `--check` option never creates an environment. With `TOOL_PREFIX` unset, `--check` accepts `PYTHON_BIN` to select an existing interpreter.

## Model weights and dependencies

[requirements.txt](requirements.txt) specifies Python 3.13 and Gemmi 0.7.5 from conda-forge. No model weights, GPU or external service are required for offline use. A local cache is optional. The two bundled examples include complete public coordinate records.

## Python API

[api.py](api.py) exposes `run(accession: str, file_format: Format = "mmcif", chain: str | None = None, source: Source = "offline", include_coordinates: bool = False, timeout_seconds: int = 30) -> dict`.

`run` raises exceptions on invalid requests, missing offline records or retrieval failures. `call(**request)` and `call(request)` return `ok`, `tool` and either `result` or a readable `error`. The CLI reads one JSON object from standard input. Success and failure exit with status 0 and 1 respectively.

## Input parameters

| Name | Type | Required | Default | Accepted values and effect |
|---|---|---|---|---|
| `accession` | String | Yes | None | Four ASCII characters, a digit followed by three letters or digits. Case is normalized. Pass `1UBI` and specify any chain separately. |
| `file_format` | String | No | `mmcif` | `mmcif` selects the original RCSB `.cif` file and `pdb` selects the fixed-width `.pdb` file. |
| `chain` | String or null | No | `null` | Exact, case-sensitive author chain ID of 1–8 letters or digits. Null summarizes all author chains of the first model. |
| `source` | String | No | `offline` | `offline` uses only a verified local copy. `cache_first` permits network retrieval after a miss. `refresh` always requests the public accession. |
| `include_coordinates` | Boolean | No | `false` | Include the complete source text or selected chain export in memory. |
| `timeout_seconds` | Integer | No | `30` | Socket timeout in seconds from 1 to 120 for an online request. |

## Output parameters

| Field | Type | Meaning |
|---|---|---|
| `accession`, `file_format` | Strings | Normalized identifier and source encoding |
| `origin`, `url` | Strings | `bundled`, `cache` or `rcsb`, and the fixed public source URL |
| `retrieved_at`, `last_modified` | Strings | UTC acquisition timestamp and publisher's HTTP modification date. The latter is null if unavailable. |
| `sha256`, `bytes` | String and integer | Digest and length of the uncompressed, unmodified source |
| `title`, `method` | Strings or null | Deposited title and experimental method when present |
| `models`, `first_model` | Integers | Total model count and the first model's recorded number |
| `available_chains` | String array | Author chain identifiers in source order for the first model |
| `chains` | Object array | Selected chain IDs with counts of residues and atom sites, including waters, other heteroatoms and alternate atom records |
| `atoms` | Integer | Total selected atom sites in the first model |
| `coordinates` | Object or null | If requested, contains `scope`, ASCII `text`, `bytes` and `sha256` for the returned coordinates. Scope is `source` or `first_model_chain`. |

## Usage examples

[example.py](example.py) uses the public accession [1UBI](https://www.rcsb.org/structure/1UBI) and author chain A. It reads a locally cached record first and otherwise uses the bundled [PDBx/mmCIF](examples/1ubi.cif.gz) or [PDB](examples/1ubi.pdb.gz) snapshot. Both are losslessly gzip-compressed RCSB downloads. The [provenance manifest](examples/provenance.json) records retrieval dates and uncompressed digests. See the [default request](examples/request.json) and [bundled response](examples/response.json).

```bash
python example.py
python example.py --format mmcif
python example.py --format pdb
python api.py < examples/request.json
```

The default is mmCIF. Both formats contain 683 atom sites in one model. Chain A includes 76 amino acid residues and 81 waters. The 157 counted residues include water molecules.

```python
from api import run

record = run("1UBI", file_format="pdb", chain="A", include_coordinates=True)
assert record["models"] == 1 and record["atoms"] == 683
assert record["coordinates"]["scope"] == "first_model_chain"
assert record["coordinates"]["text"].startswith("HEADER")
```

## Advanced options

The default cache is `~/.cache/enzyme-tools/fetch_pdb`. Set `FETCH_PDB_CACHE_DIR` in the local process environment to select a trusted, private cache. The API accepts no paths, arbitrary URLs or request headers. A cache hit uses the recorded source URL and verifies the SHA-256 digest before parsing. A refresh stores the source under its digest and publishes the manifest by atomic rename. Prior revisions can remain in the cache.

Online access requires an HTTP CONNECT proxy in `HTTPS_PROXY` or `https_proxy`. The client verifies the TLS certificate for `files.rcsb.org` and refuses redirects and direct fallback. Only the public accession and file format determine the requested path. The request has no uploaded body. Chain selection occurs locally.

To request an updated public 1UBI record explicitly, use `python example.py --refresh`. To verify live downloads and subsequent cache hits for both formats, use `python test_api.py --online`. These opt-in commands update the configured local cache.

## Hardware requirements

CPU only. Files are limited to 30,000,000 uncompressed bytes each. Parsing and optional coordinate export use additional memory. The largest accepted record has no measured peak memory bound.

## Limitations

This operation handles one four-character PDB accession per request. Other providers, batches, inferred replacements, polymer sequence reconstruction and annotation are outside its scope. Some PDB entries have no legacy PDB export. Choose mmCIF for those entries.

Cartesian coordinates are in ångströms. Full exports preserve original bytes and all models. Chain exports use Gemmi to serialize the selected first-model coordinates in source order. Header fields, source serials, numbering conventions, whitespace and rounding may change. The exported digest covers its own bytes. The source digest always refers to the original record.

## Troubleshooting

- A cache miss in offline mode fails without contacting RCSB. To authorize network access for a public accession, choose `cache_first` or `refresh`.
- A damaged cache record fails its integrity check even in `cache_first` mode. Review the source and use `refresh` to replace the manifest explicitly.
- A missing chain fails the request. Omit `chain` to inspect `available_chains`. Author and label chain identifiers can differ in mmCIF.
- A network error can reflect proxy credentials, TLS validation, timeout or RCSB availability. No other structure provider is substituted.

## License

The [license inventory](license.yaml) distinguishes the independent implementation, Gemmi's MPL 2.0 terms and the wwPDB data policy. Attribute the deposited structure and any associated publication in downstream work.

## References

- [RCSB file download services](https://www.rcsb.org/docs/programmatic-access/file-download-services)
- [1UBI deposition](https://doi.org/10.2210/pdb1UBI/pdb) · [wwPDB usage policy](https://www.wwpdb.org/about/usage-policies)
- [Gemmi documentation](https://gemmi.readthedocs.io/) · [Source record](links.yaml) · [Citations](cite.bib) · [Schema](schema.json)

## Sources, License, and Citation

### Sources

```yaml
legacy_handler: zymeforge.harness.preparation_tools:fetch_structures
legacy_operation: fetch_pdb
legacy_version: '1'
legacy_entrypoint_sha256: 090bbd3165fc4f7b2f6159b4b8661c76c3603391ba3130795abcc90189b06f0a
scope: Direct lookup of one public RCSB PDB accession.
references:
- https://www.rcsb.org/docs/programmatic-access/file-download-services
- https://www.rcsb.org/structure/1UBI
- https://files.rcsb.org/download/1UBI.cif
- https://files.rcsb.org/download/1UBI.pdb
- https://doi.org/10.2210/pdb1UBI/pdb
- https://www.wwpdb.org/about/usage-policies
- https://gemmi.readthedocs.io/
- https://github.com/project-gemmi/gemmi
- https://doi.org/10.1093/nar/gkac1077
```

### License

```yaml
adapter: Independent implementation. See the distribution's license.
legacy_code: No legacy application code is bundled.
weights: none
data: CC0 for the wwPDB archive coordinate records.
reference: https://www.wwpdb.org/about/usage-policies
redistribution: Cite the original structure and depositors. Review the RCSB terms for access to the service.
dependency:
  name: Gemmi
  version: 0.7.5
  license: MPL-2.0
  reference: https://github.com/project-gemmi/gemmi/blob/master/LICENSE.txt
```

### Citation

```bibtex
@misc{pdb1ubi,
  title = {{PDB} entry {1UBI}, ubiquitin},
  publisher = {Worldwide Protein Data Bank},
  doi = {10.2210/pdb1UBI/pdb},
  howpublished = {\url{https://www.rcsb.org/structure/1UBI}}
}

@article{rcsb2023,
  author = {Burley, Stephen K. and others},
  title = {{RCSB} Protein Data Bank},
  journal = {Nucleic Acids Research},
  year = {2023},
  doi = {10.1093/nar/gkac1077}
}

@misc{gemmi,
  title = {{Gemmi} 0.7.5, macromolecular crystallography library},
  howpublished = {\url{https://gemmi.readthedocs.io/}}
}
```
