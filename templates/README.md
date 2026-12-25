# <Official Title>

![<Official Title> Banner](assets/banner.jpg)

**<Official Title>** is <concise opening describing what scientific problem the method solves>.

<Second paragraph explaining how the model or algorithm works, its inputs, and its training data or mathematical basis. Include at most one `$$` display equation if helpful.>

<Third paragraph describing concrete applications in enzyme discovery, functional annotation, or protein engineering.>

**In ZymeKit:** <1–2 sentences stating accurately what this toolkit executes under `schema.json` and `api.py` (e.g., local inference, offline database lookup, or archived report inspection).>

## Installation & Model Weights

- Provide `./install.sh` and `./install.sh --check` commands, environment variables (`<KEY>_DATA` or tool-prefixed variables), and model weight download instructions.
- Never hardcode machine-specific paths.

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify <tool_key>
python zymekit.py run <tool_key> --example
python zymekit.py run <tool_key> --file tools/<module>/<category>/<tool_key>/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

```bash
cd tools/<module>/<category>/<tool_key>
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|

| Output Field | Type | Description |
|---|---|---|

## Limitations & Troubleshooting

- Note hardware requirements (CPU / GPU), known scope limits, license requirements, and common errors with fixes.

## Sources & Citation

**Source**:
- https://github.com/<org>/<repo>
- https://doi.org/<doi>

**License**: <SPDX or stated license; omit this line if unverified>

**Citation**:
```bibtex
@article{key,
  title = {...},
  author = {...},
  journal = {...},
  year = {...},
  doi = {...}
}
```
