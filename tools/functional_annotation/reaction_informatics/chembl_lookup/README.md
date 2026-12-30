# ChEMBL Lookup

![ChEMBL Lookup Banner](assets/banner.jpg)

Standalone REST lookup wrapper for the EMBL-EBI ChEMBL database. Searches bioactive ligands, substrates, and inhibitors and returns ChEMBL IDs, preferred names, canonical SMILES, InChIKeys, formulas, molecular weights, and ALogP values.

## Usage

```bash
python api.py --example
python api.py --json '{"query": "terephthalic acid", "max_hits": 3}'
```

## Notes

Requires outbound HTTPS access to `https://www.ebi.ac.uk`.
