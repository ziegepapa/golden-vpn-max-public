#!/bin/bash
set -euo pipefail
export GOLDEN_EXTRA=nav_extended
exec bash "$(dirname "$0")/run_r4_webkit.sh" "$@"
