# RFD4-Proteina

![RFD4-Proteina Banner](assets/banner.jpg)

**RFD4-Proteina** is a generative protein backbone design catalog entry intended for de novo scaffold generation and motif-conditioned protein design workflows.

Generative backbone design methods sample novel 3D protein coordinates conditioned on structural or functional constraints such as catalytic motifs, binding pockets, or target topologies, producing candidate backbones for subsequent sequence assignment and refolding validation.

In enzyme discovery and engineering, de novo backbone design workflows generate fresh structural templates for catalytic-site scaffolding and pocket engineering that can be sequence-designed with inverse-folding models such as ProteinMPNN, LigandMPNN, or SolubleMPNN.

**In ZymeKit:** RFD4-Proteina is a catalog-only entry backed by a read-only MCP catalog health helper (`catalog_health.py`) that verifies discovery and metadata consistency; no executable inference API, parameter contract, or model weights are registered yet.

## Installation & Model Weights
Run the read-only catalog check from the repository root:

```bash
data/runtime/python -B tools/protein_engineering/protein_design/rfd4_proteina/catalog_health.py
```

## Quickstart
No executable `api.py`, `zymekit` runner, or `example.ipynb` is currently registered for `rfd4_proteina` (catalog-only entry).

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| — | — | — | — | No executable input contract is defined for this catalog-only entry. |

| Output Field | Type | Description |
|---|---|---|
| — | — | No executable output contract is defined for this catalog-only entry. |

## Limitations & Troubleshooting
- Catalog-only entry; no inference API, model weights, or `example.ipynb`.
- Protein design and generation are excluded.

## Sources & Citation

No official source repository, license, or publication citation has been verified for this catalog-only entry.
