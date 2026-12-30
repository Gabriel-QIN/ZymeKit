#!/usr/bin/env bash
set -euo pipefail
python3 -c "import numpy, torch, Bio; print('READY: rasp (torch', torch.__version__, 'Bio', Bio.__version__, ')')"
