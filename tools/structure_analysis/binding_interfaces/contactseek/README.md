# ContactSeek

![ContactSeek Banner](assets/banner.jpg)

Identify, slice, and rank **protein–nucleic acid contact regions** from AlphaFold 3 `contact_probs` matrices (`*_confidences.json`), including Top-N feature extraction and differential **ΔCP** (`input - ref`) specificity hotspot scoring.

## Operations

- **`extract_contacts`**: Extract Top-N contact probabilities between protein residues and RNA/DNA chains (auto-inferred from `token_chain_ids` or explicit indices).
- **`slice_matrix`**: Slice sub-matrices across arbitrary token intervals and compute optional ΔCP against a reference complex.
- **`rank_contact_residues`**: Rank protein residues by max contact probability or max `|ΔCP|`.

## Quick Example

```python
from api import run

result = run(
    operation="extract_contacts",
    confidences_path="examples/tada8e_dimer_rna_confidences.json",
    protein_chains=["A"],
    nucleic_chains=["C"],
    top_n=3,
    top_k_residues=10,
)
print(result["contact_residue_count"], result["top_contact_residues"][:3])
```

## Sources & Citation

- Upstream repository: [menghaowei/ContactSeek](https://github.com/menghaowei/ContactSeek)
