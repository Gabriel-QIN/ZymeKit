# Example data formats

[All executable examples](INDEX.md) · [Catalog](../tools/README.md) · [Verification](../VERIFICATION.md)

Choose a toolkit in the [example directory](INDEX.md). Copy its whole directory, including `examples/`, and check its README for the required software, external datasets and other resources. The files column includes both default inputs and separate regression fixtures. The script `example.py` shows which records the default request uses and how it converts them to Python arguments.

Run `python example.py` from that toolkit directory once its dependencies are available. Where the script offers alternate encodings, use `python example.py --format NAME` with a name listed for that script. Keep file headers, units, identifiers and row order when substituting your own data.

| Data | Files to inspect | What the Python example reads |
|---|---|---|
| Unaligned protein sequences | [FASTA](../tools/sequence_analysis/sequence_alignment/mafft/examples/sequences.fasta) | Ordered records with a unique ID and one or more residue lines |
| Multiple sequence alignment | [Stockholm](../tools/data_analysis/msa_viewer/pymsaviz/examples/alignment.sto) · [A3M](../tools/data_analysis/msa_viewer/pymsaviz/examples/alignment.a3m) · [Aligned FASTA](../tools/data_analysis/msa_viewer/pymsaviz/examples/alignment.afa) | Match columns, deletion gaps and IDs in file order |
| Protein structure | [PDB](../tools/structure_analysis/protein_structure_analysis/gemmi/examples/1ubi.pdb) · [PDBx/mmCIF](../tools/structure_analysis/protein_structure_analysis/gemmi/examples/1ubi.cif) | A single model of ubiquitin, with author chain A and 683 atom sites |
| Small molecule | [SMILES text](../tools/functional_annotation/reaction_informatics/rdkit/examples/acetic_acid.smi) · [SDF](../tools/functional_annotation/reaction_informatics/rdkit/examples/acetic_acid.sdf) | One acetic acid molecule |
| Chemical reaction | [Reaction SMILES](../tools/functional_annotation/reaction_informatics/drfp/examples/reaction.rsmi) | A single reaction string containing `>>` |
| Molecule pair | [Donor MOL2](../tools/molecular_modeling/molecular_interactions/prolif/examples/donor.mol2) · [Acceptor MOL2](../tools/molecular_modeling/molecular_interactions/prolif/examples/acceptor.mol2) | Two records with atom types and coordinates in the same reference frame |
| Numeric data | [Features CSV](../tools/data_analysis/embedding_analysis/pca/examples/features.csv) · [Adjacency TSV](../tools/evolutionary_analysis/sequence_similarity_networks/mcl/examples/adjacency.tsv) | Numeric rows and a documented column order |
| Nested records | [JSON](../tools/evolutionary_analysis/orthology_and_genomic_context/efi_gnt/examples/neighborhoods.json) | Records with variable-length lists |
| Existing reports | [CSV](../tools/functional_annotation/function_and_ec_prediction/deepfri/examples/annotations.csv) · [TSV](../tools/functional_annotation/function_and_ec_prediction/proteinfer/examples/annotations.tsv) · [Text](../tools/functional_annotation/function_and_ec_prediction/graphec/examples/example_top5.txt) | The original text, including any headers and comment lines required by the reader |

## Sequence files

The short protein examples are illustrative. In ordinary FASTA, `>` starts a record and the first word of its title is the ID. Join wrapped sequence lines. The unaligned examples accept letters without gap symbols. The legacy [FASTA summary](../legacy/fasta_summary/example.py) and [FASTA to JSON](../legacy/fastatojson/example.py) examples pass the whole document in `fasta`, including titles. The summary example preserves line endings for its checksum. The toolkit README specifies case handling and the accepted alphabet.

The alignment examples contain a single Stockholm 1.0 block, an A3M file and an aligned FASTA file. Try each command in the [pyMSAviz directory](../tools/data_analysis/msa_viewer/pymsaviz/README.md). All three produce four rows and twelve match columns.

```bash
python example.py --format stockholm
python example.py --format a3m
python example.py --format fasta
```

- Stockholm uses `# STOCKHOLM 1.0`, one row per ID and a closing `//`. The example ignores annotations and maps dot gaps to hyphens. Interleaved blocks and multiple alignments are outside this reader.
- A3M lowercase letters are insertions. For example, the second row `AgtC-EFGHIKLMN` becomes `AC-EFGHIKLMN` when projected onto match columns. Lowercase letters and dot padding consume no match columns. A hyphen consumes one. Preserve the original A3M when you need the insertions.
- Aligned FASTA uses `.afa` and equal-width rows with hyphen gaps. A lowercase residue here is a residue in an alignment column. Only the A3M reader drops lowercase letters.

The [legacy hmmbuild example](../legacy/hmmbuild/example.py) converts these three formats to a list of rows and defaults to Stockholm. The [legacy alignment reader](../legacy/dali_masked_msa/example.py) defaults to aligned FASTA and passes the complete text in `alignment` together with `alignment_format`.

## Coordinates and trajectories

The structure examples below use public [1UBI ubiquitin coordinates](https://www.rcsb.org/structure/1UBI). In the [Gemmi example](../tools/structure_analysis/protein_structure_analysis/gemmi/example.py), both `python example.py --format pdb` and `python example.py --format mmcif` count 683 atom sites. Excluding hetero records leaves 602 sites, the default count in FreeSASA. Gemmi generated the paired mmCIF fixture from the PDB record.

| Example | Format choices, default first | How the request carries coordinates |
|---|---|---|
| [Gemmi](../tools/structure_analysis/protein_structure_analysis/gemmi/README.md), [Bio.PDB](../tools/structure_analysis/protein_structure_analysis/bio_pdb/README.md), [Biotite](../tools/structure_analysis/protein_structure_analysis/biotite/README.md), [FreeSASA](../tools/structure_analysis/protein_structure_analysis/freesasa/example.py) | `pdb`, `mmcif` | Pass the original text in `pdb`. Select `file_format="mmcif"` for mmCIF. |
| [OpenMM](../tools/molecular_modeling/molecular_dynamics/openmm/example.py), [PyMOL](../tools/data_analysis/scientific_visualization/pymol/example.py), [Mol*](../tools/data_analysis/scientific_visualization/molstar/example.py) | `pdb`, `mmcif` | These examples also use `pdb` for both encodings and set `file_format` for mmCIF. |
| [TM-align](../tools/structure_analysis/structure_search_and_alignment/tm_align/example.py), [US-align](../tools/structure_analysis/structure_search_and_alignment/usalign/example.py), [FoldMason](../tools/structure_analysis/structure_search_and_alignment/foldmason/example.py) | `pdb`, `mmcif` | The scripts use the selected file twice for a self-comparison. The APIs detect the formats of `first` and `second` independently, so a pair can mix PDB and mmCIF. |
| [GROMACS](../tools/molecular_modeling/molecular_dynamics/gromacs/README.md) | `pdb`, `gro` | Supply [GRO text](../tools/molecular_modeling/molecular_dynamics/gromacs/examples/1ubi.gro) in `pdb` with `file_format="gro"`. The converted file contains one frame of 683 atoms in nanometers. |
| [Legacy fetch_pdb](../legacy/fetch_pdb/example.py) | `mmcif`, `pdb` | The default offline request selects 1UBI chain A by accession. The compressed [mmCIF](../legacy/fetch_pdb/examples/1ubi.cif.gz) and [PDB](../legacy/fetch_pdb/examples/1ubi.pdb.gz) snapshots have [source URLs and SHA-256 digests](../legacy/fetch_pdb/examples/provenance.json) for the uncompressed records. |

The [legacy mmCIF converter](../legacy/cif2pdb/README.md) takes mmCIF text in `cif` and returns fixed-width PDB text with a chain map. Keep the map when identifiers change.

The [trajectory reader](../tools/molecular_modeling/conformational_dynamics/bioemu2/README.md) uses a different dataset, four deposited 2K39 conformers with 76 Cα sites each. Keep the [mmCIF topology](../tools/molecular_modeling/conformational_dynamics/bioemu2/examples/topology.cif) and [binary XTC](../tools/molecular_modeling/conformational_dynamics/bioemu2/examples/samples.xtc) together in the same atom order. The script encodes the XTC bytes as Base64 for JSON. XTC stores nanometers and mmCIF stores ångströms (1 nm = 10 Å). The sample reads every other frame, yielding two frames. The order of these conformers carries no elapsed time.

## Molecules and reactions

The [RDKit example](../tools/functional_annotation/reaction_informatics/rdkit/README.md) accepts `--format smi` (default) or `--format sdf`. Supply exactly one of `smiles` and `sdf`. The script passes the entire SD record directly to RDKit. Retain the title, counts line and final `$$$$` separator. The API accepts a single V2000 or V3000 record. The bundled V2000 record and the unlabelled SMILES line both yield C2H4O2 and an average mass of 60.052 Da. Coordinates and SD properties do not affect these descriptors.

The [ProLIF example](../tools/molecular_modeling/molecular_interactions/prolif/example.py) reads two water molecules in a shared three-dimensional coordinate frame with explicit hydrogens. Use `--format mol2` (default) or `--format sdf`. The latter passes the [donor SD record](../tools/molecular_modeling/molecular_interactions/prolif/examples/donor.sdf) and [acceptor SD record](../tools/molecular_modeling/molecular_interactions/prolif/examples/acceptor.sdf) as `first` and `second` with one shared `file_format="sdf"`.

The [legacy reaction table](../legacy/reaction_catalog/examples/labels.tsv) includes column names and labels. Its script preserves the original line endings in `tsv`. The [legacy reaction list](../legacy/reaction_exact/examples/reactions.rsmi) has one reaction SMILES per line, including duplicate records. The [paired example](../legacy/reaction_similarity/example.py) reads one line from each of two files.

## Tables, reports and scalar requests

Use UTF-8 for tables and reports. The linked PCA feature matrix has 15 data rows and three named columns. The adjacency table also has a first column of node labels. Preserve row order, column order and units. The [TOPSIS example](../tools/data_analysis/ranking_and_selection/topsis/example.py) pairs the weights with criteria by checking both headers. Report readers follow the source format, which can be headerless or contain comments. For instance, the [legacy measurement reader](../legacy/seq2tm/example.py) summarizes the measured Celsius column in an [illustrative benchmark CSV](../legacy/seq2tm/examples/benchmark.csv). Reading a report provides no evidence that a model ran. Database accessions, family IDs and simple counts remain typed arguments in the script and JSON.

## Python and MCP

`examples/request.json` is the normalized input object for the bundled default. It contains values such as sequence rows or coordinate text. The `--format` option belongs to the example script. Each toolkit exposes only the arguments in its own `schema.json`. Use `get_tool_example` to retrieve the default input or pass it as `inputs` to `run_tool`.

When changing data locally, change the original file or the path in the Python example and supply the resulting request explicitly. `use_example=true` always uses the installed JSON request. Editing a local file does not update that request. For contributed examples, keep both representations in sync and follow the [contribution guide](../CONTRIBUTING.md).
