[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$repositoryRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Push-Location $repositoryRoot

function Get-ImageId([string]$Reference) {
    $result = & docker image ls --quiet $Reference
    if ($LASTEXITCODE -ne 0) {
        throw "Unable to inspect Docker image reference $Reference."
    }

    return ($result | Out-String).Trim()
}

try {
    $status = & git status --porcelain
    if ($LASTEXITCODE -ne 0) {
        throw "Unable to inspect Git worktree."
    }
    if ($status) {
        throw "Commit or stash worktree changes before building versioned images."
    }

    $revision = (& git rev-parse --short HEAD).Trim()
    if ($LASTEXITCODE -ne 0) {
        throw "Unable to identify the source commit."
    }
    $version = "secure-$revision"

    $services = @(
        @{
            Image = "crapi/crapi-identity"
            SourceTag = "secure-17dc76f"
            SourceCommit = "17dc76f"
            Context = "services/identity"
            BuildArgs = @("--build-arg", "SERVER_PORT=8080")
        },
        @{
            Image = "crapi/crapi-community"
            SourceTag = "secure-a7c0266"
            SourceCommit = "a7c0266"
            Context = "services/community"
            BuildArgs = @("--build-arg", "SERVER_PORT=8087")
        },
        @{
            Image = "crapi/crapi-workshop"
            SourceTag = $null
            SourceCommit = $null
            Context = "services/workshop"
            BuildArgs = @("--build-arg", "SERVER_PORT=8000")
        },
        @{
            Image = "crapi/crapi-chatbot"
            SourceTag = $null
            SourceCommit = $null
            Context = "services/chatbot"
            BuildArgs = @()
        },
        @{
            Image = "crapi/crapi-web"
            SourceTag = "secure-a7c0266"
            SourceCommit = "a7c0266"
            Context = "services/web"
            BuildArgs = @()
        },
        @{
            Image = "crapi/gateway-service"
            SourceTag = "secure-125fdf3"
            SourceCommit = "125fdf3"
            Context = "services/gateway-service"
            BuildArgs = @()
        }
    )

    foreach ($service in $services) {
        $target = "$($service.Image):$version"
        $targetId = Get-ImageId $target
        if ($targetId) {
            Write-Output "Already available; no rebuild: $target $targetId"
            continue
        }

        $sourceCanBeReused = $false
        if ($service.SourceTag -and $service.SourceCommit) {
            $sourceId = Get-ImageId "$($service.Image):$($service.SourceTag)"
            if ($sourceId) {
                & git diff --quiet $service.SourceCommit HEAD -- $service.Context
                if ($LASTEXITCODE -eq 0) {
                    & docker image tag "$($service.Image):$($service.SourceTag)" $target
                    if ($LASTEXITCODE -ne 0) {
                        throw "Failed to add version tag to $($service.Image)."
                    }
                    Write-Output "Reused without rebuilding: $target $sourceId (built from $($service.SourceCommit))"
                    $sourceCanBeReused = $true
                }
            }
        }
        if ($sourceCanBeReused) {
            continue
        }

        $buildCommand = @(
            "build",
            "--progress=plain",
            "--label", "org.opencontainers.image.revision=$revision",
            "--label", "org.opencontainers.image.version=$version",
            "--tag", $target
        )
        $buildCommand += $service.BuildArgs
        $buildCommand += (Join-Path $repositoryRoot $service.Context)

        & docker @buildCommand
        if ($LASTEXITCODE -ne 0) {
            throw "Docker build failed for $($service.Image)."
        }

        $builtId = Get-ImageId $target
        if (-not $builtId) {
            throw "Docker reported success but $target is not available."
        }
        Write-Output "Built: $target $builtId"
    }
}
finally {
    Pop-Location
}
