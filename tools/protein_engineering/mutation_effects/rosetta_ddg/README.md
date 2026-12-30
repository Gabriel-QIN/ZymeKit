# Rosetta FastRelax & cartesian_ddg

![Rosetta FastRelax & cartesian_ddg Banner](assets/banner.jpg)

Protein structure relaxation (`FastRelax`), mutational stability change calculation (`cartesian_ddg`), and optional active-site matching (`RosettaMatch`) wrapping local Rosetta release-371 static binaries.

## Local assets

- Rosetta root: set `ROSETTA_HOME` to your Rosetta release directory
- Binaries: `main/source/bin/{relax,cartesian_ddg,match}.static.linuxgccrelease`
- Database: `main/database`
- Optional PyRosetta env: set `PYTHON_BIN` to your PyRosetta Python interpreter

Override with `ROSETTA_HOME` or the `rosetta_home` argument.

## Usage

```bash
python3 api.py < examples/request.json
```

`ddg_reu` is reported in Rosetta Energy Units (`MUT - WT`; negative values indicate stabilization). `ddg_kcal_mol_est` applies the `1 / 2.94` scaling factor for `ref2015_cart` (Park et al., JCTC 2016).
