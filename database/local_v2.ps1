param(
    [Parameter(Mandatory)][string]$PgBin,
    [ValidateSet('prepare','serve','test','browser-test')][string]$Action = 'serve',
    [string]$Backup,
    [int]$ApiPort = 8000
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Security
$repo = Split-Path $PSScriptRoot -Parent
$root = Join-Path $env:LOCALAPPDATA 'RIZ9I/Postgres17-V2'
$data = Join-Path $root 'data'
$secret = Join-Path $root 'password.dpapi'
$ready = Join-Path $root 'ready'
$port = 55432
$dbName = 'riz9i_local_v2'
$dbUser = 'riz9i_local'
$conn = "host=127.0.0.1 hostaddr=127.0.0.1 port=$port user=$dbUser sslmode=disable"

function Run-Pg([string]$Program, [string[]]$Arguments) {
    & (Join-Path $PgBin "$Program.exe") @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program a échoué ($LASTEXITCODE)." }
}

if ($Action -eq 'prepare') {
    if (!$Backup) { throw 'Fournir le dossier de la sauvegarde métier DPAPI validée.' }
    if (Test-Path -LiteralPath $root) { throw 'Le dossier du clone existe déjà. Aucun fichier écrasé.' }
    $archive = Join-Path $Backup 'public.dump.dpapi'
    if (!(Test-Path -LiteralPath $archive -PathType Leaf)) { throw 'Archive métier introuvable.' }
    $version = Run-Pg 'pg_ctl' @('--version')
    if ($version -notmatch '\b17\.') { throw 'Utiliser les outils PostgreSQL 17.' }
    $probe = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, $port)
    try { $probe.Start() } finally { $probe.Stop() }
    New-Item -ItemType Directory -Path $root | Out-Null
    $sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
    & icacls.exe $root /inheritance:r /grant:r "*${sid}:(OI)(CI)F" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Impossible de protéger le dossier local.' }
    $plain = Join-Path $root 'init-password'
    $dump = Join-Path $root 'public.restore'
    $random = New-Object byte[] 32
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($random) } finally { $rng.Dispose() }
    $password = [Convert]::ToBase64String($random)
    $passwordBytes = [Text.Encoding]::UTF8.GetBytes($password)
    [IO.File]::WriteAllBytes($secret, [Security.Cryptography.ProtectedData]::Protect($passwordBytes, $null, 'CurrentUser'))
    try {
        [IO.File]::WriteAllText($plain, $password, [Text.UTF8Encoding]::new($false))
        Run-Pg 'initdb' @('-D', $data, '--username', $dbUser, '--auth=scram-sha-256', '--encoding=UTF8', '--no-locale', "--pwfile=$plain")
        Add-Content -LiteralPath (Join-Path $data 'postgresql.conf') -Value @"
listen_addresses = '127.0.0.1'
port = $port
"@
        Run-Pg 'pg_ctl' @('-D', $data, '-l', (Join-Path $root 'postgres.log'), '-w', 'start')
        $env:PGPASSWORD = $password
        $manifestFile = Join-Path $Backup 'snapshot.json.dpapi'
        $manifestBytes = [Security.Cryptography.ProtectedData]::Unprotect([IO.File]::ReadAllBytes($manifestFile), $null, 'CurrentUser')
        $manifest = [Text.Encoding]::UTF8.GetString($manifestBytes) | ConvertFrom-Json
        [IO.File]::WriteAllBytes($dump, [Security.Cryptography.ProtectedData]::Unprotect([IO.File]::ReadAllBytes($archive), $null, 'CurrentUser'))
        $digest = (Get-FileHash -LiteralPath $dump -Algorithm SHA256).Hash
        if ($manifest.'public.dump'.sha256 -ne $digest) { throw 'Empreinte de sauvegarde non conforme.' }
        Run-Pg 'createdb' @("--maintenance-db=$conn dbname=postgres", $dbName)
        Run-Pg 'psql' @('-X','-v','ON_ERROR_STOP=1',"$conn dbname=$dbName",'-c',
            'CREATE ROLE anon NOLOGIN; CREATE ROLE authenticated NOLOGIN; CREATE ROLE service_role NOLOGIN BYPASSRLS; CREATE ROLE postgres NOLOGIN; CREATE ROLE supabase_admin NOLOGIN; CREATE ROLE dashboard_user NOLOGIN; CREATE ROLE supabase_auth_admin NOLOGIN; CREATE ROLE supabase_storage_admin NOLOGIN; CREATE ROLE authenticator NOLOGIN;')
        Run-Pg 'psql' @('-X','-v','ON_ERROR_STOP=1',"$conn dbname=$dbName",'-c','DROP SCHEMA public RESTRICT;')
        Run-Pg 'pg_restore' @('--exit-on-error','--no-owner',"--dbname=$conn dbname=$dbName",$dump)
        foreach ($stage in @('up','verify')) {
            Run-Pg 'psql' @('-X','-v','ON_ERROR_STOP=1',"$conn dbname=$dbName",'-f',
                (Join-Path $PSScriptRoot "migrations/20261207_finance_v2_$stage.sql"))
        }
        New-Item -ItemType File -Path $ready | Out-Null
    } finally {
        foreach ($temporary in @($plain, $dump)) {
            if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary }
        }
        Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
    }
    return
}

if (!(Test-Path -LiteralPath $ready)) { throw 'Préparer d’abord le clone local V2.' }
& (Join-Path $PgBin 'pg_ctl.exe') -D $data status | Out-Null
if ($LASTEXITCODE -ne 0) {
    Run-Pg 'pg_ctl' @('-D', $data, '-l', (Join-Path $root 'postgres.log'), '-w', 'start')
}
$env:RIZ9I_LOCAL_PG_PASSWORD = [Text.Encoding]::UTF8.GetString(
    [Security.Cryptography.ProtectedData]::Unprotect([IO.File]::ReadAllBytes($secret), $null, 'CurrentUser'))
$env:RIZ9I_DB_MODE = 'local_v2'
try {
    Push-Location $repo
    try {
        $python = Join-Path $repo 'venv/Scripts/python.exe'
        if ($Action -eq 'test') {
            $env:PGPASSWORD = $env:RIZ9I_LOCAL_PG_PASSWORD
            Run-Pg 'psql' @('-X','-v','ON_ERROR_STOP=1',"$conn dbname=$dbName",'-f','database/tests/finance_v2.sql')
            & $python -m unittest backend.common.tests.test_finance_v2 -v
        } elseif ($Action -eq 'browser-test') {
            $env:VOICE_CONVERSATION_DB = Join-Path $env:TEMP ('riz9i-browser-' + [Guid]::NewGuid() + '.sqlite3')
            try { & $python -m database.browser_test_v2 $ApiPort }
            finally {
                if (Test-Path -LiteralPath $env:VOICE_CONVERSATION_DB) {
                    Remove-Item -LiteralPath $env:VOICE_CONVERSATION_DB
                }
            }
        } else {
            $env:VOICE_CONVERSATION_DB = Join-Path $root 'voice_conversations.sqlite3'
            & $python -m uvicorn backend.main:app --host 127.0.0.1 --port $ApiPort
        }
        if ($LASTEXITCODE -ne 0) { throw "Python a échoué ($LASTEXITCODE)." }
    }
    finally { Pop-Location }
} finally {
    Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
    Remove-Item Env:RIZ9I_LOCAL_PG_PASSWORD -ErrorAction SilentlyContinue
    Remove-Item Env:RIZ9I_DB_MODE -ErrorAction SilentlyContinue
}
