# E-learning Microservice Platform 🎓

A scalable, AI-powered e-learning platform built with a microservices architecture. This project integrates modern web technologies, AI assistance (using Nvidia Nemotron-3.5-super-vl with multimodal document and media processing), and automated feedback workflows.

## 🏗️ Architecture

The platform follows a microservices architecture managed by Docker Compose, with an Nginx API Gateway routing requests to specialized backend services and the frontend.

```mermaid
graph TD
    User((User)) -->|Port 80| Gateway[API Gateway - Nginx]
    Gateway -->|/| Frontend[Learning Portal - Next.js]
    Gateway -->|/api/v1/| CourseSvc[Course Service - FastAPI]
    Gateway -->|/api/v1/users| UserSvc[User Service - Node.js]
    Gateway -->|/api/v1/tutor| AITutorSvc[AI Tutor Svc - FastAPI]
    Gateway -->|/metrics & /events| AnalyticsSvc[Analytics Service - FastAPI]
    
    CourseSvc --> DB_PG[(PostgreSQL)]
    UserSvc --> DB_Mongo[(MongoDB)]
    AnalyticsSvc --> DB_PG
    
    AnalyticsSvc --> DB_Redis[(Redis)]
    AITutorSvc --> Nemotron[Nvidia Nemotron-3.5-super-vl]
    CourseSvc --> DB_Uploads[(Persistent Uploads Volume)]
    
    Feedback(User Feedback) --> n8n[n8n Automation]
```

## 🚀 Key Features

- **AI Tutor:** Contextual Q&A based on courses & lessons, automated quiz generation directly from lesson content (PDF, Audio, Video, Image, Text, YouTube), and personalized recommendations powered by Nvidia Nemotron-3.5-super-vl.
- **n8n Automation:** Automated feedback collection workflow with AI enrichment and notifications.
- **Analytics Dashboard:** Tracking enrollments, course completions, and learning trends.
- **Learning Portal:** Modern, responsive interface built with Next.js and shadcn/ui.
- **API Gateway:** Centralized Nginx proxy for seamless routing between frontend and microservices.

## 🛠️ Technology Stack

| Component | Technology |
| :--- | :--- |
| **Frontend** | Next.js, shadcn/ui, Tailwind CSS |
| **Backend Services** | FastAPI (Python), Express (Node.js) |
| **AI Integration** | Nvidia Nemotron-3.5-super-vl |
| **API Gateway** | Nginx |
| **Databases** | PostgreSQL, MongoDB |
| **Caching & Storage** | Redis, Persistent Docker Volumes |
| **Automation** | n8n |
| **DevOps** | Docker, Docker Compose, Kubernetes |

## 📦 Services Overview

| Service | Responsibility | Internal Port | Exposed Via Gateway |
| :--- | :--- | :--- | :--- |
| **nginx-gateway** | Reverse proxy & API Gateway | `8000` | `80` (HTTP) |
| **learning-portal** | Public portal (Next.js) | `3000` | `/` |
| **course-service** | Course & lesson management (FastAPI) | `8001` | `/api/v1/` |
| **user-service** | Auth (JWT) & profile management (Node.js) | `8002` | `/api/v1/users` |
| **analytics-service** | Tracking & trends (FastAPI) | `8003` | `/metrics`, `/events` |
| **ai-tutor-service** | AI Q&A & quiz generation (FastAPI) | `8004` | `/api/v1/tutor` |
| **n8n-automation** | Feedback workflows | `5678` | `5678` |

## 🛠️ Getting Started

```bash
git clone https://github.com/Sen-Se1/elearning-microservice-platform.git
cd elearning-microservice-platform
```

### Option A: Docker Compose

Requires Docker with the Compose plugin. Images are pulled from GHCR.

1. Create the environment file (PowerShell: `Copy-Item .env.example .env`):

   ```bash
   cp .env.example .env
   ```

2. Edit `.env` and set `JWT_SECRET_KEY`, `NVIDIA_API_KEY`, `EMAIL_USER` and `EMAIL_PASSWORD`. If you change `POSTGRES_PASSWORD`, update `POSTGRES_URL` to match. Set `BASE_URL=http://localhost` so uploaded files are served through the gateway.

3. Start the platform and check it:

   ```bash
   docker compose pull
   docker compose up -d
   docker compose ps
   docker compose logs -f
   ```

4. Open the portal at `http://localhost` and n8n at `http://localhost:5678`.

5. Stop with `docker compose down`. Adding `-v` also **deletes all data**.

To build from your local code instead, uncomment the `build:` entries in `docker-compose.yml` and run `docker compose up -d --build`.

### Option B: Kubernetes

#### Prerequisites

- A cluster with `kubectl` configured. The manifests target k3s with Traefik.
- A default StorageClass.
- Access to the `ghcr.io/sen-se1/elearning-microservice-platform/*` images (public, or configure an image pull secret).

With another Ingress controller, change `ingressClassName` in `k8s/ingress.yaml` and the Traefik selectors in `k8s/network-policies.yaml`.

#### 1. Configure

In `k8s/configmap.yaml`, set your own `EMAIL_USER`. For a real domain, also change the URLs there and the hosts in `k8s/ingress.yaml`.

#### 2. Deploy

Choose **one** of the two methods.

**Method 1: secret created from the command line** (nothing sensitive is written to a file)

```bash
# Linux / macOS
./scripts/deploy-secret-cmd.sh
```

```powershell
# Windows
powershell -ExecutionPolicy Bypass -File .\scripts\deploy-secret-cmd.ps1
```

The script asks for `JWT_SECRET_KEY`, `EMAIL_PASSWORD`, `NVIDIA_API_KEY` and `POSTGRES_PASSWORD`, unless they are already set as environment variables.

**Method 2: secret from `k8s/secret.yaml`**

Replace every `CHANGE_ME` value first. The password inside `POSTGRES_URL` must match `POSTGRES_PASSWORD` (URL-encode special characters). **Do not commit real secrets.**

```bash
# Linux / macOS
./scripts/deploy-secret-yaml.sh
```

```powershell
# Windows
powershell -ExecutionPolicy Bypass -File .\scripts\deploy-secret-yaml.ps1
```

> PostgreSQL sets its password only when its volume is first created. Changing `POSTGRES_PASSWORD` later also requires changing it inside the database.

#### 3. Verify

```bash
kubectl -n elearning get pods,svc,ingress
kubectl -n elearning logs deployment/course-service --tail=50
```

#### 4. Access

Add this line to `/etc/hosts` (Windows: `C:\Windows\System32\drivers\etc\hosts`), using a node IP from `kubectl get nodes -o wide`:

```text
<NODE_IP> elearning.local n8n.elearning.local
```

Then open `http://elearning.local` and `http://n8n.elearning.local`. On first visit, n8n asks you to create the owner account.

#### Remove

```bash
kubectl delete namespace elearning   # deletes the whole deployment, including its volume claims
```

See [k8s/README.md](k8s/README.md) for manual commands, TLS and troubleshooting.

## 🔄 GitOps with ArgoCD

See [argocd/README.md](argocd/README.md).

## 📈 Supervision (Prometheus + Grafana)
The backend services expose Prometheus metrics (`http_requests_total`, `http_request_duration_seconds`, process metrics). The `monitoring/` folder deploys Prometheus, Grafana, kube-state-metrics and node-exporter into the `monitoring` namespace, with alert rules for service availability, error rates, latency, crash loops and node saturation. Dashboards live as importable JSON under `grafana/` and are provisioned into Grafana automatically.
```bash
# 1. Create the Gmail App Password secret for Alertmanager email alerts
kubectl -n monitoring create secret generic alertmanager-smtp \
  --from-literal=smtp_password='YOUR_GMAIL_APP_PASSWORD'

# 2. Deploy the monitoring stack
kubectl apply -k monitoring
# or via GitOps
kubectl apply -f argocd/monitoring-application.yaml
```
After adding or editing any dashboard under `grafana/*.json`, regenerate the ConfigMap (validates JSON and packages the files into `monitoring/grafana-dashboards-configmap.yaml`), then commit and push for ArgoCD to sync:
```bash
./scripts/build-grafana-dashboards-configmap.sh
```
Access: `http://grafana.elearning.local` (admin/admin) and `http://prometheus.elearning.local` after adding those hosts to `/etc/hosts`. Details: [monitoring/README.md](monitoring/README.md).

## 📁 Project Structure

```text
elearning-microservice-platform/
├── .github/workflows/ci.yml   # Tests, Trivy scan, push images to GHCR
├── argocd/                    # ArgoCD Applications (GitOps)
├── backend/
│   ├── ai-tutor-service/      # AI Q&A and quizzes (FastAPI)
│   ├── analytics-service/     # Events and metrics (FastAPI)
│   ├── course-service/        # Courses and lessons (FastAPI)
│   ├── user-service/          # Auth and profiles (Node.js)
│   └── n8n/                   # Feedback workflow export
├── gateway/                   # Nginx API gateway
├── grafana/                   # Grafana dashboards (importable JSON)
│   ├── elearning-platform-overview.json
│   └── elearning-kubernetes-cluster.json
├── k8s/                       # Kubernetes manifests (Kustomize)
├── learning-portal/           # Next.js frontend
├── monitoring/                # Prometheus + Grafana + exporters (Kustomize)
├── scripts/                   # Kubernetes auto-deploy scripts
│   ├── build-grafana-dashboards-configmap.sh
│   ├── deploy-secret-cmd.sh   # Linux/macOS, secret from command line
│   ├── deploy-secret-cmd.ps1  # Windows, secret from command line
│   ├── deploy-secret-yaml.sh  # Linux/macOS, secret from secret.yaml
│   └── deploy-secret-yaml.ps1 # Windows, secret from secret.yaml
├── .env.example               # Environment template for Compose
├── architecture.md            # Architecture notes
├── docker-compose.yml         # Docker Compose stack
└── init.sql                   # PostgreSQL initialisation
```

## 🎓 Master DevOps & Cloud - 2026
This project is part of the integration project for the Master DevOps & Cloud program.