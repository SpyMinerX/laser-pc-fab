<#
.SYNOPSIS
  Creates the next numbered experiment folder from experiments/_template.
.EXAMPLE
  .\tools\new-experiment.ps1 -Name "material-test-grid"
  -> experiments\002-material-test-grid\report.md + images\
#>
param(
    [Parameter(Mandatory = $true)][string]$Name
)

$root = Split-Path -Parent $PSScriptRoot
$expDir = Join-Path $root "experiments"
$template = Join-Path $expDir "_template"

$slug = ($Name.ToLower() -replace '[^a-z0-9]+', '-').Trim('-')
$last = Get-ChildItem $expDir -Directory |
    Where-Object { $_.Name -match '^(\d{3})-' } |
    ForEach-Object { [int]$Matches[1] } |
    Sort-Object | Select-Object -Last 1
$num = '{0:D3}' -f ([int]$last + 1)

$target = Join-Path $expDir "$num-$slug"
Copy-Item $template $target -Recurse

$report = Join-Path $target "report.md"
$date = Get-Date -Format 'yyyy-MM-dd'
(Get-Content $report -Raw -Encoding utf8) `
    -replace '# NNN: Title', "# ${num}: $Name" `
    -replace 'YYYY-MM-DD', $date |
    Set-Content $report -Encoding utf8 -NoNewline

Write-Host "Created $target"
Write-Host "Put photos in $(Join-Path $target 'images'), then fill in report.md"
