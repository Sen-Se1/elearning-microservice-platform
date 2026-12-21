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

### Prerequisites



## 📁 Project Structure

```text

```

## 🎓 Master DevOps & Cloud - 2026
This project is part of the integration project for the Master DevOps & Cloud program.
