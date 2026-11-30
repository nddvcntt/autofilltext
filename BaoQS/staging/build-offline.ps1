param(
    [string]$Tag = "baoqs-web:offline-$(Get-Date -Format yyyyMMddHHmmss)",
    [string]$Output = "..\artifacts\baoqs-offline"
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$outputRoot = [IO.Path]::GetFullPath((Join-Path $root $Output))
New-Item -ItemType Directory -Force -Path $outputRoot | Out-Null
docker version | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Docker Engine is unavailable.' }
docker build --pull=false --tag $Tag $root
if ($LASTEXITCODE -ne 0) { throw 'Docker build failed.' }
$safeTag = $Tag -replace '[^A-Za-z0-9_.-]', '_'
$imageTar = Join-Path $outputRoot "$safeTag.tar"
docker save --output $imageTar $Tag
if ($LASTEXITCODE -ne 0) { throw 'Docker save failed.' }
$sha = (Get-FileHash $imageTar -Algorithm SHA256).Hash.ToLowerInvariant()
Set-Content -Path (Join-Path $outputRoot "$safeTag.tag") -Value $Tag -NoNewline
@("image=$Tag", "archive=$([IO.Path]::GetFileName($imageTar))", "sha256=$sha", "built_utc=$([DateTime]::UtcNow.ToString('o'))") | Set-Content (Join-Path $outputRoot "$safeTag.manifest.txt")
Write-Host "Image archive: $imageTar"
Write-Host "SHA256: $sha"
