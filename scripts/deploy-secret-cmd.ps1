# Deploy to Kubernetes, creating app-secrets from the command line (secret.yaml is NOT applied).
# Values come from environment variables; any missing one is asked interactively.
$ErrorActionPreference = "Stop"
$K8s = Join-Path $PSScriptRoot "..\k8s"
$Ns = "elearning"

function Invoke-Kubectl {
    & kubectl @args
    if ($LASTEXITCODE -ne 0) { throw "kubectl failed: $args" }
}
function Get-SecretValue($Name) {
    $value = [Environment]::GetEnvironmentVariable($Name)
    if (-not $value) {
        $secure = Read-Host -Prompt $Name -AsSecureString
        $value = [System.Net.NetworkCredential]::new("", $secure).Password
    }
    if (-not $value) { throw "$Name cannot be empty" }
    return $value
}

Write-Host "Target cluster:"
Invoke-Kubectl config current-context

$jwt = Get-SecretValue "JWT_SECRET_KEY"
$mail = Get-SecretValue "EMAIL_PASSWORD"
$nvidia = Get-SecretValue "NVIDIA_API_KEY"
$pg = Get-SecretValue "POSTGRES_PASSWORD"
$pgUrl = "postgresql://learning_user:$([uri]::EscapeDataString($pg))@postgres:5432/learning_platform"

Invoke-Kubectl apply -f "$K8s\namespace.yaml"
$secret = & kubectl -n $Ns create secret generic app-secrets `
    "--from-literal=JWT_SECRET_KEY=$jwt" `
    "--from-literal=EMAIL_PASSWORD=$mail" `
    "--from-literal=NVIDIA_API_KEY=$nvidia" `
    "--from-literal=POSTGRES_PASSWORD=$pg" `
    "--from-literal=MONGODB_URI=mongodb://mongo:27017/learning_platform" `
    "--from-literal=POSTGRES_URL=$pgUrl" `
    --dry-run=client -o yaml
if ($LASTEXITCODE -ne 0) { throw "Could not generate the secret" }
$secret | & kubectl apply -f -
if ($LASTEXITCODE -ne 0) { throw "Could not apply the secret" }

foreach ($f in "configmap","gateway-configmap","postgres-init-configmap","pvc","databases","gateway","user-service",
               "course-service","analytics-service","ai-tutor-service","learning-portal","n8n","ingress","network-policies") {
    Invoke-Kubectl apply -f "$K8s\$f.yaml"
}

# Restart so pods pick up changed secrets/config
Invoke-Kubectl -n $Ns rollout restart deployment
foreach ($r in "statefulset/mongo","statefulset/postgres","statefulset/redis","deployment/user-service",
               "deployment/course-service","deployment/analytics-service","deployment/ai-tutor-service",
               "deployment/learning-portal","deployment/api-gateway","deployment/n8n") {
    Invoke-Kubectl -n $Ns rollout status $r --timeout=300s
}
Invoke-Kubectl -n $Ns get "pods,svc,ingress"
