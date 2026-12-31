# RetroBioCat

![RetroBioCat Banner](assets/banner.jpg)

**RetroBioCat** is a computer-aided synthesis planning (CASP) tool for multi-step biocatalytic retrosynthesis using curated enzymatic reaction rules and RDKit reaction SMARTS.

RetroBioCat applies reverse biocatalytic transformation templates (`RetroBioCatExpander` from `RetroBioCat-2`) recursively from a target product SMILES, matches proposed transformations against curated literature precedents, assigns candidate enzyme classes (such as `IRED`, `AmDH`, `TA`, `KRED`, `CAR`, `Amidase`), and scores precursor complexity with SCScore.

In biocatalysis and enzyme cascade design, RetroBioCat identifies multi-step enzymatic routes from simple starting materials to chiral amines, alcohols, esters, and pharmaceutical intermediates.

**In ZymeKit:** This toolkit runs local multi-step biocatalytic retrosynthesis planning using `rbc2` (`RetroBioCatExpander` + `SCScore`) and RDKit, returning ranked multi-step routes with candidate enzyme classes and literature precedents.

## Installation & Model Weights

```bash
./install.sh
./install.sh --check
```

Curated biocatalytic reaction rules (`rxns_yaml.yaml`), literature activity precedents (`trial_activity_data.xlsx`), and SCScore weights are bundled with the `rbc2` package (`willfinnigan/RetroBioCat-2`).

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify retrobiocat
python zymekit.py run retrobiocat --example
python zymekit.py run retrobiocat --file tools/functional_annotation/reaction_informatics/retrobiocat/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

```bash
cd tools/functional_annotation/reaction_informatics/retrobiocat
python api.py < examples/request.json
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `target_smiles` | `string` | Yes | — | Target product molecule in SMILES notation. |
| `max_steps` | `integer` | No | `2` | Maximum retrosynthetic depth (1 to 5 steps). |
| `max_routes` | `integer` | No | `10` | Maximum ranked routes to return (1 to 50). |
| `max_branching` | `integer` | No | `5` | Maximum reaction expansions per intermediate (1 to 15). |
| `require_precedent` | `boolean` | No | `false` | Require matched literature precedent for each step. |

| Output Field | Type | Description |
|---|---|---|
| `model` | `string` | Backend identifier (`"RetroBioCat-2 (rbc2 RetroBioCatExpander + SCScore)"`). |
| `inference_executed` | `boolean` | Always `true` on successful execution. |
| `target_smiles` | `string` | Canonical RDKit SMILES of the target product. |
| `target_complexity` | `number` | SCScore synthetic complexity of the target product. |
| `max_steps` | `integer` | Maximum retrosynthetic depth requested. |
| `num_routes` | `integer` | Number of unique routes returned. |
| `routes` | `array<object>` | Ranked multi-step routes with enzyme classes, precursors, and precedents. |

## Limitations & Troubleshooting

- Runs entirely on CPU with RDKit and bundled `rbc2` curated rules; no GPU, MongoDB, Redis, or TensorFlow runtime is required.
- Uses curated biocatalytic templates (`RetroBioCatExpander`); molecules lacking matching enzymatic functional groups return `num_routes: 0`.

## Sources & Citation

**Source**:
- https://github.com/willfinnigan/RetroBioCat-2
- https://github.com/willfinnigan/retrobiocat
- https://doi.org/10.1038/s41929-020-00556-z

**Citation**:
```bibtex
@article{finnigan2021retrobiocat,
  title = {{RetroBioCat} as a computer-aided synthesis planning tool for biocatalytic reactions and cascades},
  author = {Finnigan, W. and Hepworth, L. J. and Flitsch, S. L. and Turner, N. J.},
  journal = {Nature Catalysis},
  volume = {4},
  pages = {98--104},
  year = {2021},
  doi = {10.1038/s41929-020-00556-z}
}
```
