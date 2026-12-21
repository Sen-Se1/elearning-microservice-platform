#!/usr/bin/env bash
set -euo pipefail
K8S="$(cd "$(dirname "$0")/../k8s" && pwd)"
NS=elearning

command -v kubectl >/dev/null || { echo "kubectl not found" >&2; exit 1; }
echo "Target cluster: $(kubectl config current-context)"

ask() {
  if [ -z "${!1:-}" ]; then read -rsp "$1: " "$1"; echo; fi
  [ -n "${!1}" ] || { echo "$1 cannot be empty" >&2; exit 1; }
}
for v in JWT_SECRET_KEY EMAIL_PASSWORD NVIDIA_API_KEY POSTGRES_PASSWORD; do ask "$v"; done

urlencode() {
  local LC_ALL=C s="$1" i c
  for ((i = 0; i < ${#s}; i++)); do
    c="${s:i:1}"
    case "$c" in [a-zA-Z0-9.~_-]) printf '%s' "$c" ;; *) printf '%%%02X' "'$c" ;; esac
  done
}

kubectl apply -f "$K8S/namespace.yaml"
kubectl -n "$NS" create secret generic app-secrets \
  --from-literal=JWT_SECRET_KEY="$JWT_SECRET_KEY" \
  --from-literal=EMAIL_PASSWORD="$EMAIL_PASSWORD" \
  --from-literal=NVIDIA_API_KEY="$NVIDIA_API_KEY" \
  --from-literal=POSTGRES_PASSWORD="$POSTGRES_PASSWORD" \
  --from-literal=MONGODB_URI="mongodb://mongo:27017/learning_platform" \
  --from-literal=POSTGRES_URL="postgresql://learning_user:$(urlencode "$POSTGRES_PASSWORD")@postgres:5432/learning_platform" \
  --dry-run=client -o yaml | kubectl apply -f -

for f in configmap gateway-configmap postgres-init-configmap pvc databases gateway user-service \
         course-service analytics-service ai-tutor-service learning-portal n8n ingress network-policies; do
  kubectl apply -f "$K8S/$f.yaml"
done

# Restart so pods pick up changed secrets/config
kubectl -n "$NS" rollout restart deployment
for r in statefulset/mongo statefulset/postgres statefulset/redis; do
  kubectl -n "$NS" rollout status "$r" --timeout=300s
done
for d in user-service course-service analytics-service ai-tutor-service learning-portal api-gateway n8n; do
  kubectl -n "$NS" rollout status "deployment/$d" --timeout=300s
done
kubectl -n "$NS" get pods,svc,ingress
