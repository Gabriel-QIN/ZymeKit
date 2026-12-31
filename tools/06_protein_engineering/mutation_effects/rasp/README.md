# RaSP

![RaSP Banner](assets/banner.jpg)

Standalone wrapper for **RaSP** (Rapid protein Stability Prediction using deep learning representations, Blaabjerg et al., *eLife* 2023). Runs full structure-based saturation mutagenesis ΔΔG scanning (or targeted mutant lists) using the pretrained 3D-CNN cavity model and 10-model downstream ensemble.

## Usage

```bash
python api.py --example
python api.py --json '{"pdb_path": "examples/4AJY.pdb", "chain_id": "A", "device": "cpu"}'
```

## Notes

Requires `RASP_DATA` pointing to a clone of `https://github.com/KULL-Centre/_2022_ML-ddG-Blaabjerg` containing `pretrained_models/cavity/model.pt`, `pretrained_models/ds/ds_model_{0..9}/model.pt`, and `data/train/cavity/pdb_frequencies.npz`. Uses Biopython for direct PDB parsing and local Cartesian frame construction without legacy OpenMM/PDBFixer/reduce dependencies. Lower predicted ΔΔG (kcal/mol) indicates greater predicted stability.
