#!/usr/bin/env bash
set -euo pipefail
if grep -Ern "span_|start_span|end_span|scribd\.com|wikipedia\.org|ideagurusolutions|igecorner\.com|yuverse\.ai|visual_element_|audit-proof|zero hallucinations" wiki/ backend/templates/ frontend/ data/ README.md; then
  echo "LINT FAIL: Forbidden strings or secondary URLs detected."
  exit 1
else
  echo "LINT PASS: Zero forbidden strings detected."
  exit 0
fi
