# ChEBI Lookup

![ChEBI Lookup Banner](assets/banner.jpg)

Standalone REST lookup wrapper for the ChEBI ontology via the EMBL-EBI OLS4 API. Searches biological small molecules, substrates, and cofactors and returns ChEBI IDs, preferred labels, descriptions, and IRIs.

## Usage

```bash
python api.py --example
python api.py --json '{"query": "xylobiose", "max_hits": 5}'
```

## Notes

Requires outbound HTTPS access to `https://www.ebi.ac.uk`.
