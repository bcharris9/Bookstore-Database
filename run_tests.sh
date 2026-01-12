#!/usr/bin/env bash
set -euo pipefail

# Run the pytest suite for the backend. Extra args are passed through.
python -m pytest backend/tests "$@"
