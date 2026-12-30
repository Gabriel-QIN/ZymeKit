# PubChem Lookup

![PubChem Lookup Banner](assets/banner.jpg)

Standalone REST lookup wrapper for the PubChem PUG-REST API. Resolves small-molecule substrates, products, and cofactors by name, CID, SMILES, or InChIKey and returns canonical/isomeric SMILES, InChI, InChIKey, formula, molecular weight, XLogP, TPSA, and optional 3D SDF conformer coordinates.

## Usage

```bash
python api.py --example
python api.py --json '{"query": "bis(2-hydroxyethyl) terephthalate", "query_type": "name"}'
```

## Notes

Requires outbound HTTPS access to `https://pubchem.ncbi.nlm.nih.gov`.
