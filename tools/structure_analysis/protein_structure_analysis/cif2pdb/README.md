# mmCIF to PDB

## Overview

In-memory mmCIF coordinate conversion with an explicit chain map.

## Background

Biopython MMCIFParser reads author chain and residue IDs. The API reserves existing single-character IDs before assigning replacements. The adapter checks that the input atom-site count matches both the parsed structure and the records written by PDBIO. A skipped site fails the conversion.

## Applications

Export coordinates to software that reads fixed-width PDB files. Retain the chain map alongside the converted text.

## Installation

Run these commands from the toolkit directory on Linux x86_64. Install Conda and set HTTPS_PROXY for package downloads.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-cif2pdb"
./install.sh
./install.sh --check
```

Both commands resolve a relative `TOOL_PREFIX` from the caller’s working directory. An explicit prefix selects Python from its `bin` directory and overrides `PYTHON_BIN`. Reuse requires no proxy. The `--check` option never creates an environment. With `TOOL_PREFIX` unset, `--check` accepts `PYTHON_BIN` to select an existing interpreter.

If the Conda cache lacks the Biopython archive, use a dedicated prefix and a trusted local directory containing Biopython 1.88 and compatible NumPy wheels for Python 3.13. Conda must have Python 3.13, pip and their dependencies cached. The optional command uses offline Conda and installs wheels with the package index disabled. It can also install the pinned release into an existing prefix.

```bash
./install.sh --offline-wheels /path/to/wheels
./install.sh --check
```

## Model weights and dependencies

The [Conda specification](requirements.txt) uses Python 3.13 with Biopython 1.88. No weights or remote services are needed.

## Python API

`run(cif: str) -> dict` returns the result directly. Use `call` with the same arguments for a structured response with `ok`, `tool` and either `result` or `error`.

## Input parameters

| Name | Type | Default | Meaning and constraints |
|---|---|---|---|
| cif | str | required | 1–1,000,000 ASCII characters of mmCIF coordinate data for MMCIFParser. |

## Output parameters

| Name | Type | Meaning |
|---|---|---|
| pdb | str | Converted PDB text |
| chain_map | dict[str, str] | Original chain ID to single-character PDB chain |
| models, atoms | int | Number of models and emitted ATOM or HETATM records |
| input_sha256, output_sha256 | str | SHA-256 of the supplied mmCIF and returned PDB text respectively |

## Usage examples

[View the Python input](example.py) · [View the JSON request](examples/request.json)

The [PDBx/mmCIF input](examples/1ubi.cif) contains ubiquitin coordinates from [RCSB PDB entry 1UBI](https://www.rcsb.org/structure/1UBI). Gemmi 0.7.5 converted the original PDB file to mmCIF, retaining author atom and residue names. The reader takes inline ASCII text. A single model contains 683 atom sites in author chain A, including water molecules. Coordinates are in ångströms.

```bash
"$PYTHON_BIN" example.py
"$PYTHON_BIN" api.py < examples/request.json
```

```python
from pathlib import Path
from api import run

cif = Path("examples/1ubi.cif").read_text(encoding="ascii")
result = run(cif=cif)
assert result["atoms"] == 683 and result["chain_map"] == {"A": "A"}
```

Compare the [request](examples/request.json) and [sample output](examples/response.json). The [two-water fixture](examples/two_waters.cif) exercises a separate case where author chains `AA` and `A` need distinct single-character IDs.

## Advanced options

For file output, write the returned pdb string with ASCII encoding. The API leaves paths and overwrite policy to the caller.

## Hardware requirements

Local CPU only. Inputs and results reside in memory. No GPU is required.

## Limitations

At most 62 chain IDs fit this mapping. PDB precision is limited. Non-coordinate mmCIF metadata and model provenance are outside the conversion. Only inline, uncompressed mmCIF is accepted.

## Troubleshooting

Retain the original mmCIF when coordinates, residue numbers or identifiers exceed PDB field widths. Check author chain IDs and atom-site fields on parser errors.

## License

The original service is a behavioral reference. Its code is absent from this package. Review the [license metadata](license.yaml) before redistribution.

## References

[Legacy handler and dependency](links.yaml) · [Software citation](cite.bib) · [Input and output schema](schema.json)

## Sources, License, and Citation

### Sources

```yaml
legacy_handler: zymeforge.harness.preparation_tools:convert_cif
legacy_operation: cif2pdb
legacy_version: '1'
library: https://biopython.org/
```

### License

```yaml
adapter: unverified
legacy_code: not bundled
weights: none
dependency: https://github.com/biopython/biopython/blob/master/LICENSE.rst
```

### Citation

```bibtex
@misc{cif2pdb,
  title = {ZymeForge cif2pdb},
  note = {Legacy operation 1}
}
@article{biopython, title={Biopython}, doi={10.1093/bioinformatics/btp163}, year={2009}}
```
