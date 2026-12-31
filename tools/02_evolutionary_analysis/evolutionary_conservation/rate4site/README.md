# Rate4Site

![Rate4Site Banner](assets/banner.jpg)

**Rate4Site** is a statistical phylogenetics program that computes site-specific evolutionary substitution rates across a multiple sequence alignment of homologous proteins. Serving as the core inference engine behind ConSurf, it accounts for phylogenetic relationships among sequences rather than treating alignment columns as independent observations.

Given a protein multiple sequence alignment and an inferred or supplied phylogenetic tree, Rate4Site models amino-acid substitutions with empirical replacement matrices such as JTT or WAG and discrete gamma-distributed rate categories. Site-specific rates and credibility intervals are estimated under an Empirical Bayesian or maximum-likelihood framework.

In enzyme discovery and engineering, Rate4Site quantifies evolutionary constraints at every residue to pinpoint catalytic motifs, substrate-binding hotspots, and structurally conserved scaffolds, informing rational library design and stability engineering.

**In ZymeKit:** This wrapper runs the local `rate4site` binary in Empirical Bayesian mode (`-ib -bn`) on 4 to 32 equal-width aligned protein sequences (20 to 240 columns with an ungapped reference first row) using `JTT` or `WAG` substitution matrices and 4 to 32 discrete rate categories. It returns per-site evolutionary rate scores, confidence intervals, standard deviations, and residue coverage without supporting custom trees or maximum-likelihood mode.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run rate4site --example
python zymekit.py run rate4site --file tools/evolutionary_analysis/evolutionary_conservation/rate4site/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/evolutionary_analysis/evolutionary_conservation/rate4site
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://doi.org/10.1093/bioinformatics/18.suppl_1.S71

**License**: GPL-2.0-or-later

**Citation**:
```bibtex
@article{pupko2002rate4site,
  title = {{Rate4Site}: an algorithmic tool for the identification of functional regions in proteins by surface mapping of evolutionary determinants within their homologues},
  author = {Pupko, Tal and Bell, Rachel E. and Mayrose, Itay and Glaser, Fabian and Ben-Tal, Nir},
  journal = {Bioinformatics},
  year = {2002},
  volume = {18},
  number = {Suppl 1},
  pages = {S71--S77},
  doi = {10.1093/bioinformatics/18.suppl_1.S71}
}
```
