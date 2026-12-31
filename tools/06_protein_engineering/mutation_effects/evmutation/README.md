# EVmutation

![EVmutation Banner](assets/banner.jpg)

Pairwise Potts model mutation-effect and epistasis scoring backed by the genuine [`debbiemarkslab/plmc`](https://github.com/debbiemarkslab/plmc) C/OpenMP pseudolikelihood maximization binary.

## Capabilities

- Fits a pairwise maximum-entropy Potts model ($h_i, J_{ij}$) directly on a FASTA or A2M multiple sequence alignment using `plmc`.
- Loads pre-fitted binary PLMC `.params` files directly without re-running optimization.
- Computes exact Potts Hamiltonian $\Delta E$ for single, double, and higher-order mutations, decomposed into:
  - `delta_e_additive_singles`: sum of individual single-mutant $\Delta E$ scores against the wild-type background
  - `delta_e_epistasis`: exact pairwise coupling interaction term $\Delta\Delta E_{ij} = J_{ij}(m_i, m_j) - J_{ij}(m_i, w_j) - J_{ij}(w_i, m_j) + J_{ij}(w_i, w_j)$
  - `delta_e_independent`: site-independent marginal log-odds score from $f_i$
- Ranks top APC-corrected Frobenius-norm coupled residue pairs (`top_coupled_pairs`).

## Environment & Installation

The standalone C/OpenMP binary is built into:

```text
$EVMUTATION_ENV_PREFIX/bin/plmc (or set PLMC_BIN)
```

To rebuild from source:

```bash
bash install.sh
```

No GPU is required. `api.py` requires only Python + `numpy` and executes the compiled `plmc` binary directly (override path via `PLMC_BIN` or the `plmc_bin` argument).

## Usage

### Fit on an MSA and score single/double mutations

```bash
python api.py < examples/request.json
```

### Run via Python

```python
from api import call

res = call(
    msa_path="/path/to/alignment.a2m",
    focus="TARGET_ID",
    mutations=["A10G", "L45M", "A10G:L45M"],
    save_params_path="target.params",
)
```

### Score from a pre-fitted `.params` file

```python
res = call(params_path="target.params", mutations=["A10G", "A10G:L45M"])
```

## Notes & Limitations

- Higher `delta_e` corresponds to higher evolutionary probability under the Potts model ($P(\sigma) \propto \exp(H(\sigma))$).
- Mutation positions are matched against the 1-indexed `offset_map` stored inside the PLMC `.params` file (for focus-mode alignments this preserves target-sequence numbering).
- If the `plmc` binary is missing during MSA fitting, `api.py` returns an error immediately without falling back to stubs or approximate models.

## References

- Hopf TA, Ingraham JB, Poelwijk FJ, Schärfe CPI, Springer M, Sander C, Marks DS. *Mutation effects predicted from sequence co-variation.* Nature Biotechnology 35, 128–135 (2017).
- `debbiemarkslab/plmc`: https://github.com/debbiemarkslab/plmc
