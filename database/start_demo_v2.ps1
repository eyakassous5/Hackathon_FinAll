param([string]$PgBin, [int]$ApiPort = 8012, [ValidateSet(5173,5174)][int]$WebPort = 5174, [switch]$BrowserTest)
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
$python = Join-Path $repo 'venv/Scripts/python.exe'
if (!(Test-Path -LiteralPath $python)) { throw 'Environnement Python venv introuvable.' }

if (!$PgBin) {
    $installed = Join-Path $env:ProgramFiles 'PostgreSQL/17/bin'
    if (Test-Path -LiteralPath (Join-Path $installed 'pg_ctl.exe')) {
        $PgBin = $installed
    } else {
        $PgBin = (Get-ChildItem "$env:TEMP/riz9i-pg17-edb*" -Filter pg_ctl.exe -Recurse |
            Select-Object -First 1).DirectoryName
    }
}
if (!$PgBin -or !(Test-Path -LiteralPath (Join-Path $PgBin 'pg_ctl.exe'))) {
    throw 'Fournir le dossier des exécutables PostgreSQL 17 avec -PgBin.'
}
if (!(Test-Path "$env:LOCALAPPDATA/RIZ9I/Postgres17-V2/ready")) {
    throw 'Préparer le clone V2 selon database/LOCAL_V2.md.'
}
$npm = (Get-Command npm.cmd -ErrorAction SilentlyContinue).Source
if (!$npm) {
    $nodePaths = @($env:NVM_SYMLINK, 'C:\nvm4w\nodejs', (Join-Path $env:ProgramFiles 'nodejs'),
        (Join-Path $env:LOCALAPPDATA 'Programs/nodejs'))
    foreach ($nodePath in $nodePaths) {
        if ($nodePath -and (Test-Path -LiteralPath (Join-Path $nodePath 'npm.cmd'))) {
            $npm = Join-Path $nodePath 'npm.cmd'
            break
        }
    }
}
if (!$npm) { throw 'npm.cmd introuvable. Vérifier le chemin de Node.js.' }
$env:PATH = (Split-Path $npm -Parent) + ';' + $env:PATH
if (!(Test-Path (Join-Path $repo 'frontend/node_modules/vite/bin/vite.js'))) {
    throw 'Installer les dépendances frontend avec npm ci dans frontend.'
}
foreach ($port in @($ApiPort, $WebPort)) {
    $listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, $port)
    $listener.ExclusiveAddressUse = $true
    try { $listener.Start() } catch { throw "Port $port indisponible. Aucun processus arrêté." }
    finally { $listener.Stop() }
}

$env:VITE_RIZ9I_DB_MODE = 'local_v2'
$env:VITE_API_URL = "http://127.0.0.1:$ApiPort"
$backendScript = Join-Path $PSScriptRoot 'local_v2.ps1'
$action = if ($BrowserTest) { 'browser-test' } else { 'serve' }
$backend = Start-Process powershell.exe -PassThru -WorkingDirectory $repo -ArgumentList @(
    '-NoProfile','-ExecutionPolicy','Bypass','-File',('"' + $backendScript + '"'),
    '-PgBin',('"' + $PgBin + '"'),'-Action',$action,'-ApiPort',$ApiPort
)
for ($attempt = 0; $attempt -lt 90; $attempt++) {
    if ($backend.HasExited) { throw 'Le backend local V2 a quitté. Consulter sa console.' }
    try { $mode = Invoke-RestMethod "${env:VITE_API_URL}/environment" -TimeoutSec 2 } catch { $mode = $null }
    if ($mode.database_mode -eq 'local_v2') { break }
    Start-Sleep -Seconds 1
}
if ($mode.database_mode -ne 'local_v2') { throw 'Backend local V2 indisponible.' }
Write-Host "RIZ9I V2 : http://127.0.0.1:$WebPort"
Push-Location (Join-Path $repo 'frontend')
try {
    & $npm run dev -- --host 127.0.0.1 --port $WebPort --strictPort --bypass-lock
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
} finally { Pop-Location }
