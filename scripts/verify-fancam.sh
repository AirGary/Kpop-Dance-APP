#!/usr/bin/env bash
# Fancam / multimodel unit-test gate. Runs anywhere (macOS or Linux); tests that
# need machine-local experiment data are skipped with the missing path named.
#
# Python: $FANCAM_PYTHON, else .local-ai/venv/bin/python, else python3.11.
# Minimal environment without the inference stack:
#   python3.11 -m venv /tmp/wv
#   /tmp/wv/bin/pip install -e 'backend/workers/analysis[dev,fancam]' opencv-python-headless==4.11.0.86
#   FANCAM_PYTHON=/tmp/wv/bin/python ./scripts/verify-fancam.sh
# Data locations: see tests/local_paths.py (STAGE_LAB_* environment variables).
set -euo pipefail

readonly root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"

python="${FANCAM_PYTHON:-}"
if [[ -z "$python" ]]; then
  if [[ -x .local-ai/venv/bin/python ]]; then python=.local-ai/venv/bin/python; else python=python3.11; fi
fi
export PYTHONPATH="$root/backend/workers/analysis${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1

printf '%s\n' '== Worker + fancam_demo unit tests =='
"$python" -m pytest backend/workers/analysis/tests -q -p no:cacheprovider

printf '%s\n' '== Fancam framing tests (v3.x) =='
"$python" -m pytest tests/fancam -q -p no:cacheprovider

for suite in multimodel_tracking multimodel_acceptance; do
  printf '== %s ==\n' "$suite"
  "$python" -B -m unittest discover -s "tests/$suite"
done

# tests/multimodel_render/test_inferred_times.py is hash-pinned by
# tests/multimodel_acceptance/check_render_prefix.py, so it is kept byte-for-byte
# and cannot carry its own skip guard. Run it only where its frozen inputs exist.
printf '%s\n' '== multimodel_render =='
if "$python" -c 'import sys; sys.path.insert(0, "tests"); import local_paths as p; sys.exit(0 if p.EXP_ROOT.exists() and p.FIVE_MEMBER_SOURCE.exists() else 1)'; then
  "$python" -B -m unittest discover -s tests/multimodel_render
else
  printf '%s\n' 'SKIPPED: frozen experiment root or five-member source not present (see tests/local_paths.py)'
fi
