# GitOps deployment with ArgoCD

Flow: push code → CI tests, builds, scans (Trivy) and pushes images → CI commits the new tags to `k8s/kustomization.yaml` → ArgoCD syncs the cluster.

## 1. Install ArgoCD

```bash
kubectl create namespace argocd
kubectl apply -n argocd --server-side --force-conflicts \
  -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
kubectl -n argocd rollout status deployment/argocd-server --timeout=300s
```

## 2. Create the application secret (once, never in Git)

```bash
kubectl create namespace elearning
kubectl apply -f k8s/secret.yaml   # after replacing every CHANGE_ME locally
```

Skip this step if `app-secrets` already exists (`kubectl -n elearning get secret app-secrets`).

## 3. Register the application

Push these files to `Master-DevOps-2` first, then:

```bash
kubectl apply -f argocd/application.yaml
kubectl -n argocd get applications
```

## 4. Open the UI

```bash
kubectl -n argocd port-forward --address 0.0.0.0 svc/argocd-server 8080:443
```

In another terminal, get the initial `admin` password:

```bash
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d; echo
```

Open `https://<NODE_IP>:8080` (self-signed certificate) and log in.

## Demo

- **CI to cluster:** change something in a service and push. A `chore(deploy)` commit appears and ArgoCD rolls out the new pods (it polls Git every few minutes, or click **Refresh**).
- **Self-heal:** run `kubectl -n elearning scale deployment/course-service --replicas=3`. ArgoCD restores it to 1.
- **Rollback:** `git revert` the `chore(deploy)` commit and push.

## Monitoring application
The Prometheus / Grafana stack is a second application, kept separate from the platform one so each can be synced and rolled back on its own:

```bash
kubectl apply -f argocd/monitoring-application.yaml
kubectl -n argocd get applications
```

It watches the `monitoring/` path with the same automated prune/self-heal policy. See [monitoring/README.md](../monitoring/README.md).
