# Contributing to `enzyme-tools`

Thank you for your interest in contributing to `enzyme-tools`. This guide covers the repository layout, how to add or update a toolkit, and how to verify your changes before opening a pull request.

## Repository Layout

```text
enzyme-tools/
├── README.md              # Public overview, setup, and tool catalog
├── zyme_tools.py          # Unified Python API and CLI entry point
├── server.py              # Local MCP stdio server
├── runtime.py             # Isolated worker selection and execution
├── environment.yml        # Base service environment
├── tools/
│   ├── catalog.csv        # Canonical tool registry
│   └── <module>/<category>/<tool_key>/
│       ├── README.md      # Tool guide (with Sources, License, and Citation)
│       ├── api.py         # Standalone run(...) and call(...) implementation
│       ├── schema.json    # Draft 2020-12 input/output JSON Schema
│       ├── install.sh     # Environment installation and --check script
│       ├── requirements.txt
│       ├── example.py     # Minimal runnable script
│       ├── example.ipynb  # Walkthrough notebook (setup, config docs, single/batch, PyMOL)
│       ├── examples/      # Bundled public test fixtures and request.json
│       └── test_api.py    # Real-execution unit/smoke tests
├── scripts/               # Automation helpers (e.g. pymol_render.py)
├── templates/             # Documentation templates (templates/README.md)
└── docs/                  # Contributor documentation
```

## Adding a New Toolkit

1. **Choose the module and category** under `tools/<module>/<category>/<tool_key>/` and register the entry in `tools/catalog.csv`.
2. **Keep each toolkit self-contained**:
   - `api.py` must work when copied alone with its toolkit files.
   - Keep discovery free of model loads, GPU allocation, and network calls.
   - Return structured errors (`{"ok": False, "tool": "<key>", "error": "..."}`) when weights or binaries are missing; never silently fake inference.
3. **Document inputs and outputs**:
   - Define `schema.json` (Draft 2020-12) matching `api.py` arguments and defaults.
   - Write `README.md` following `templates/README.md` (`What It Does`, `How It Works`, `Installation & Model Weights`, `Quickstart`, `Parameters & Outputs`, `Limitations & Troubleshooting`, and `Sources, License, and Citation`).
4. **Provide runnable examples**:
   - Add `examples/request.json`, `example.py`, and `example.ipynb`.
   - In `example.ipynb`, put environment setup/check in Cell 1, overview + formula + upstream image in Cell 2, `# Display config docs` in Cell 3, real single/batch outputs in Cells 4–5, and publication-ready PyMOL rendering (via `scripts/pymol_render.py`, no surface) for protein-structure tools.
5. **Isolate environments and assets**:
   - Provide `install.sh` (supporting `--check`) and `requirements.txt`.
   - Never commit model weights, Conda environments, `local.json`, credentials, or private user data.

## Local Setup for Contributors

```bash
conda env create -f environment.yml
conda activate enzyme-tools-api
python zyme_tools.py list --all
```

Register local Python interpreters and asset directories in `local.json` (gitignored).

## Pull Request Checklist

- [ ] Toolkit runs standalone (`./install.sh --check` and `python test_api.py`).
- [ ] `schema.json` matches `api.py` signatures and defaults.
- [ ] `README.md` includes clear usage instructions, parameter/output tables, and `Sources, License, and Citation`.
- [ ] `example.ipynb` runs cleanly with saved outputs and no tracebacks.
- [ ] No weights, environments, logs, or private paths are committed (`git status`).
