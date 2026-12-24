# Rate4Site

Summarize relative evolutionary rates from a supplied alignment.

## What It Does

Rate4Site computes maximum-likelihood and empirical-Bayes estimates of amino acid substitution rates at individual alignment positions over a phylogenetic tree, distinguishing evolutionarily conserved active-site cores from rapidly evolving surface loops. It is widely used as the statistical conservation engine underlying structural mapping workflows such as ConSurf.

This toolkit runs Rate4Site on a supplied protein alignment and summarizes the resulting relative site-specific evolutionary rates.

Inspect per-site conservation profiles for a supplied alignment or compare standardized rate summaries across small protein families.

## How It Works

The adapter invokes Rate4Site with empirical Bayes estimation (`-ib`) and fixed branch lengths (`-bn`) on a phylogenetic tree estimated directly by Rate4Site from the supplied alignment.

### Site-specific evolutionary rate estimation

Rate4Site models substitution rates across sites $j \in \{1,\dots,L\}$ on a phylogenetic tree $T$ using a discrete Gamma prior $p(r) = \mathrm{Gamma}(r; \alpha, \alpha)$ and computes the maximum-likelihood or empirical-Bayes rate estimate:

$$\hat{r}_j^{\mathrm{ML}} = \arg\max_{r_j > 0} \log P(D_j \mid T, r_j), \qquad \hat{r}_j^{\mathrm{EB}} = \mathbb{E}[r_j \mid D_j, T]$$

Standardized scores $z_j = (\hat{r}_j - \bar{r}) / s_r$ rank conserved versus variable positions.

## Installation & Model Weights

With Rate4Site 3.0.0 on PATH, run `./install.sh --check` for an offline version check and regression tests. Set `PYTHON_BIN` to select a Python interpreter. An explicit `TOOL_PREFIX` takes priority over PATH. The installer checks `bin/rate4site` first and then `usr/bin/rate4site`. Relative paths start in the caller's working directory.

To install the Ubuntu x86-64 package into an unused directory, set `HTTPS_PROXY` and run these commands from the toolkit directory. The installer verifies the SHA-256 digest before extracting with dpkg-deb.

```bash
export TOOL_PREFIX="$HOME/.local/opt/rate4site-3.0.0"
./install.sh
export PATH="$TOOL_PREFIX/usr/bin:$PATH"
./install.sh --check
```

For an existing Conda installation, use its prefix and add `$TOOL_PREFIX/bin` to PATH for the examples.

For an offline binary installation, set `RATE4SITE_PACKAGE` to the root of an already extracted Linux x86-64 package at version 3.0.0-8 and set `TOOL_PREFIX` to an unused directory. Run `./install.sh` from the toolkit. It verifies the SHA-256 digests of `usr/bin/rate4site` and `usr/share/doc/rate4site/copyright` before copying both files. It reuses the selected Python interpreter. An existing executable in the destination is checked in place. The offline check does not test downloading or unpacking a Debian archive.

Python 3.10+ and `rate4site` on Linux x86-64. Tested with 3.0.0. No separate model weights are required.

## Quickstart

Run via the unified `zymekit` Python API, the `zymekit.py` CLI, the standalone `api.py`, or the interactive `example.ipynb`:

```python
import json
from pathlib import Path
import zymekit

req = json.loads(Path("tools/evolutionary_analysis/evolutionary_conservation/rate4site/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("rate4site", **req)
```

```bash
python zymekit.py run rate4site --input tools/evolutionary_analysis/evolutionary_conservation/rate4site/examples/request.json
```

```bash
cd tools/evolutionary_analysis/evolutionary_conservation/rate4site
python api.py < examples/request.json
```

For an interactive walkthrough, open [`example.ipynb`](example.ipynb).

The [Stockholm 1.0](examples/alignment.sto), [A3M](examples/alignment.a3m) and [aligned FASTA](examples/alignment.afa) examples describe the same 4 rows and 20 match columns. File order is preserved. The first row is the ungapped reference. The default format is Stockholm.

```bash
python example.py --format stockholm
python example.py --format a3m
python example.py --format fasta
```

The example reads one Stockholm block, skips annotations and converts dot gaps to hyphens. For A3M it drops lowercase insertions (the `gt` in row two) and dot padding, keeping match states and deletion gaps. The aligned FASTA file uses hyphen gaps. The API receives the resulting rows. Use the original file if you need insertion residues or Stockholm annotations.

[View the Python input](example.py) · [View the JSON request](examples/request.json)

```python
from api import run
from example import request

result = run(**request)
assert len(result["sites"]) == 20
```

From the copied toolkit directory run the bundled example and compare the result with the assertions in `test_api.py`.

```bash
python example.py
python api.py < examples/request.json
python test_api.py
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `rows` | `array` | yes | `—` | FASTA input via -s. Use 4 to 32 equal-width aligned proteins with 20 to 240 columns, standard uppercase residues or gaps, and no gaps in the first row. |
| `model` | `string` | no | `'JTT'` | Substitution matrix (-Mj or -Mw). |
| `categories` | `integer` | no | `16` | Discrete rate categories via -k. |
| `timeout` | `integer` | no | `60` | Maximum seconds per command, passed to subprocess.run. |

| Output Field | Type | Description |
|---|---|---|
| `sites` | `array` |  |

## Limitations & Troubleshooting

No user tree or external data retrieval. Scores describe the supplied alignment only. The maximum-likelihood mode is omitted because the tested build aborted on the example.

Use an alignment containing variation with an ungapped reference. Degenerate alignments can produce undefined estimates.

## Sources, License, and Citation

### Sources

```yaml
publication: https://doi.org/10.1093/bioinformatics/18.suppl_1.S71
```

### License

```yaml
example: Synthetic example
redistribution: Consult original and bundled dependency notices.
software: GPL-2.0-or-later for the tested distribution
source: https://www.tau.ac.il/~itaymay/cp/rate4site.html
weights: none
```

### Citation

```bibtex
@article{rate4site,
  title={Rate4Site: an algorithmic tool for the identification of functional regions in proteins by surface mapping of evolutionary determinants within their homologues},
  doi={10.1093/bioinformatics/18.suppl_1.S71}
}
```
