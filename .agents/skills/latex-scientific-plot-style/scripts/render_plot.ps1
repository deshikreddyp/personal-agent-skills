param(
    [Parameter(Mandatory = $true)]
    [string]$TexPath,
    [int]$Dpi = 180,
    [string]$LatexExecutable = "pdflatex",
    [string]$PdfToCairoExecutable = "pdftocairo"
)

$ErrorActionPreference = "Stop"
$resolvedTex = (Resolve-Path -LiteralPath $TexPath).Path
$plotDirectory = Split-Path -Parent $resolvedTex
$texName = Split-Path -Leaf $resolvedTex
$stem = [System.IO.Path]::GetFileNameWithoutExtension($texName)
$pdfPath = Join-Path $plotDirectory "$stem.pdf"
$pngBase = Join-Path $plotDirectory $stem
$pngPath = "$pngBase.png"
$svgPath = Join-Path $plotDirectory "$stem.svg"

Push-Location $plotDirectory
try {
    foreach ($generatedPath in @($pdfPath, $pngPath, $svgPath)) {
        if (Test-Path -LiteralPath $generatedPath) {
            Remove-Item -LiteralPath $generatedPath -Force
        }
    }

    foreach ($latexPass in 1..2) {
        if (Test-Path -LiteralPath $pdfPath) {
            Remove-Item -LiteralPath $pdfPath -Force
        }
        & $LatexExecutable -interaction=nonstopmode -halt-on-error $texName
        if (-not (Test-Path -LiteralPath $pdfPath)) {
            throw "LaTeX did not create $pdfPath on pass $latexPass."
        }
    }

    & $PdfToCairoExecutable -png -r $Dpi -singlefile $pdfPath $pngBase
    if (-not (Test-Path -LiteralPath $pngPath)) {
        throw "PDF-to-PNG conversion did not create $pngPath."
    }

    & $PdfToCairoExecutable -svg $pdfPath $svgPath
    if (-not (Test-Path -LiteralPath $svgPath)) {
        throw "PDF-to-SVG conversion did not create $svgPath."
    }
}
finally {
    Pop-Location
}

foreach ($extension in @("aux", "log")) {
    $temporaryPath = Join-Path $plotDirectory "$stem.$extension"
    if (Test-Path -LiteralPath $temporaryPath) {
        Remove-Item -LiteralPath $temporaryPath -Force
    }
}

Write-Output "PDF: $pdfPath"
Write-Output "PNG: $pngPath"
Write-Output "SVG: $svgPath"
