<#
Prepara, sube y comprueba la web pública (GitHub Pages, rama gh-pages).
Fusionar en main NO actualiza la web: hay que ejecutar este script.

Uso, desde la raíz del repositorio:
    powershell -ExecutionPolicy Bypass -File scripts\publicar_web.ps1             # compila y prepara; no sube nada
    powershell -ExecutionPolicy Bypass -File scripts\publicar_web.ps1 -Subir      # además, sube la rama gh-pages
    powershell -ExecutionPolicy Bypass -File scripts\publicar_web.ps1 -Comprobar  # compara la web con la rama, fichero a fichero

Necesita Git, Node y una publicación activa (frontend\public\data\publicacion.json).
#>
param(
    [switch]$Subir,
    [switch]$Comprobar,
    [string]$Url = 'https://marcmunta.github.io/Proyecto-3'
)
$ErrorActionPreference = 'Stop'

$Raiz = Split-Path -Parent $PSScriptRoot
$Frontend = Join-Path $Raiz 'frontend'
$Dist = Join-Path $Frontend 'dist'

function Invoke-Nativo {
    # Ejecuta un programa y se detiene si termina con error.
    param([string]$Programa, [string[]]$Argumentos)
    & $Programa @Argumentos
    if ($LASTEXITCODE -ne 0) { throw "$Programa $($Argumentos -join ' ') ha terminado con el código $LASTEXITCODE." }
}

function Test-Web {
    # Compara el tamaño de cada fichero servido con el de la rama: un 200 con 0 bytes también es un fallo.
    Invoke-Nativo git @('-C', $Raiz, 'fetch', '--quiet', 'origin', 'gh-pages')
    $malos = 0
    $total = 0
    foreach ($linea in (git -C $Raiz ls-tree -r -l origin/gh-pages)) {
        $datos, $ruta = $linea -split "`t", 2
        if ($ruta -eq '.nojekyll') { continue }
        $esperado = ($datos -split '\s+')[3]
        $total++
        # Sin compresión, para que el tamaño recibido sea el del fichero.
        $respuesta = curl.exe --silent --head --header 'Accept-Encoding: identity' "$Url/$($ruta)?c=$(Get-Random)"
        $longitud = $respuesta | Select-String -Pattern '^content-length:\s*(\d+)' | Select-Object -Last 1
        $recibido = if ($longitud) { $longitud.Matches[0].Groups[1].Value } else { 'sin respuesta' }
        if ($recibido -ne $esperado) {
            $malos++
            Write-Host "MAL  $ruta  (esperado: $esperado bytes; recibido: $recibido)"
        }
    }
    Write-Host "$($total - $malos) de $total ficheros correctos en $Url"
    if ($malos -gt 0) { exit 1 }
}

if ($Comprobar) {
    Test-Web
    exit 0
}

$Puntero = Join-Path $Frontend 'public\data\publicacion.json'
if (-not (Test-Path -LiteralPath $Puntero)) {
    throw 'No hay ninguna publicación activa. Ejecuta antes python -m cpd.publicar o recupera los datos publicados (ver Manual).'
}
$Version = (Get-Content -LiteralPath $Puntero -Raw -Encoding UTF8 | ConvertFrom-Json).version
Write-Host "Publicación activa: $Version"

Push-Location $Frontend
try {
    Invoke-Nativo npm.cmd @('ci')
    Invoke-Nativo npm.cmd @('test')
    Invoke-Nativo npm.cmd @('run', 'build')
}
finally { Pop-Location }

# En la web solo va la versión activa, y su datos.json sustituye al de respaldo.
$Versiones = Join-Path $Dist 'data\versiones'
if (-not (Test-Path -LiteralPath (Join-Path $Versiones $Version))) { throw "Falta la carpeta de la versión $Version." }
Get-ChildItem -LiteralPath $Versiones -Directory | Where-Object Name -ne $Version | Remove-Item -Recurse -Force
Copy-Item -LiteralPath (Join-Path $Versiones "$Version\datos.json") -Destination (Join-Path $Dist 'data\datos.json') -Force
Get-ChildItem -LiteralPath (Join-Path $Dist 'data') -Filter 'publicacion.*.json' | Remove-Item -Force
New-Item -ItemType File -Path (Join-Path $Dist '.nojekyll') -Force | Out-Null

$Ficheros = Get-ChildItem -LiteralPath $Dist -Recurse -File
$Vacios = $Ficheros | Where-Object { $_.Length -eq 0 -and $_.Name -ne '.nojekyll' }
if ($Vacios) { throw "Hay ficheros vacíos en la compilación: $($Vacios.Name -join ', ')" }
$Personal = $env:USERPROFILE, $env:USERPROFILE.Replace('\', '\\'), $env:USERPROFILE.Replace('\', '/')
$Privados = $Ficheros | Where-Object Extension -in '.js', '.json', '.html', '.geojson' |
    Select-String -SimpleMatch -List -Pattern $Personal
if ($Privados) { throw "Hay rutas personales en: $($Privados.Filename -join ', ')" }

# El commit se hace en una copia aparte de gh-pages: la carpeta de trabajo no se toca.
Invoke-Nativo git @('-C', $Raiz, 'fetch', '--quiet', 'origin', 'gh-pages')
$Copia = Join-Path ([IO.Path]::GetTempPath()) "p3-web-$([guid]::NewGuid().ToString('N').Substring(0, 8))"
Invoke-Nativo git @('-C', $Raiz, 'worktree', 'add', '--quiet', '--detach', $Copia, 'origin/gh-pages')
try {
    Get-ChildItem -LiteralPath $Copia -Force | Where-Object Name -ne '.git' | Remove-Item -Recurse -Force
    Get-ChildItem -LiteralPath $Dist -Force | Copy-Item -Destination $Copia -Recurse -Force
    Invoke-Nativo git @('-C', $Copia, '-c', 'core.autocrlf=false', 'add', '--all')
    git -C $Copia diff --cached --quiet
    if ($LASTEXITCODE -eq 0) {
        Write-Host 'La rama gh-pages ya tiene esta misma web: no hay nada que subir.'
    }
    else {
        Invoke-Nativo git @('-C', $Copia, 'diff', '--cached', '--shortstat')
        if ($Subir) {
            $Origen = git -C $Raiz rev-parse --short HEAD
            Invoke-Nativo git @('-C', $Copia, 'commit', '--quiet', '-m', "Publica la web: datos $Version, main $Origen")
            Invoke-Nativo git @('-C', $Copia, 'push', 'origin', 'HEAD:gh-pages')
            Write-Host 'Subido. GitHub tarda unos minutos en servirlo; después ejecuta este script con -Comprobar.'
        }
        else {
            Write-Host 'Preparado y comprobado. No se ha subido nada: repite con -Subir para publicarlo.'
        }
    }
}
finally {
    git -C $Raiz worktree remove --force $Copia
}
