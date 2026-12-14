<#
Descarga la copia de los datos del proyecto (Release "datos-2026-12-14" de GitHub), comprueba su huella
SHA-256 y la descomprime en data/raw, data/clean y data/curated.

Uso, desde la raíz del repositorio:
    powershell -ExecutionPolicy Bypass -File scripts\descargar_datos_raw.ps1
    powershell -ExecutionPolicy Bypass -File scripts\descargar_datos_raw.ps1 -Zip D:\P3_datos_2026-12-14.zip

Con -Zip usa una copia que ya tienes (por ejemplo, en un USB) y no necesita internet.

La copia la crea scripts\crear_copia_datos.py. No lleva las descargas de PeeringDB, EMSC ni Red Eléctrica,
porque sus condiciones no dejan volver a publicarlas: se bajan de su origen con cpd.publicar --actualizar.
#>
param([string]$Zip)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'  # con la barra de progreso, PowerShell 5 descarga mucho más lento

$Raiz = Split-Path -Parent $PSScriptRoot
$Url = 'https://github.com/MarcMunta/Proyecto-3/releases/download/datos-2026-12-14/P3_datos_2026-12-14.zip'
$ShaEsperado = 'FBF37784E40B42B9D3899EF9BC0D626C2B9C816D3484D657EF10BF9FBEE173A7'

$Descargado = -not $Zip
if ($Descargado) {
    $Zip = Join-Path $env:TEMP 'P3_datos_2026-12-14.zip'
    Write-Host "Descargando la copia de los datos (235 MB) desde:`n  $Url"
    Invoke-WebRequest -Uri $Url -OutFile $Zip -UseBasicParsing
}

$Sha = (Get-FileHash -LiteralPath $Zip -Algorithm SHA256).Hash
if ($Sha -ne $ShaEsperado) {
    throw "La huella SHA-256 no coincide ($Sha). El fichero ha llegado mal: vuelve a intentarlo."
}
Write-Host 'Huella correcta. Descomprimiendo (unos 925 MB)...'

# El zip contiene rutas data/..., así que se descomprime en la raíz del repositorio.
Expand-Archive -LiteralPath $Zip -DestinationPath $Raiz -Force
if ($Descargado) { Remove-Item -LiteralPath $Zip }
Write-Host "Listo: datos en $Raiz\data"
