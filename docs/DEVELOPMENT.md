# Contributing to `ZymeKit`

Thank you for your interest in contributing to **ZymeKit**. This guide covers the repository layout, how to add or update a toolkit, and how to verify your changes before opening a pull request.

## Repository Layout

```text
ZymeKit/
├── README.md              # Public overview, setup, and 7-module tool catalog
├── pyproject.toml         # Editable package metadata (`pip install -e .`) and `zymekit` CLI
├── zymekit.py             # Unified Python API and CLI entry point
├── utils.py               # Shared FASTA / PDB / mmCIF / wet-lab cloning & primer utilities
├── server.py              # Local MCP stdio server
├── runtime.py             # Isolated worker selection and execution
├── environment.yml        # Base service environment
├── tools/
│   ├── catalog.csv        # Canonical 147-tool registry across 7 modules
│   └── <module>/<category>/<tool_key>/
│       ├── README.md      # Tool guide (standard 4-paragraph intro + Sources & Citation)
│       ├── assets/        # Compressed banner image (banner.jpg or banner.png)
│       ├── api.py         # Standalone run(...) and call(...) implementation
│       ├── schema.json    # Draft 2020-12 input/output JSON Schema
│       ├── install.sh     # Environment installation and --check script
│       ├── requirements.txt
│       ├── example.py     # Minimal runnable script
│       ├── example.ipynb  # Walkthrough notebook (setup, config docs, single/batch, PyMOL)
│       ├── examples/      # Bundled public test fixtures and request.json
│       └── test_api.py    # Real-execution unit/smoke tests
├── utils_helpers/         # Shared sequence, filter, and reaction lookup helpers
├── data_utils/            # Dimensionality reduction, clustering, and multi-objective ranking
├── visualization/         # PyMOL, Mol*, Logomaker, and MSA visualization helpers
├── scripts/               # Automation helpers (`verify.py`, `capabilities.py`, `pymol_render.py`)
├── tests/public/          # Public CI integrity tests (`pytest tests/public -q`)
├── templates/             # Documentation templates (`templates/README.md`)
└── docs/                  # Product overview (`PRODUCT.md`), `capabilities.csv`, contributor guide
```

## Adding a New Toolkit

1. **Choose one of the seven modules and a category** under `tools/<module>/<category>/<tool_key>/` (`sequence_analysis`, `evolutionary_analysis`, `functional_annotation`, `structure_analysis`, `enzyme_properties`, `protein_engineering`, or `molecular_modeling`) and register the entry in `tools/catalog.csv`.
2. **Keep each toolkit self-contained**:
   - `api.py` must work when copied alone with its toolkit files.
   - Keep discovery free of model loads, GPU allocation, and network calls.
   - Never hardcode host-specific paths; read asset paths from environment variables (`<KEY>_DATA` or tool-prefixed variables configured via `local.json`).
   - Return structured errors (`{"ok": False, "tool": "<key>", "error": "..."}`) when weights or binaries are missing; never silently fake inference.
3. **Document inputs, outputs, and exact scope**:
   - Define `schema.json` (Draft 2020-12) matching `api.py` arguments and defaults.
   - Write `README.md` following [`templates/README.md`](../templates/README.md): `# <Title>`, `![<Title> Banner](assets/banner.<ext>)`, four concise prose paragraphs (`**<Title>** is ...`, how it works, applications, and `**In ZymeKit:** ...` stating exact wrapper scope), `## Installation & Model Weights`, `## Quickstart` (`--example` / `--file` plus standalone `api.py`), `## Parameters & Outputs`, `## Limitations & Troubleshooting`, and `## Sources & Citation` (`**Source**`, optional `**License**`, `**Citation**`).
4. **Provide runnable examples**:
   - Add `examples/request.json`, `example.py`, `test_api.py`, and `example.ipynb`.
   - Ensure `example.ipynb` contains no machine-specific paths (`/home/...`, local Conda prefixes, or private data roots).
5. **Isolate environments and assets**:
   - Provide `install.sh` (supporting `--check`) and `requirements.txt`.
   - Never commit model weights, Conda environments, `local.json`, `verification.json`, credentials, or private user data.

## Local Setup for Contributors

```bash
conda env create -f environment.yml
conda activate zymekit-api
pip install -e .
python zymekit.py list --all
```

Register local Python interpreters and asset directories in `local.json` (gitignored), then verify the toolkit locally:

```bash
python zymekit.py verify <tool_key>
pytest tests/public -q
```

## Pull Request Checklist

- [ ] Toolkit runs standalone (`./install.sh --check`, `python test_api.py`, and `python zymekit.py verify <tool_key>`).
- [ ] Public CI suite passes (`pytest tests/public -q`).
- [ ] `schema.json` matches `api.py` signatures and defaults.
- [ ] `README.md` follows `templates/README.md`, accurately states `**In ZymeKit:**` scope, and ends with `## Sources & Citation`.
- [ ] `example.ipynb` runs cleanly with saved outputs, no tracebacks, and no private paths.
- [ ] No weights, environments, `local.json`, `verification.json`, logs, or private paths are committed (`git status`).
