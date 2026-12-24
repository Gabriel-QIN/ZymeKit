# Reaction Informatics

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

A single-molecule SMILES and a reaction SMILES have different syntax. [RXNFP](rxnfp/README.md) accepts reaction SMILES and returns numeric class scores with `task=classify`. These indices have no verified EC mapping.

| Typical input | Information covered |
|---|---|
| Molecular or reaction SMILES, SDF records or reaction IDs | Molecular descriptors, mappings, fingerprints, reaction class scores or cross-references |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [Selenzyme](selenzymerf/README.md) | `selenzymerf` | Look up one existing MetaNetX reaction in a local SelenzymeRF snapshot. Returns EC metadata and cross-references. | [Sources](selenzymerf/links.yaml) · [License](selenzymerf/license.yaml) |
| [CLIPZyme](clipzyme/README.md) | `clipzyme` | Compute a single molecule's token count, diameter and graph size with CLIPZyme's SMILES module. | [Sources](clipzyme/links.yaml) · [License](clipzyme/license.yaml) |
| [Reaction2EC](reaction2ec/README.md) | `reaction2ec` | Look up EC cross-references for one Rhea identifier in the Rhea to EC table. | [Sources](reaction2ec/links.yaml) · [License](reaction2ec/license.yaml) |
| [EnzymeCAGE](enzymecage/README.md) | `enzymecage` | Audit an existing EnzymeCAGE input CSV for conflicting identifiers, distinct reactions and duplicates. | [Sources](enzymecage/links.yaml) · [License](enzymecage/license.yaml) |
| [Reaction2Enzyme](reaction2enzyme/README.md) | `reaction2enzyme` | Read UniProt accession cross-references for a Rhea reaction from a local TSV. | [Sources](reaction2enzyme/links.yaml) · [License](reaction2enzyme/license.yaml) |
| [RXNMapper](rxnmapper/README.md) | `rxnmapper` | Map atoms in one supplied reaction SMILES with RXNMapper. Report the actual ALBERT device. | [Sources](rxnmapper/links.yaml) · [License](rxnmapper/license.yaml) |
| [DRFP](drfp/README.md) | `drfp` | Compute a binary DRFP reaction fingerprint with selectable width, radius, ring, rooting and hydrogen options. | [Sources](drfp/links.yaml) · [License](drfp/license.yaml) |
| [RXNFP](rxnfp/README.md) | `rxnfp` | Compute a 256-element RXNFP fingerprint by default or classify one reaction SMILES with task=classify. The classifier returns ranked numeric class IDs and softmax scores over 50 outputs. | [Sources](rxnfp/links.yaml) · [License](rxnfp/license.yaml) |
| [RDKit](rdkit/README.md) | `rdkit` | Calculate molecular formula and average mass with RDKit from one inline SMILES or SDF record. Exact mass and isotope-aware formulas are optional. | [Sources](rdkit/links.yaml) · [License](rdkit/license.yaml) |
