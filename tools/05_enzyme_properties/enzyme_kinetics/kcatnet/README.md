# KcatNet

![KcatNet Banner](assets/banner.jpg)

Predict genome-wide enzyme turnover numbers ($k_{\text{cat}}$, $\text{s}^{-1}$) from paired enzyme amino-acid sequences and substrate SMILES using **KcatNet** — a geometric deep learning framework combining **ProtT5-XL-UniRef50** embeddings, **ESM-2 650M** residue representations and contact-map graphs, and a pretrained **SMILES Transformer**.

## Environment Variables (`local.json`)

- `KCATNET_DATA`: path to the cloned `BioColLab/KcatNet` repository containing `RESULT/model_KcatNet.pt`, `Dataset/degree.pt`, `config_KcatNet.json`, `utils/trfm_12_23000.pkl`, and `utils/vocab.pkl`.
- `PROTT5_PATH`: path to local `Rostlab/prot_t5_xl_uniref50` weights.
- `ESM2_PATH`: optional path to local `esm2_t33_650M_UR50D.pt`.

## Quick Example

```python
from api import run

result = run(
    sequence="MALKLNPFLSQTQKLPS...",
    substrate_smiles="O=C(O)c1ccc(C(=O)OCCO)cc1",
    device="auto",
)
print(result["prediction"], result["unit"])
```

## Sources & Citation

- Paper: *A geometric deep learning framework for genome-wide prediction of enzyme turnover number*
- Upstream repository: [BioColLab/KcatNet](https://github.com/BioColLab/KcatNet)
