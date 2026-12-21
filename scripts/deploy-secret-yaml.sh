#!/usr/bin/env bash
# Deploy to Kubernetes, using the values in k8s/secret.yaml.
# Edit k8s/secret.yaml first. Do not commit real values.
set -euo pipefail
K8S="$(cd "$(dirname "$0")/../k8s" && pwd)"
NS=elearning

command -v kubectl >/dev/null || { echo "kubectl not found" >&2; exit 1; }
echo "Target cluster: $(kubectl config current-context)"

if grep -Eq '^[^#]*CHANGE_ME' "$K8S/secret.yaml"; then
  echo "Replace every CHANGE_ME value in k8s/secret.yaml first." >&2
  exit 1
fi

kubectl apply -k "$K8S"

# Restart so pods pick up changed secrets/config
kubectl -n "$NS" rollout restart deployment
for r in statefulset/mongo statefulset/postgres statefulset/redis; do
  kubectl -n "$NS" rollout status "$r" --timeout=300s
done
for d in user-service course-service analytics-service ai-tutor-service learning-portal api-gateway n8n; do
  kubectl -n "$NS" rollout status "deployment/$d" --timeout=300s
done
kubectl -n "$NS" get pods,svc,ingress
