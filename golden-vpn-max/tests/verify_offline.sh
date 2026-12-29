#!/bin/bash
# Keep evidence outputs outside this verified, immutable input.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
python3 -IB pack_manifest.py --check
python3 -B secret_scan.py
python3 -B check_syntax.py .
PYTHONPATH=max python3 -B build_fingerprint.py | cmp - ops/opt/golden-ops-v1/baseline.json
python3 -B -c "from pathlib import Path; assert Path('max/static/golden-final.js').read_text().startswith(Path('tests/city-clock.js').read_text().strip())"
node login_form_test.js
node viewer_controls_test.js
node tests/city-clock.test.js
node tests/dashboard-language.test.js
python3 -B tests/peer_contract.py
python3 -B tests/stage_rehearsal.py
for mask in 022 077; do
    (umask "$mask"; python3 -B -m unittest discover -v)
done
python3 -IB pack_manifest.py --check
