# PowerShell installer for create-django-bolt CLI binary on Windows with SHA-256 verification.
$ErrorActionPreference = "Stop"

[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

$Repo = "bmartel/django-lightning"
$BinName = "create-django-bolt.exe"
$Asset = "create-django-bolt-windows-x86_64.zip"

if ($env:CREATE_DJANGO_BOLT_INSTALL_DIR) {
    $InstallDir = $env:CREATE_DJANGO_BOLT_INSTALL_DIR
} else {
    $InstallDir = Join-Path $env:LocalAppData "create-django-bolt\bin"
}

if (-not (Test-Path $InstallDir)) {
    New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
}

if ($env:CREATE_DJANGO_BOLT_RELEASE_BASE_URL) {
    $BaseUrl = $env:CREATE_DJANGO_BOLT_RELEASE_BASE_URL.TrimEnd("/")
    if (-not $BaseUrl.StartsWith("https://")) {
        throw "CREATE_DJANGO_BOLT_RELEASE_BASE_URL must use https://."
    }
} elseif ($env:CREATE_DJANGO_BOLT_VERSION) {
    $Ver = $env:CREATE_DJANGO_BOLT_VERSION.TrimStart("v")
    if ($Ver -notmatch "^[0-9A-Za-z._-]+$") {
        throw "Invalid CREATE_DJANGO_BOLT_VERSION: $env:CREATE_DJANGO_BOLT_VERSION"
    }
    $BaseUrl = "https://github.com/$Repo/releases/download/v$Ver"
} else {
    $BaseUrl = "https://github.com/$Repo/releases/latest/download"
}

$ArchiveUrl = "$BaseUrl/$Asset"
$SumsUrl = "$BaseUrl/SHA256SUMS"

$TempRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("create-django-bolt-" + [System.Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $TempRoot -Force | Out-Null

try {
    $TempZip = Join-Path $TempRoot $Asset
    $SumsFile = Join-Path $TempRoot "SHA256SUMS"
    $TempExtract = Join-Path $TempRoot "extract"

    Write-Host "Downloading $BinName from $ArchiveUrl..." -ForegroundColor Cyan
    Invoke-WebRequest -Uri $ArchiveUrl -OutFile $TempZip -UseBasicParsing

    Write-Host "Downloading checksum manifest from $SumsUrl..." -ForegroundColor Cyan
    Invoke-WebRequest -Uri $SumsUrl -OutFile $SumsFile -UseBasicParsing

    $ExpectedHash = $null
    foreach ($Line in Get-Content -Path $SumsFile) {
        if ($Line -match "^([0-9a-fA-F]{64})\s+(?:\./)?(.+)$") {
            if ($Matches[2].Trim() -eq $Asset) {
                $ExpectedHash = $Matches[1].ToLowerInvariant()
                break
            }
        }
    }

    if (-not $ExpectedHash) {
        throw "Could not find SHA-256 checksum for $Asset in SHA256SUMS."
    }

    $ActualHash = (Get-FileHash -Path $TempZip -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($ActualHash -ne $ExpectedHash) {
        throw "SHA-256 checksum mismatch for $Asset! Expected: $ExpectedHash, Actual: $ActualHash"
    }

    Write-Host "Verified SHA-256 checksum ($ActualHash)." -ForegroundColor Green

    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $Archive = [System.IO.Compression.ZipFile]::OpenRead($TempZip)
    try {
        $Entry = $Archive.Entries | Where-Object { $_.FullName -eq $BinName } | Select-Object -First 1
        if (-not $Entry) {
            throw "Could not find $BinName inside release archive."
        }
        New-Item -ItemType Directory -Path $TempExtract -Force | Out-Null
        $ExtractedExe = Join-Path $TempExtract $BinName
        [System.IO.Compression.ZipFileExtensions]::ExtractToFile($Entry, $ExtractedExe, $true)
    } finally {
        $Archive.Dispose()
    }

    $DestinationExe = Join-Path $InstallDir $BinName
    Copy-Item -Path $ExtractedExe -Destination $DestinationExe -Force
} finally {
    Remove-Item -Path $TempRoot -Recurse -Force -ErrorAction SilentlyContinue
}

$UserPath = [Environment]::GetEnvironmentVariable("Path", [EnvironmentVariableTarget]::User)
$PathEntries = @()
if ($UserPath) {
    $PathEntries = $UserPath -split ";" | Where-Object { $_ }
}
if ($PathEntries -notcontains $InstallDir) {
    $NewPath = if ($UserPath) { "$UserPath;$InstallDir" } else { $InstallDir }
    [Environment]::SetEnvironmentVariable("Path", $NewPath, [EnvironmentVariableTarget]::User)
    if ($env:Path) {
        $env:Path = "$env:Path;$InstallDir"
    } else {
        $env:Path = $InstallDir
    }
    Write-Host "Added $InstallDir to User PATH. Restart your terminal if the command is not immediately found." -ForegroundColor Yellow
}

Write-Host "Successfully installed $BinName to $DestinationExe!" -ForegroundColor Green
Write-Host "Run 'create-django-bolt new my-app' in your terminal to get started." -ForegroundColor Cyan
