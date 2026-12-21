# Kubernetes deployment

These manifests deploy the full platform into the `elearning` namespace:

- Namespace, ConfigMap, Secret, PVCs
- StatefulSets for MongoDB, PostgreSQL and Redis
- Deployments + Services for the gateway, user/course/analytics/AI-tutor services, learning portal and n8n
- Ingress routing all traffic through the nginx API gateway

## Prerequisites

- A Kubernetes cluster with an NGINX Ingress Controller installed
- `kubectl` configured against that cluster
- Access to `ghcr.io/sen-se1/elearning-microservice-platform/*:latest` (public images, or configure an image pull secret)

## Configure before applying

1. Replace the placeholder values in `secret.yaml`, or create the secret outside Git:

   ```bash
   kubectl create namespace elearning --dry-run=client -o yaml | kubectl apply -f -
   kubectl -n elearning create secret generic app-secrets \
     --from-literal=JWT_SECRET_KEY='...' \
     --from-literal=EMAIL_PASSWORD='...' \
     --from-literal=NVIDIA_API_KEY='...' \
     --from-literal=POSTGRES_PASSWORD='...' \
     --from-literal=MONGODB_URI='mongodb://mongo:27017/learning_platform' \
     --from-literal=POSTGRES_URL='postgresql://learning_user:...@postgres:5432/learning_platform' \
     --dry-run=client -o yaml | kubectl apply -f -
   ```

2. Change `PUBLIC_FRONTEND_URL`, `BASE_URL`, `N8N_HOST`, `WEBHOOK_URL` in `configmap.yaml`, and the `host` in `ingress.yaml`, to your real DNS name. Also set the real `EMAIL_USER` (and `EMAIL_HOST`/`EMAIL_PORT` if not using Gmail).

3. For HTTPS, create a TLS secret named `elearning-tls` in the namespace and uncomment the `tls` block in `ingress.yaml`.

## Apply

Using kustomize (recommended):

```bash
kubectl apply -k k8s
```

Or apply individual manifest files:

```bash
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/configmap.yaml -f k8s/gateway-configmap.yaml \
  -f k8s/postgres-init-configmap.yaml -f k8s/secret.yaml
kubectl apply -f k8s/pvc.yaml -f k8s/databases.yaml
kubectl apply -f k8s/gateway.yaml -f k8s/user-service.yaml -f k8s/course-service.yaml \
  -f k8s/analytics-service.yaml -f k8s/ai-tutor-service.yaml -f k8s/learning-portal.yaml \
  -f k8s/n8n.yaml -f k8s/ingress.yaml
```

> If you create `app-secrets` separately, remove `secret.yaml` from `k8s/kustomization.yaml` before applying, or `kubectl apply -k` will overwrite it.

## Verify

```bash
kubectl -n elearning get pods,svc,ingress
kubectl -n elearning rollout status deployment/api-gateway
kubectl -n elearning rollout status deployment/learning-portal
kubectl -n elearning logs deployment/course-service --tail=50
```

Then browse to the Ingress host (default: `http://elearning.local`).

## Notes

- The gateway nginx configuration is stored in `gateway-configmap.yaml`, so routing changes do not require rebuilding the gateway image.
- The API gateway handles `/api/v1/*` routing; the Ingress only forwards everything to it.
- Storage uses `ReadWriteOnce` claims. On multi-node clusters, pods using the same claim must stay on the node where the volume is attached.
- Image tags use `latest` with `imagePullPolicy: Always`, matching the CI/GHCR workflow. Change to fixed version tags if you need immutable deployments.
