param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern("^\d{4,6}$")]
    [string]$StockCode,

    [switch]$SkipExtraction
)

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonExecutable = Join-Path $projectRoot ".venv\Scripts\python.exe"
$bundledRoot = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies"
$nodeExecutable = Join-Path $bundledRoot "node\bin\node.exe"
$bundledModules = Join-Path $bundledRoot "node\node_modules"
$moduleLink = Join-Path $projectRoot "node_modules"

if (-not (Test-Path -LiteralPath $pythonExecutable)) {
    throw "Project Python environment not found: $pythonExecutable"
}
if (-not (Test-Path -LiteralPath $nodeExecutable)) {
    throw "Bundled Node.js not found: $nodeExecutable"
}
if (-not (Test-Path -LiteralPath $moduleLink)) {
    if (-not (Test-Path -LiteralPath $bundledModules)) {
        throw "Bundled spreadsheet modules not found: $bundledModules"
    }
    New-Item -ItemType Junction -Path $moduleLink -Target $bundledModules | Out-Null
}

$companyConfigPath = Join-Path $projectRoot "config\companies.json"
$companyConfigs = Get-Content -LiteralPath $companyConfigPath -Encoding UTF8 -Raw |
    ConvertFrom-Json
$companyProperty = $companyConfigs.PSObject.Properties[$StockCode]
if ($null -eq $companyProperty) {
    $supportedCodes = ($companyConfigs.PSObject.Properties.Name | Sort-Object) -join ", "
    throw "Stock code $StockCode is not configured. Supported codes: $supportedCodes"
}
$companyConfig = $companyProperty.Value
$companyDir = Join-Path (Join-Path $projectRoot "companies") $companyConfig.company_folder
if (-not (Test-Path -LiteralPath $companyDir -PathType Container)) {
    throw "Configured company folder not found: $companyDir"
}

Push-Location $projectRoot
try {
    if (-not $SkipExtraction) {
        & $pythonExecutable "src\extract_company_documents.py" --company-dir $companyDir
    }
    & $pythonExecutable $companyConfig.build_data
    & $pythonExecutable -m unittest discover -s tests -v
    & $pythonExecutable $companyConfig.build_report
    & $nodeExecutable $companyConfig.build_workbook
    & $nodeExecutable $companyConfig.verify_workbook
    & $pythonExecutable "src\publish_deliverables.py" --stock-code $StockCode
    & $pythonExecutable "src\validate_text_integrity.py" --root $projectRoot
    Write-Host "Completed: $StockCode data, tests, Markdown report, and Excel workbook were rebuilt and verified."
} finally {
    Pop-Location
}
