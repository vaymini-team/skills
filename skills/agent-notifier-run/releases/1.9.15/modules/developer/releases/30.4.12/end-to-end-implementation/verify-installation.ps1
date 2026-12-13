# PowerShell 5.1+; local integrity only, no dependency installation or policy changes.
param([string[]]$LoadedPath = @())
$ErrorActionPreference = 'Stop'
try {
    $root = [IO.Path]::GetFullPath($PSScriptRoot).TrimEnd([char[]]@('\','/'))
    $prefix = $root + [IO.Path]::DirectorySeparatorChar
    $version = '30.4.12'
    $manifest = Get-Content -LiteralPath (Join-Path $root 'MANIFEST.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($manifest.version -cne $version -or $null -eq $manifest.files) { throw 'Manifest version mismatch' }
    $entries = @($manifest.files.PSObject.Properties)
    $names = @($entries | ForEach-Object { $_.Name })
    foreach ($core in @('SKILL.md','GLOBAL-DEVELOPMENT-POLICY.md','BROWSER-PROMPT.md','controller/installation.py','verify-installation.ps1')) {
        if ($names -cnotcontains $core) { throw 'Missing core manifest entry' }
    }
    foreach ($entry in $entries) {
        $name = $entry.Name
        if ($name -notmatch '^[A-Za-z0-9_.-]+(/[A-Za-z0-9_.-]+)*$' -or ($name.Split('/') | Where-Object { $_ -eq '.' -or $_ -eq '..' }) -or $entry.Value -cnotmatch '^[0-9a-f]{64}$') { throw 'Invalid manifest entry' }
        $full = [IO.Path]::GetFullPath((Join-Path $root $name))
        if (-not $full.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)) { throw 'Manifest path outside package' }
        # Refuse symlinks and junctions under the installation root.
        $walk = $root
        foreach ($part in $name.Split('/')) {
            $walk = Join-Path $walk $part
            $item = Get-Item -LiteralPath $walk -Force
            if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Linked manifest path' }
        }
        if (-not (Test-Path -LiteralPath $full -PathType Leaf)) { throw "Missing package file: $name" }
        if ((Get-FileHash -LiteralPath $full -Algorithm SHA256).Hash.ToLowerInvariant() -cne $entry.Value) { throw "Mismatched package file: $name" }
    }
    foreach ($path in $LoadedPath) {
        $full = [IO.Path]::GetFullPath($path)
        if (-not $full.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)) { throw 'Mixed installation' }
        $relative = $full.Substring($prefix.Length).Replace('\','/')
        if ($names -cnotcontains $relative) { throw 'Loaded file outside manifest' }
    }
    Write-Output "End-to-End Implementation v$version - package verified"
    exit 0
} catch {
    Write-Output ('FAIL: ' + $_.Exception.Message)
    exit 1
}
