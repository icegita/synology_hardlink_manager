# create_snapshot.ps1
param(
    [string]$OutDir = "$(Split-Path -Path $PSScriptRoot -Parent)",
    [string]$OutName = "",
    [switch]$CreateRelease = $false,
    [string]$ReleaseVersion = "",
    [switch]$IncludeReleaseNotes = $true
)

function Get-ProjectVersion {
    $py = Join-Path (Get-Location) 'pyproject.toml'
    if (Test-Path $py) {
        $match = Select-String -Path $py -Pattern 'version\s*=\s*"([0-9a-zA-Z\.-]+)"' -AllMatches
        if ($match -and $match.Count -gt 0) {
            return $match[0].Matches[0].Groups[1].Value
        }
    }
    return ''
}

$root = Get-Location
$excludes = @('.venv', '.git', 'dist', 'build', '__pycache__', '*.pyc', 'venv', 'env')

Write-Host "Working from: $root"

# determine release version when requested
if ($CreateRelease) {
    if ([string]::IsNullOrWhiteSpace($ReleaseVersion)) {
        $ReleaseVersion = Get-ProjectVersion
    }
    $timestamp = (Get-Date -Format 'yyyyMMdd_HHmmss')
    if ([string]::IsNullOrWhiteSpace($ReleaseVersion)) {
        $ReleaseVersion = $timestamp
    }
    if ([string]::IsNullOrWhiteSpace($OutName)) {
        $OutName = "SynoLink_Explorer_release_${ReleaseVersion}_${timestamp}.zip"
    }
} else {
    if ([string]::IsNullOrWhiteSpace($OutName)) {
        $OutName = "SynoLink_Explorer_snapshot_$(Get-Date -Format 'yyyyMMdd_HHmmss').zip"
    }
}

# collect items to include
$items = Get-ChildItem -Path $root -Force | Where-Object {
    foreach ($e in $excludes) {
        if ($_.Name -like $e -or $_.FullName -like "*$e*") { return $false }
    }
    return $true
}

$temp = Join-Path $env:TEMP ([Guid]::NewGuid().ToString())
New-Item -Path $temp -ItemType Directory | Out-Null

foreach ($it in $items) {
    $dest = Join-Path $temp $it.Name
    if ($it.PSIsContainer) {
        Copy-Item -Path $it.FullName -Destination $dest -Recurse -Force -ErrorAction SilentlyContinue
    } else {
        Copy-Item -Path $it.FullName -Destination $dest -Force -ErrorAction SilentlyContinue
    }
}

# If creating a release, ensure release notes are included
if ($CreateRelease -and $IncludeReleaseNotes) {
    $notesName = "RELEASE_NOTES_${ReleaseVersion}.md"
    $localNotes = Join-Path $root $notesName
    $targetNotes = Join-Path $temp $notesName
    if (Test-Path $localNotes) {
        Copy-Item -Path $localNotes -Destination $targetNotes -Force
    } else {
        # try to generate from git if available
        if (Test-Path (Join-Path $root '.git')) {
            try {
                $gitLog = git --no-pager log --pretty=format:"%h %ad %s" --date=short -n 50 2>$null
            } catch {
                $gitLog = $null
            }
            if ($gitLog) {
                @"
# Release $ReleaseVersion

Date: $(Get-Date -Format 'yyyy-MM-dd')

Recent commits (last 50):

$gitLog
"@ | Out-File -FilePath $targetNotes -Encoding utf8
            } else {
                @"
# Release $ReleaseVersion

Date: $(Get-Date -Format 'yyyy-MM-dd')

Notes: auto-generated release notes.
"@ | Out-File -FilePath $targetNotes -Encoding utf8
            }
        } else {
            @"
# Release $ReleaseVersion

Date: $(Get-Date -Format 'yyyy-MM-dd')

Notes: auto-generated release notes.
"@ | Out-File -FilePath $targetNotes -Encoding utf8
        }
    }
}

$outPath = Join-Path $OutDir $OutName
Compress-Archive -Path (Join-Path $temp '*') -DestinationPath $outPath -Force

# cleanup
Remove-Item -Path $temp -Recurse -Force -ErrorAction SilentlyContinue

Write-Host "Archive created: $outPath" -ForegroundColor Green
