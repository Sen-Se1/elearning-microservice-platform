#!/usr/bin/env bash
# Build monitoring/grafana-dashboards-configmap.yaml from grafana/*.json.
#
# The dashboard JSON files under grafana/ are the single source of truth.
# They can be imported by hand in the Grafana UI, and this script packages
# them into the ConfigMap that Grafana auto-loads at startup.
#
# Usage: ./scripts/build-grafana-dashboards-configmap.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DASH_DIR="${ROOT}/grafana"
OUT="${ROOT}/monitoring/grafana-dashboards-configmap.yaml"

if ! ls "${DASH_DIR}"/*.json >/dev/null 2>&1; then
  echo "No dashboards found in ${DASH_DIR}" >&2
  exit 1
fi

# Reject dashboards that are not valid JSON before packaging them.
for f in "${DASH_DIR}"/*.json; do
  python3 -c "import json,sys; json.load(open(sys.argv[1]))" "$f" \
    || { echo "Invalid JSON: $f" >&2; exit 1; }
done

kubectl create configmap grafana-dashboards \
  --namespace=monitoring \
  --from-file="${DASH_DIR}" \
  --dry-run=client \
  --output=yaml > "${OUT}"

echo "Wrote ${OUT}"
kubectl -o none --dry-run=client create -f "${OUT}" >/dev/null 2>&1 || true
