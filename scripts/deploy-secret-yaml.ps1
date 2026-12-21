# Deploy to Kubernetes, using the values in k8s\secret.yaml.
# Edit k8s\secret.yaml first. Do not commit real values.
$ErrorActionPreference = "Stop"
$K8s = Join-Path $PSScriptRoot "..\k8s"
$Ns = "elearning"

function Invoke-Kubectl {
    & kubectl @args
    if ($LASTEXITCODE -ne 0) { throw "kubectl failed: $args" }
}

Write-Host "Target cluster:"
Invoke-Kubectl config current-context

if (Select-String -Path "$K8s\secret.yaml" -Pattern '^[^#]*CHANGE_ME' -Quiet) {
    throw "Replace every CHANGE_ME value in k8s\secret.yaml first."
}
Invoke-Kubectl apply -k $K8s

# Restart so pods pick up changed secrets/config
Invoke-Kubectl -n $Ns rollout restart deployment
foreach ($r in "statefulset/mongo","statefulset/postgres","statefulset/redis","deployment/user-service",
               "deployment/course-service","deployment/analytics-service","deployment/ai-tutor-service",
               "deployment/learning-portal","deployment/api-gateway","deployment/n8n") {
    Invoke-Kubectl -n $Ns rollout status $r --timeout=300s
}
Invoke-Kubectl -n $Ns get "pods,svc,ingress"
