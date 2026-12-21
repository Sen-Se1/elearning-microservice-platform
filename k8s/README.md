# Kubernetes deployment

These manifests deploy the full platform into the `elearning` namespace:

- Namespace, ConfigMap, Secret, PVCs
- StatefulSets for MongoDB, PostgreSQL and Redis
- Deployments + Services for the gateway, user/course/analytics/AI-tutor services, learning portal and n8n
- Ingress routing all traffic through the nginx API gateway

## Prerequisites

- An Ingress controller. On k3s, Traefik is installed by default and `ingress.yaml` uses `ingressClassName: traefik`. For a cluster with NGINX Ingress Controller, change the class to `nginx` and add the matching annotations.
- `kubectl` configured against that cluster
- Access to `ghcr.io/sen-se1/elearning-microservice-platform/*:latest` (public images, or configure an image pull secret)

## Configure before applying

1. Replace the placeholder values in `secret.yaml`, or create the secret outside Git:

   ```bash
   kubectl create namespace elearning --dry-run=client -o yaml | kubectl apply -f -
   kubectl -n elearning create secret generic app-secrets \
     --from-literal=JWT_SECRET_KEY='your_jwt_secret_key' \
     --from-literal=EMAIL_PASSWORD='your_gmail_app_password' \
     --from-literal=NVIDIA_API_KEY='your_nvidia_api_key' \
     --from-literal=POSTGRES_PASSWORD='your_postgres_password' \
     --from-literal=MONGODB_URI='mongodb://mongo:27017/learning_platform' \
     --from-literal=POSTGRES_URL='postgresql://learning_user:your_postgres_password@postgres:5432/learning_platform' \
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

Then browse to the Ingress hosts (default: `http://elearning.local` and `http://n8n.elearning.local`).

## Traefik ingress on k3s

Traefik is the default IngressClass in k3s. If you applied an older manifest with `ingressClassName: nginx`, patch the existing Ingress:

```bash
kubectl -n elearning patch ingress elearning-ingress --type=json -p='[
  {"op":"replace","path":"/spec/ingressClassName","value":"traefik"}
]'

kubectl -n elearning get ingress elearning-ingress
kubectl -n elearning describe ingress elearning-ingress
```

The `ADDRESS` column should list the k3s node IPs. Find them with:

```bash
kubectl -n kube-system get svc traefik
kubectl get nodes -o wide
```

Traefik listens on node port 80. Add one of those IPs to `/etc/hosts` on every machine that needs browser access:

```bash
sudo sh -c 'echo "<NODE_IP> elearning.local n8n.elearning.local" >> /etc/hosts'
```

On Windows, add the same line to `C:\Windows\System32\drivers\etc\hosts`.

Test without changing DNS:

```bash
curl -I -H 'Host: elearning.local' http://<NODE_IP>/
```

Expected result:

```text
HTTP/1.1 200 OK
Server: nginx/1.31.11
X-Powered-By: Next.js
```

## Access n8n

n8n is exposed only through Traefik. Its Kubernetes Service stays `ClusterIP`; no NodePort is used.

The Ingress has a dedicated host:

```text
http://n8n.elearning.local/
```

The related ConfigMap values are:

```yaml
N8N_HOST: "n8n.elearning.local"
WEBHOOK_URL: "http://n8n.elearning.local/"
N8N_FEEDBACK_WEBHOOK_URL: "http://n8n:5678/webhook/feedback"
```

After changing the ConfigMap or Ingress:

```bash
kubectl apply -f k8s/configmap.yaml -f k8s/ingress.yaml
kubectl -n elearning rollout restart deploy/n8n
kubectl -n elearning describe ingress elearning-ingress
```

Verify without DNS:

```bash
curl -I -H 'Host: n8n.elearning.local' http://<NODE_IP>/
```

On the first open, create the n8n owner account. There is no default password.

## Notes

- The gateway nginx configuration is stored in `gateway-configmap.yaml`, so routing changes do not require rebuilding the gateway image.
- The API gateway handles `/api/v1/*` routing; the Ingress only forwards everything to it.
- Storage uses `ReadWriteOnce` claims. On multi-node clusters, pods using the same claim must stay on the node where the volume is attached.
- Image tags use `latest` with `imagePullPolicy: Always`, matching the CI/GHCR workflow. Change to fixed version tags if you need immutable deployments.
