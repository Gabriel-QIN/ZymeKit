# OSTIR (RBS Calculator)

![OSTIR (RBS Calculator) Banner](assets/banner.jpg)

Open Source Translation Initiation Rates ([OSTIR](https://github.com/barricklab/ostir)) predictor for *E. coli* and bacterial ribosome binding site (RBS) strength, built on the open-source ViennaRNA thermodynamic engine.

## Capabilities

- Predicts translation initiation rates (`expression`) across all candidate start codons (`ATG`, `GTG`, `TTG`).
- Reports full thermodynamic free-energy decomposition for each site:
  - `dG_total`: total free energy change governing initiation ($\Delta G_{\text{total}}$)
  - `dG_mRNA_rRNA`: 16S rRNA (anti-Shine-Dalgarno) to mRNA hybridization free energy
  - `dG_mRNA`: mRNA folding free energy penalty
  - `dG_spacing`: spacer-length free energy penalty
  - `dG_standby`: standby-site unfolding energy
  - `dG_start_codon`: start-codon/initiator-tRNA binding energy
- Supports custom 16S rRNA anti-Shine-Dalgarno sequences (`anti_sd`), search-window bounds (`start`, `end`), circular constructs, and multithreading.

## Environment & Installation

Installed via Bioconda/Conda-forge into:

```text
$OSTIR_ENV_PREFIX
```

To recreate the environment:

```bash
bash install.sh
```

## Usage

```bash
$OSTIR_ENV_PREFIX/bin/python api.py < examples/request.json
```

```python
from api import call

res = call(
    name="petase_ecoli_rbs",
    sequence="TCTAGAAATAATTTTGTTTAACTTTAAGAAGGAGATATACATATGATGAAACGTTTTCCGCTGGTT...",
)
```

## Notes & Limitations

- OSTIR implements the biophysical RBS Calculator v1.0 model using ViennaRNA instead of proprietary NUPACK.
- Relative rankings and expression magnitudes are most reliable for *E. coli* and closely related Gram-negative bacteria using canonical 16S rRNA anti-SD sequences.
- Missing `ostir` / `viennarna` raises a hard `RuntimeError` (no stubbing or remote fallback).

## References

- Roots C, Barrick JE. *OSTIR: open source translation initiation rates.* Journal of Open Source Software (2021).
- Salis HM, Mirsky EA, Voigt CA. *Automated design of synthetic ribosome binding sites to control protein expression.* Nature Biotechnology 27, 946–950 (2009).
