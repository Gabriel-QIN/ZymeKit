#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
if (( $# > 1 )) || [[ $# == 1 && $1 != --check ]]; then
    echo "Usage: ./install.sh [--check]" >&2
    exit 2
fi

python_bin=${PYTHON_BIN:-python3}
check_only=false
if (( $# )); then check_only=true; fi
prefix=${TOOL_PREFIX:-}
if [[ -z $prefix ]] && ! $check_only; then
    for program in "$python_bin" cd-hit; do
        if ! command -v "$program" >/dev/null; then
            prefix="$HOME/.conda/envs/enzyme-cdhit"
            break
        fi
    done
fi
if [[ -n $prefix ]]; then
    if [[ $prefix != /* ]]; then prefix="$PWD/$prefix"; fi
    if [[ ! -x "$prefix/bin/python" || ! -x "$prefix/bin/cd-hit" ]]; then
        if $check_only; then
            echo "Missing Python or cd-hit in the selected environment" >&2
            exit 1
        fi
        if [[ ${CONDA_OFFLINE:-false} != true ]]; then
            : "${https_proxy:=${HTTPS_PROXY:-}}"
            : "${https_proxy:?Set HTTPS_PROXY before downloading CD-HIT}"
            export https_proxy http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        fi
        if [[ -d "$prefix/conda-meta" ]]; then
            conda install -y -p "$prefix" -c conda-forge -c bioconda 'python>=3.10' cd-hit=4
        else
            conda create -y -p "$prefix" -c conda-forge -c bioconda python=3.13 pip cd-hit=4
        fi
    fi
    [[ -x "$prefix/bin/python" && -x "$prefix/bin/cd-hit" ]] || exit 1
    export PATH="$prefix/bin:$PATH"
    python_bin="$prefix/bin/python"
fi

command -v cd-hit
# The upstream 4.8.1 help command exits with status 1 even on a working installation.
status=0
help_text=$(cd-hit -h 2>&1) || status=$?
if (( status > 1 )) || [[ ! $help_text =~ CD-HIT[[:space:]]+version[[:space:]]+4\. ]]; then
    echo "Expected CD-HIT 4.x" >&2
    exit 1
fi
echo "${help_text%%$'\n'*}"
"$python_bin" -B "$(dirname "$0")/test_api.py"
