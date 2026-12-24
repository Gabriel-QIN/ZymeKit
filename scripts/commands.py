"""Refresh the user's managed launchers after relocating packages."""

import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime import ROOT, paths, worker
from scripts.audit import load


def refresh(home: Path):
    destination = home / "bin/enzyme-tools"
    for key, record in load().items():
        file = destination / key
        if not file.is_file() or file.is_symlink() or record.get("real") != "PASS":
            continue
        path = paths[key]
        previous = ROOT / "tools" / path.parent.name / key / "api.py"
        if not any(
            f"# enzyme-tools {p}" in file.read_text().splitlines()
            for p in (previous, path / "api.py")
        ):
            continue
        python, env = worker(key)
        lines = [
            "#!/usr/bin/env bash",
            f"# enzyme-tools {path}/api.py",
            "set -euo pipefail",
            f"cd {shlex.quote(str(path))}",
        ]
        for name in (
            "PYTHON_BIN",
            "PATH",
            key.upper() + "_DATA",
            "OPENBLAS_NUM_THREADS",
            "OMP_NUM_THREADS",
            "HF_HUB_OFFLINE",
            "CUDA_VISIBLE_DEVICES",
            "PYTHONDONTWRITEBYTECODE",
            "PYTHONNOUSERSITE",
        ):
            if name in env:
                lines.append("export " + name + "=" + shlex.quote(env[name]))
        lines.append(
            "export ENZYME_OUTPUT_DIR=" + shlex.quote(str(home / "runs" / key))
        )
        lines.append("""case "${1:-run}" in
  info) cat schema.json ;;
  check) exec ./install.sh --check ;;
  run)
    if [[ ${2:-} == --json ]]; then
      exec "$PYTHON_BIN" api.py <<< "$3"
    fi
    exec "$PYTHON_BIN" api.py ;;
  *) echo 'Expected info, check or run' >&2; exit 2 ;;
esac""")
        tmp = file.with_suffix(".new")
        with tmp.open("x") as stream:
            stream.write("\n".join(lines) + "\n")
        tmp.chmod(0o700)
        tmp.replace(file)
        print(key)


if __name__ == "__main__":
    refresh(Path(sys.argv[1]))
