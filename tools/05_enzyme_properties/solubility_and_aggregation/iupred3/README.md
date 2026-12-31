# IUPred3 / AIUPred

![IUPred3 / AIUPred Banner](assets/banner.jpg)

Per-residue intrinsically disordered region (IDR) prediction and automated N/C-terminal truncation boundary recommendation for enzyme expression and crystallization construct design.

> **Licensing note:** The official standalone IUPred3 tarball (`iupred3.elte.hu`) is registration-gated and is **not** downloaded or redistributed by this toolkit. Instead, this toolkit uses **[AIUPred](https://github.com/doszilab/AIUPred)** (`doszilab/AIUPred`), the genuine, publicly downloadable open-source successor from the **exact same research group** (Dosztányi Lab, ELTE), which combines IUPred biophysical energy estimation with a neural network refinement head.

## Capabilities

- Predicts per-residue intrinsic disorder probabilities (`0.0–1.0`) via AIUPred.
- Reports contiguous intrinsically disordered regions (`disordered_regions`) above a configurable threshold and minimum length.
- Computes recommended N-terminal and C-terminal truncation boundaries (`truncation_recommendation`) to isolate the folded enzyme core.
- Optionally predicts disordered binding propensity (`predict_binding=True`).

## Environment & Installation

Installed into:

```text
$IUPRED3_ENV_PREFIX
```

To recreate the environment:

```bash
bash install.sh
```

## Usage

```bash
$IUPRED3_ENV_PREFIX/bin/python api.py < examples/request.json
```

```python
from api import call

res = call(sequence="MGSGSEESKPPQEKQEPKSTPQKSQSEESKMKTFALVALLGLSS...")
```

## References

- Erdős G, Dosztányi Z. *AIUPred: combining energy estimation with deep learning for the enhanced prediction of protein disorder.* Nucleic Acids Research 52, W176–W181 (2024).
- Erdős G, Pajkos M, Dosztányi Z. *IUPred3: prediction of protein disorder enhanced with unambiguous experimental annotation and visualization of evolutionary conservation.* Nucleic Acids Research 49, W297–W303 (2021).
- `doszilab/AIUPred`: https://github.com/doszilab/AIUPred
