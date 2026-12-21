[CmdletBinding()]
param(
    [switch]$Deploy
)

$ErrorActionPreference = "Stop"
$repositoryRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$dockerDirectory = Join-Path $repositoryRoot "deploy\docker"
$certificateDirectory = Join-Path $dockerDirectory "certs"

$revision = (& git -C $repositoryRoot rev-parse --short HEAD).Trim()
if ($LASTEXITCODE -ne 0) {
    throw "Unable to identify the source commit."
}
$env:VERSION = "secure-$revision"

$keystoreEnvironment = Join-Path $certificateDirectory "keystore.env"
$requiredFiles = @(
    $keystoreEnvironment,
    (Join-Path $certificateDirectory "ca.crt"),
    (Join-Path $certificateDirectory "identity\server.p12"),
    (Join-Path $certificateDirectory "keys\jwks.json")
)
foreach ($service in @("identity", "community", "workshop", "chatbot", "web", "gateway")) {
    $requiredFiles += Join-Path $certificateDirectory "$service\server.crt"
    $requiredFiles += Join-Path $certificateDirectory "$service\server.key"
}
$missingFiles = @($requiredFiles | Where-Object { -not (Test-Path -LiteralPath $_) })
if ($missingFiles.Count -gt 0) {
    throw "Required local TLS/JWKS files are missing. Run generate-dev-certs.sh first; no values are printed."
}

function Get-ImageId([string]$Reference) {
    $result = & docker image ls --quiet $Reference
    if ($LASTEXITCODE -ne 0) {
        throw "Unable to inspect Docker image reference $Reference."
    }
    return ($result | Out-String).Trim()
}

$requiredImages = @(
    "crapi/crapi-identity:$env:VERSION",
    "crapi/crapi-community:$env:VERSION",
    "crapi/crapi-workshop:$env:VERSION",
    "crapi/crapi-chatbot:$env:VERSION",
    "crapi/crapi-web:$env:VERSION",
    "crapi/gateway-service:$env:VERSION"
)
foreach ($image in $requiredImages) {
    if (-not (Get-ImageId $image)) {
        throw "Required image is missing: $image. Run build-secure-images.ps1 first."
    }
}

$composeArguments = @(
    "--env-file", $keystoreEnvironment,
    "--project-name", "crapi-secure",
    "--file", (Join-Path $dockerDirectory "docker-compose.yml"),
    "--file", (Join-Path $dockerDirectory "docker-compose.secure.yml")
)
& docker compose @composeArguments config --quiet
if ($LASTEXITCODE -ne 0) {
    throw "Secure Compose configuration is invalid; no containers were started."
}

if (-not $Deploy) {
    Write-Output "Configuration and image tags validated. No containers were started."
    Write-Output "Pass -Deploy only when you intend to start the isolated secure stack."
    return
}

& docker compose @composeArguments up --detach
if ($LASTEXITCODE -ne 0) {
    throw "Secure Compose deployment failed. Original containers and volumes were not targeted."
}
