"""Refresh catalog navigation and the optional example index. Leave toolkit docs intact."""

import argparse
import json
import re
from os.path import relpath
from pathlib import Path

from audit import ROOT, catalog, directory, inventory
from catalog import slug

tools = ROOT / "tools"
modules = list(dict.fromkeys(row["module"] for row in catalog))


# These notes describe the data in each category. Runtime availability and
# acceptance results live in the audit, which changes independently.
MODULES = {
    "Sequence Analysis": "Compare protein sequences, align records and interpret numerical representations.",
    "Evolutionary Analysis": "Read trees, alignment statistics, networks and orthology reports.",
    "Functional Annotation": "Look up curated records, map reaction atoms, compute fingerprints, classify reactions and cofactors, and check annotation files.",
    "Structure Analysis": "Explore coordinate files, structural comparisons and geometry reports.",
    "Enzyme Properties": "Review the meaning, units and experimental context of reported enzyme properties.",
    "Protein Engineering": "Review method scope, source provenance and usage restrictions for engineering software.",
    "Molecular Modeling": "Inspect molecular files, interaction records and descriptions of structural motion.",
    "Data Analysis": "Project, cluster, rank and visualize numeric tables, structures and alignments.",
}

# Input, expected information, scope of the local examples or interpretation.
CATEGORIES = {
    "sequence_search": (
        "Protein records or an existing alignment with target sequences",
        "Alignment hits and scores",
        "The examples compare supplied records. A result index refers to the target order in the input file.",
    ),
    "sequence_clustering": (
        "Unaligned FASTA records",
        "Cluster membership",
        "CD-HIT reports zero-based positions in the input. The cross-listed MMseqs2 page describes a search operation.",
    ),
    "sequence_alignment": (
        "Two or more unaligned protein sequences",
        "Aligned rows with gaps",
        "The pairwise operation accepts two records. The multiple-alignment tools preserve input order in their returned rows.",
    ),
    "protein_representation": (
        "Sequences or model-specific token strings",
        "Numerical representations or global comparisons",
        "A checkpoint and a retrieval index serve different purposes. Check the toolkit page for the exact comparison and the required assets.",
    ),
    "phylogenetic_inference": (
        "Equal-width aligned protein rows",
        "Newick trees",
        "Tree labels identify the original rows. Branch lengths depend on the method and model.",
    ),
    "evolutionary_conservation": (
        "An existing multiple sequence alignment",
        "Column counts or relative rate summaries",
        "The ConSurf example counts invariant and gapped columns. Rate4Site reports estimates indexed to the reference row.",
    ),
    "sequence_similarity_networks": (
        "Node and edge counts or an adjacency matrix",
        "Network density or groups of vertices",
        "EFI-EST summarizes a supplied network. MCL uses matrix row order to identify each vertex.",
    ),
    "orthology_and_genomic_context": (
        "Gene count tables, annotation exports or neighborhood records",
        "Group totals, field coverage or neighbor counts",
        "These readers summarize existing records. Their tests cover file interpretation and counting.",
    ),
    "protein_family_classification": (
        "Family accessions, structure IDs or exported annotations",
        "Family metadata and match summaries",
        "The reference snapshots have different release dates and coverage. InterProScan and dbCAN examples read existing reports.",
    ),
    "cofactor_prediction_and_annotation": (
        "A supplied sequence, an accession or an existing report",
        "Whole-record cofactor decisions, header fields or report counts",
        "DISCODE computes two cofactor decisions. UniProt reads a local Swiss-Prot header. InterProScan reads an existing TSV export.",
    ),
    "function_and_ec_prediction": (
        "Existing reports, traces or manifests",
        "Format checks and annotation coverage",
        "All six default operations inspect supplied files. DeepFRI and DPFunc also expose [fixed reference predictions](../../../MODEL_EXECUTION_AUDIT.md) over MCP. Those predictions accept only the bundled records.",
    ),
    "reaction_informatics": (
        "Molecular or reaction SMILES, SDF records or reaction IDs",
        "Molecular descriptors, mappings, fingerprints, reaction class scores or cross-references",
        "A single-molecule SMILES and a reaction SMILES have different syntax. [RXNFP](rxnfp/README.md) accepts reaction SMILES and returns numeric class scores with `task=classify`. These indices have no verified EC mapping.",
    ),
    "catalytic_site_annotation": (
        "A PDB file or an M-CSA identifier",
        "EnzyMM report counts and M-CSA to EC cross-references",
        "The M-CSA lookup returns an existing EC cross-reference. Its output does not locate a residue in a structure.",
    ),
    "catalytic_mechanism": (
        "EC numbers or source-specific reaction identifiers",
        "Reaction names, classification and reference counts",
        "Each lookup covers selected fields from one data source. A missing record may reflect incomplete snapshot coverage.",
    ),
    "structure_prediction": (
        "Saved confidence data, paired points or fixed 5VHT inputs",
        "Confidence summaries, point RMSD or 5VHT coordinates",
        "Six examples analyze supplied confidence data. Protenix v2 measures the RMS deviation of paired coordinates in a shared frame. RF3 predicts the fixed 5VHT dimer with or without the supplied alignment in explicit single or batch mode.",
    ),
    "structure_search_and_alignment": (
        "Coordinate files or a pair of sequences",
        "Structural alignments and pairwise similarity scores",
        "TM-align, US-align and FoldMason accept PDB and mmCIF coordinates, including mixed pairs. TM-Vec compares two sequence representations. Its score is distinct from a TM-score measured on coordinates. Indexed retrieval remains untested.",
    ),
    "structure_quality_assessment": (
        "Protein coordinates",
        "Geometry checks",
        "The local MolProbity example reports individual checks. It does not provide a composite score.",
    ),
    "protein_structure_analysis": (
        "PDB or compatible PDBx/mmCIF coordinates",
        "Model and atom counts, secondary structure or surface area",
        "Gemmi, Bio.PDB, Biotite and FreeSASA read native PDBx/mmCIF. Check each toolkit for model selection, chain numbering and treatment of alternate sites.",
    ),
    "binding_pockets_and_tunnels": (
        "Coordinates or existing geometry reports",
        "Cavity summaries and report statistics",
        "The P2Rank example checks an existing CSV export. Coordinate-based tools document their own geometric assumptions.",
    ),
    "binding_interfaces": (
        "Existing binary labels and prediction probabilities",
        "Classification metrics",
        "PeSTo evaluates existing observations. This operation does not infer new binding interfaces from coordinates.",
    ),
    "metal_binding_sites": (
        "A rectangular array of scalar values and a grid spacing",
        "CUBE text and the dimensions of the input grid",
        "Metal3D exports an existing grid. Metal-site prediction and validation remain unavailable.",
    ),
    "enzyme_kinetics": (
        "Archived reports with units, estimates or component scores",
        "Unit, consistency and coverage checks",
        "The readers inspect archived values. No operation estimates new kinetic parameters. Keep the source units and assay conditions with the data.",
    ),
    "substrate_specificity": (
        "Archived scores, flags and identifiers",
        "Coverage, duplicate and score consistency checks",
        "Each example checks one existing export. None predicts specificity for a new enzyme and substrate pair.",
    ),
    "optimal_ph": (
        "Existing pH model exports",
        "Agreement, normalization and completeness checks",
        "The readers check recorded values. No new pH optimum is estimated. The reported optimum depends on assay conditions.",
    ),
    "thermostability_and_optimal_temperature": (
        "Archived temperature annotations and reference measurements",
        "Report consistency and benchmark errors",
        "Melting temperature and the temperature of peak activity describe different phenomena. Keep the endpoint and unit with the value.",
    ),
    "solubility_and_aggregation": (
        "Existing solubility reports",
        "Consistency of probabilities, labels and thresholds",
        "Whole-protein labels and position-specific profiles have different meanings. Keep the original scale and measurement context.",
    ),
    "localization_and_topology": (
        "One protein FASTA or existing feature intervals",
        "DeepTMHMM topology or coverage and overlap in a DeepSig report",
        "DeepTMHMM predicts topology locally under academic terms. DeepSig summarizes intervals from an existing report.",
    ),
    "protein_disorder_prediction": (
        "Source records and license terms",
        "Software provenance and availability",
        "No local protein disorder prediction API has been verified.",
    ),
    "protease_cleavage_prediction": (
        "An existing cleavage annotation report",
        "Duplicate and conflicting records",
        "Cleavage annotations refer to a bond between residues. Preserve the numbering convention stated by the source.",
    ),
    "mutation_effects": (
        "An existing PRIME ion-only PDB export",
        "Fixed-width HETATM record checks",
        "PRIME retains its historical catalog key. Its file check provides no mutation effect estimate. The other toolkit pages record source and access information.",
    ),
    "inverse_folding": (
        "Method documentation",
        "Source provenance and access conditions",
        "The entries document software provenance and access conditions. A catalog listing does not establish availability of an executable operation.",
    ),
    "protein_design": (
        "Method-specific project descriptions",
        "Source provenance and integration limits",
        "The catalog records project identities, licensing and integration boundaries. Check the verification scope before interpreting a software listing.",
    ),
    "molecular_docking": (
        "Molecular files or software reference tables",
        "Pose records and tool-specific metadata",
        "File handling and built-in table inspection have narrower scope than a docking calculation. Check the operation listed in the audit.",
    ),
    "molecular_interactions": (
        "A coordinate model or a pair of MOL2 files",
        "Site and contact counts",
        "PLIP reads a supplied PDB model. ProLIF uses molecules in a shared coordinate frame. The counts depend on the interaction definitions.",
    ),
    "conformational_dynamics": (
        "Coordinates or conformational ensembles",
        "Structure summaries and motion descriptors",
        "The ProDy example reports atom and chain counts. A single coordinate snapshot cannot establish time-dependent behavior.",
    ),
    "molecular_dynamics": (
        "PDB coordinates",
        "Topology metadata or frame checks",
        "OpenMM inspects topology and GROMACS checks coordinate frames. These examples do not run a simulation.",
    ),
    "molecular_dynamics_analysis": (
        "A supplied coordinate file",
        "Model, chain and atom metadata",
        "The MDAnalysis example reads a PDB file. Its counts describe the supplied model and do not imply trajectory analysis.",
    ),
    "embedding_analysis": (
        "A numeric matrix with observations in rows",
        "Projected coordinates, cluster labels or neighbor distances",
        "The CSV header defines the feature order. Preserve row order when joining the output to original observation IDs.",
    ),
    "ranking_and_selection": (
        "Numeric criteria, weights, query vectors or rank lists",
        "Scores, ordering or sets of indices",
        "Check each method's score direction and treatment of ties. The examples keep weights aligned with the columns they describe.",
    ),
    "scientific_visualization": (
        "PDB coordinates or a labeled alignment",
        "Static figures or a local viewer",
        "Keep interactive HTML alongside its assets. The toolkit pages identify each output format and the files needed to open it.",
    ),
    "msa_viewer": (
        "Labeled rows from an existing alignment",
        "Interactive views or exported figures",
        "The examples read Stockholm, A3M and aligned FASTA. Projecting A3M onto match columns removes lowercase insertions.",
    ),
    "metagenomic_gene_prediction": (
        "Nucleotide FASTA contigs or metagenomic scaffolds",
        "Predicted ORFs, translated proteins, and 5'/3' completeness flags",
        "Pyrodigal predicts prokaryotic coding sequences and flags partial edge calls.",
    ),
    "ancestral_sequence_reconstruction": (
        "Aligned homologous protein sequences and a phylogenetic tree",
        "Reconstructed ancestral sequences and indel/posterior summaries",
        "GRASP and FireProt-ASR infer ancestral enzyme nodes for thermostability and functional exploration.",
    ),
    "domain_segmentation": (
        "Protein 3D PDB or mmCIF structures",
        "Domain boundaries, Chothia/CATH annotations, and multi-domain splits",
        "Merizo and Chainsaw segment catalytic cores from signal peptides, linkers, and accessory domains.",
    ),
    "electrostatics_and_pka": (
        "Protein 3D PDB coordinates and target pH",
        "Residue pKa estimates, pKa shifts, burial fractions, and protonation states",
        "PROPKA3 predicts ionizable residue pKa values from 3D microenvironments.",
    ),
    "post_translational_modification": (
        "Protein sequences and optional 3D structures",
        "N-X-S/T sequons, propensity scores, surface accessibility, and pocket-proximity risk",
        "NetNGlyc flags eukaryotic N-glycosylation motifs near exposed or active-site regions.",
    ),
    "disulfide_engineering": (
        "Protein 3D PDB or mmCIF coordinates",
        "Candidate residue pairs for engineered disulfide bonds",
        "Disulfide by Design 2 evaluates C-beta geometry and chi3 torsional energy to propose thermostabilizing crosslinks.",
    ),
    "ligand_parameterization_and_electrostatics": (
        "Ligand SMILES/SDF/MOL2 or protein PDB coordinates",
        "AMBER/OpenFF force-field parameters, PQR charges, and Poisson-Boltzmann electrostatic maps",
        "AmberTools, OpenFF Toolkit, and PDB2PQR + APBS prepare holo-enzyme complexes and electrostatic potentials.",
    ),
    "quantum_chemistry": (
        "Cartesian XYZ coordinates, charge, multiplicity, and solvation model",
        "GFN2-xTB geometries, total energies, HOMO-LUMO gaps, dipole moments, and frequencies",
        "xTB runs tight-binding semi-empirical quantum calculations on active-site clusters and ligands.",
    ),
}


def category_page(name, members, folder):
    inputs, results, scope = CATEGORIES[folder.name]
    lines = [
        f"# {name}",
        "",
        "[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)",
        "",
        scope,
        "",
        "| Typical input | Information covered |",
        "|---|---|",
        f"| {inputs} | {results} |",
        "",
        "## Toolkits",
        "",
        (
            "Open a toolkit README to check its installation requirements and current scope. "
            "For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) "
            "and the [example formats](../../../examples/README.md)."
        ),
        "",
        "| Toolkit | Local key | Default Python operation | References |",
        "|---|---|---|---|",
    ]
    for row in members:
        path = Path(relpath(directory(row), folder)).as_posix()
        title = f"[{row['title']}]({path}/README.md)"
        if row["category"] != folder.name:
            title += f" (also in {row['categories'].split('|')[0]})"
        key = f"`{row['id']}`"
        if row["web_id"] != row["id"]:
            key += f" (web ID `{row['web_id']}`)"
        package = directory(row)
        scope = "No standalone API"
        if (package / "api.py").is_file():
            scope = json.loads((package / "schema.json").read_text())["description"]
            scope = " ".join(scope.split()).replace("|", "&#124;")
        lines.append(
            f"| {title} | {key} | {scope} | [README]({path}/README.md) |"
        )
    return lines


def write_navigation():
    links = [
        "# Tool catalog",
        "",
        "[Unified Python and CLI](../README.md#unified-python-and-cli) · [MCP verification](../MCP_REVIEW.md) · [Migration status](../TOOL_AUDIT.md) · [Installation](../CONTRIBUTING.md) · [Examples by tool](../examples/INDEX.md)",
        "",
        (
            f"The [catalog](catalog.csv) groups {len(catalog)} toolkits into {len(modules)} modules. "
            "Each toolkit has one primary directory and local key, even when listed in several categories."
        ),
        "",
        "| Module | Toolkits | Coverage |",
        "|---|---:|---|",
    ]
    for module in modules:
        root = tools / slug(module)
        rows = [r for r in catalog if r["module"] == module]
        description = MODULES[module]
        links.append(
            f"| [{module}]({root.name}/README.md) | {len(rows)} | {description} |"
        )
        index = [
            f"# {module}",
            "",
            "[All modules](../README.md) · [Verification](../../TOOL_AUDIT.md) · [Environment setup](../../CONTRIBUTING.md#environments)",
            "",
            description,
            "",
            "| Category | Typical input | Information covered |",
            "|---|---|---|",
        ]
        for name in dict.fromkeys(
            r["categories"].split("|")[0]
            for r in sorted(rows, key=lambda r: int(r["category_order"]))
        ):
            folder = root / slug(name)
            inputs, results, _ = CATEGORIES[folder.name]
            index.append(
                f"| [{name}]({folder.name}/README.md) | {inputs} | {results} |"
            )
            members = [r for r in rows if name in r["categories"].split("|")]
            page = category_page(name, members, folder)
            (folder / "README.md").write_text("\n".join(page) + "\n")
        index.extend(
            [
                "",
                "## Installation and verification",
                "",
                (
                    "Each category links to the toolkit README and its source and license records. "
                    "Check the audit for the exact operation tested. A source checkout, a report reader "
                    "and a verified model run represent different levels of support."
                ),
                "",
                "[Example files](../../examples/INDEX.md) · [Input formats](../../examples/README.md) · [Local MCP service](../../README.md#local-mcp-service)",
            ]
        )
        (root / "README.md").write_text("\n".join(index) + "\n")
    links.extend(
        [
            "",
            "## Finding an operation",
            "",
            (
                "Select a category to compare inputs and outputs, then open the toolkit README. "
                "The [audit](../TOOL_AUDIT.md) separates installation checks from standalone and MCP tests. "
                "The [legacy inventory](../legacy/README.md) also covers registrations outside these modules."
            ),
            "",
            (
                "Use the [format guide](../examples/README.md) for file conventions and the "
                "[local MCP instructions](../README.md#local-mcp-service) for worker configuration."
            ),
        ]
    )
    (tools / "README.md").write_text("\n".join(links) + "\n")


def write_examples():
    # Build the example directory from the public toolkit links. A private file
    # added to a local examples directory must never show up in the catalog.
    examples = ROOT / "examples"
    pages = [
        "# Example directory",
        "",
        "[File format guide](README.md) · [Verification scope](../TOOL_AUDIT.md)",
        "",
        (
            "Open the toolkit name for its exact operation and limits. The files column includes "
            "any linked regression data. Scalar lookups and counts are shown in the script and JSON."
        ),
    ]
    for module in [*modules, "Additional legacy utilities"]:
        if module in modules:
            items = [
                (r["title"], directory(r)) for r in catalog if r["module"] == module
            ]
        else:
            items = [
                (p.parent.name, p.parent)
                for p in sorted((ROOT / "legacy").glob("*/api.py")) if p.parent.name in inventory
            ]
        items = [(name, path) for name, path in items if (path / "api.py").is_file()]
        if not items:
            continue
        pages.extend(["", f"## {module}", ""])
        if module == "Enzyme Properties":
            pages.extend([
                "DeepTMHMM uses a protein FASTA. The other examples use illustrative reports to test file parsing and arithmetic. "
                "Their values do not represent new predictions or experimental results.",
                "",
            ])
        pages.extend(
            [
                "| Toolkit | Files | Python | MCP input |",
                "|---|---|---|---|",
            ]
        )
        for title, path in items:
            base = Path(relpath(path, examples)).as_posix()
            readme = (path / "README.md").read_text()
            names = dict.fromkeys(re.findall(r"\]\(examples/([\w.-]+)\)", readme))
            files = " · ".join(
                f"[{name}]({base}/examples/{name})"
                for name in names
                if name not in {"request.json", "response.json"}
            )
            pages.append(
                f"| [{title}]({base}/README.md) | {files or 'Scalar arguments'} | "
                f"[example.py]({base}/example.py) | [request.json]({base}/examples/request.json) |"
            )
    (examples / "INDEX.md").write_text("\n".join(pages) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--navigation-only",
        action="store_true",
        help="Leave the example index unchanged",
    )
    args = parser.parse_args()
    write_navigation()
    if not args.navigation_only:
        write_examples()
