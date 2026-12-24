# Monitoring stack (Prometheus + Grafana)

These manifests deploy the supervision layer of the platform into the
`monitoring` namespace:

| Component | Image | Role |
| :--- | :--- | :--- |
| Prometheus | `prom/prometheus:v2.53.1` | Scrapes and stores metrics, evaluates the alert rules |
| Grafana | `grafana/grafana:11.3.0` | Dashboards, provisioned from `grafana/*.json` |
| kube-state-metrics | `registry.k8s.io/kube-state-metrics/kube-state-metrics:v2.12.0` | Kubernetes object state (pod phases, replicas, restarts) |
| node-exporter (DaemonSet) | `quay.io/prometheus/node-exporter:v1.8.2` | Node CPU / memory / filesystem metrics |

## What is collected

- **Application metrics.** The FastAPI services (`course-service`,
  `analytics-service`, `ai-tutor-service`) and the Node.js `user-service` are
  instrumented with `prometheus-client` / `prom-client`. They expose
  `http_requests_total{service,method,route,status}` and
  `http_request_duration_seconds{service,method,route}` (plus process
  metrics). Because the analytics service already serves business metrics
  under `/metrics`, its Prometheus endpoint lives at `/metrics/prometheus`;
  the other services use `/metrics`.
- **Cluster metrics.** kube-state-metrics (workload state), node-exporter
  (hosts), and kubelet / cAdvisor (containers) via the Kubernetes API proxy.

Discovery is annotation based: every pod carrying
`prometheus.io/scrape: "true"` is scraped automatically, with
`prometheus.io/port` and `prometheus.io/path`. The four service Deployments,
node-exporter and kube-state-metrics carry these annotations. The elearning
namespace keeps its default-deny NetworkPolicy: `k8s/monitoring-scrape-policy.yaml`
opens only the metrics ports to the `monitoring` namespace.

## Alert rules

Defined in `prometheus-rules.yaml` and evaluated by Prometheus:

| Alert | Fires when | Severity |
| :--- | :--- | :--- |
| `ServiceDown` | a service scrape target is unreachable for 2 min | critical |
| `HttpErrorRateHigh` | more than 5% of a service's requests answer 5xx over 5 min | critical |
| `HttpLatencyHigh` | a service's p95 latency stays above 2 s for 10 min | warning |
| `PodCrashLooping` | a container restarted more than 3 times in 30 min | critical |
| `PodNotReady` | a pod is not Ready for 10 min | warning |
| `DeploymentReplicasUnavailable` | a Deployment runs below its replica count for 10 min | warning |
| `NodeHighCPU` | a node stays above 90% CPU for 10 min | warning |
| `NodeLowMemory` | a node drops below 10% available memory | warning |
| `NodeFilesystemAlmostFull` | a filesystem drops below 15% free space | warning |

Firing alerts appear in the Prometheus UI (`/alerts`), as `ALERTS` series on
both Grafana dashboards, and as Prometheus metrics. Alertmanager (email /
Slack routing) can be added later without changing these rules.

## Dashboards

The JSON files under [`grafana/`](../grafana) are the source of truth:

- `elearning-platform-overview.json`: scrape target health, request rate,
  p50/p95 latency, 4xx/5xx rates, top routes, per-pod CPU/memory, restarts.
- `elearning-kubernetes-cluster.json`: node CPU/memory/filesystems, pods by
  phase, desired vs available replicas, restarts, firing alerts.

Two ways to get them into Grafana:

1. **Automatic (recommended).** `scripts/build-grafana-dashboards-configmap.sh`
   packages every `grafana/*.json` into
   `monitoring/grafana-dashboards-configmap.yaml`. That ConfigMap is mounted
   in the Grafana pod and loaded by the file provisioner, under the
   `E-Learning` folder. After editing a dashboard, run the script, commit,
   and the GitOps sync updates Grafana (reload takes up to 30 s).
2. **Manual import.** In Grafana: Dashboards -> New -> Import ->
   "Upload JSON file" -> pick a file from `grafana/`. The datasource
   `Prometheus` is already provisioned, so the import works out of the box.

## Deploy

Prerequisite: the monitoring stack only makes sense on top of the deployed
platform (`k8s/`), including the instrumented service images built by CI.

```bash
# create the Gmail App Password secret required by Alertmanager
kubectl -n monitoring create secret generic alertmanager-smtp \
  --from-literal=smtp_password='YOUR_GMAIL_APP_PASSWORD'

# manual
kubectl apply -k monitoring

# or GitOps: register the second ArgoCD application, then let it sync
kubectl apply -n argocd -f argocd/monitoring-application.yaml
kubectl -n argocd get app elearning-monitoring
```

> ArgoCD-managed deployments (ArgoCD itself, and previously the `elearning`
> application) need no scraping here; they can be added later with their own
> exporters (kube-prometheus-stack style).

## Access

Add the monitoring hosts next to the platform hosts in `/etc/hosts`
(same node IP as `elearning.local`):

```text
<NODE_IP> grafana.elearning.local prometheus.elearning.local
```

- Grafana: `http://grafana.elearning.local` — login `admin` / `admin`
  (change `GF_SECURITY_ADMIN_PASSWORD` in `monitoring/grafana.yaml` before
  exposing it further).
- Prometheus: `http://prometheus.elearning.local` — targets at `/targets`,
  alerts at `/alerts`.

## Verify

```bash
kubectl -n monitoring get pods,svc,ingress
kubectl -n elearning get pods -o yaml | grep -A3 prometheus.io/scrape
# targets should show the 4 services + node-exporter + kube-state-metrics
kubectl -n monitoring exec deploy/prometheus -- wget -qO- localhost:9090/api/v1/targets | head -c 400
# a service endpoint answers in Prometheus exposition format
kubectl -n elearning exec deploy/course-service -- \
  python -c "import urllib.request; print(urllib.request.urlopen('http://localhost:8001/metrics').read()[:200])"
# send a test alert to Alertmanager to verify email notifications
kubectl -n monitoring exec deploy/alertmanager -- wget -qO- --header="Content-Type: application/json" --post-data='[{"labels":{"alertname":"TestEmailAlert","severity":"critical","service":"demo"},"annotations":{"summary":"Test alert from Alertmanager","description":"If you received this, email alerts are working!"}}]' http://localhost:9093/api/v2/alerts
kubectl -n monitoring logs deploy/alertmanager --tail=20
```

## Storage

Prometheus keeps 7 days of samples on a 10 Gi PVC (`prometheus-data`), Grafana
its state on a 2 Gi PVC. On a k3s cluster both bind the default local-path
StorageClass. To wipe monitoring history, delete the namespace and re-apply.
