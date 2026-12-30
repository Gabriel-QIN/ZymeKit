# Codon Optimizer

![Codon Optimizer Banner](assets/banner.jpg)

Standalone deterministic gene codon optimizer using host-specific relative synonymous codon usage tables (`e_coli`, `yeast`, `human`). Supports restriction-site avoidance via synonymous swaps, CAI calculation, GC-content reporting, and internal back-translation verification.

## Usage

```bash
python api.py --example
python api.py --json '{"protein_sequence": "MALK*", "host": "e_coli", "avoid_sites": ["BsaI"]}'
```

## Notes

Pure Python standard library implementation with no external dependencies.
