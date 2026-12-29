param(
    [string]$Python = 'python',
    [string]$Output = (Join-Path $PSScriptRoot 'dist'),
    [string]$Work = (Join-Path $PSScriptRoot 'build')
)
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $assets = Join-Path $PSScriptRoot 'mm4_installer/assets'
    $scripts = Join-Path $PSScriptRoot '../WORKSPACES/CODEX_V5/scripts'
    $patches = Join-Path $PSScriptRoot '../FINAL/03_PATCH_TRADUCAO'
    & $Python -m PyInstaller --noconfirm --onefile --windowed --noupx `
      --name 'Instalador_MetalMax4_PTBR_BCCI' --distpath $Output --workpath $Work --specpath $Work `
      --paths $scripts --icon (Join-Path $assets 'metal_max_4.ico') `
      --add-data "$assets;mm4_installer/assets" `
      --add-data "$patches/MetalMax4_BCCI_R32.bps;traducao" `
      --add-data "$patches/MetalMax4_BCCI_R32_Camadas_v1.0.1.zip;traducao" `
      --add-data "$patches/licencas;traducao/licencas" main_bcci.py
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller terminou com código $LASTEXITCODE" }
} finally {
    Pop-Location
}
