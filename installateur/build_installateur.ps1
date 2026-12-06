# Construit installateur\build\app (Python embarqué + roue + dépendances), le vérifie,
# puis compile installateur\Output\sentiment-app-<version>-setup.exe avec Inno Setup.
# Usage, depuis la racine du dépôt, environnement d'entraînement activé :
#   powershell -ExecutionPolicy Bypass -File installateur\build_installateur.ps1 [-Roue dist\x.whl] [-PythonVersion 3.11.9] [-SansCompilation]
param(
    [string]$Roue,
    [string]$PythonVersion,
    [switch]$SansCompilation
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'   # Invoke-WebRequest est très lent avec la barre de progression
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$ici    = $PSScriptRoot
$racine = Split-Path $ici
$build  = Join-Path $ici 'build'
$app    = Join-Path $build 'app'
$pyDir  = Join-Path $app 'python'
$site   = Join-Path $pyDir 'Lib\site-packages'

function Etape($m) { Write-Host "`n== $m" -ForegroundColor Cyan }
function Ok($m)    { Write-Host "OK  $m" -ForegroundColor Green }
function Echec($m) { Write-Host "ECHEC $m" -ForegroundColor Red; exit 1 }

# ---------------------------------------------------------------- 1. Vérifications
Etape 'Verifications'
if (-not $Roue) {
    $Roue = Get-ChildItem (Join-Path $racine 'dist\*.whl') -ErrorAction SilentlyContinue |
            Sort-Object LastWriteTime -Descending | Select-Object -First 1 -ExpandProperty FullName
}
if (-not $Roue -or -not (Test-Path $Roue)) { Echec 'aucune roue dans dist\ : lancez d''abord  python -m build' }
$Roue    = (Resolve-Path $Roue).Path
$version = ((Split-Path $Roue -Leaf) -split '-')[1]
Ok "roue : $(Split-Path $Roue -Leaf)  (version $version)"

if (-not (Get-Command python -ErrorAction SilentlyContinue)) { Echec 'python introuvable : activez l''environnement (.venv\Scripts\Activate.ps1)' }
if (-not $PythonVersion) { $PythonVersion = (& python -c "import platform; print(platform.python_version())").Trim() }
$maj, $min = ($PythonVersion -split '\.')[0, 1]
$court = "$maj$min"                          # 3.13.9 -> 313
Ok "python : $PythonVersion  ($((Get-Command python).Source))"

$iscc = $null
if (-not $SansCompilation) {
    $iscc = @(
        (Get-Command iscc -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source),
        "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
    ) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
    if (-not $iscc) { Echec 'Inno Setup introuvable : winget install JRSoftware.InnoSetup' }
    Ok "Inno Setup : $iscc"
}

# ---------------------------------------------------------------- 2. Python embarqué
Etape "Python embarque $PythonVersion"
if (Test-Path $build) { Remove-Item $build -Recurse -Force }
New-Item -ItemType Directory -Force $pyDir | Out-Null
$zip = Join-Path $env:TEMP "python-$PythonVersion-embed-amd64.zip"
$url = "https://www.python.org/ftp/python/$PythonVersion/python-$PythonVersion-embed-amd64.zip"
if (-not (Test-Path $zip)) {
    try { Invoke-WebRequest $url -OutFile $zip -UseBasicParsing }
    catch { Remove-Item $zip -ErrorAction SilentlyContinue; Echec "telechargement impossible : $url  (essayez -PythonVersion 3.11.9)" }
}
Expand-Archive $zip $pyDir -Force
$pth = Join-Path $pyDir "python$court._pth"
if (-not (Test-Path $pth)) { Echec "python$court._pth absent du paquet embarque" }
# Liste exacte des dossiers d'import : le Python embarqué ignore PYTHONPATH et tout autre Python.
Set-Content $pth -Value @("python$court.zip", '.', 'Lib\site-packages') -Encoding Ascii
Ok "python$court._pth : python$court.zip ; . ; Lib\site-packages"

# ---------------------------------------------------------------- 3. Installation
Etape 'Installation de la roue et des dependances (versions de l''entrainement)'
$contraintes = Join-Path $build 'contraintes.txt'
& python -m pip freeze --exclude-editable | Where-Object { $_ -match '^[A-Za-z0-9_.\-]+==' } |
    Set-Content $contraintes -Encoding Ascii
& python -m pip install $Roue --target $site --platform win_amd64 --python-version "$maj.$min" `
    --implementation cp --only-binary=:all: --constraint $contraintes `
    --no-warn-script-location --disable-pip-version-check --quiet
if ($LASTEXITCODE -ne 0) { Echec 'pip install (voir le message ci-dessus)' }
# pip crée bin\sentiment.exe qui pointe vers le Python de CETTE machine : on le remplace par sentiment.cmd.
Remove-Item (Join-Path $site 'bin') -Recurse -Force -ErrorAction SilentlyContinue

$gele = @{}
Get-Content $contraintes | ForEach-Object { $n, $v = $_ -split '==', 2; $gele[($n -replace '[-_.]+', '_').ToLower()] = $v }
foreach ($d in Get-ChildItem $site -Filter *.dist-info -Directory) {
    $n, $v = $d.Name -replace '\.dist-info$', '' -split '-', 2
    Write-Host "  + $n-$v"
    $cle = ($n -replace '[-_.]+', '_').ToLower()
    if ($gele.ContainsKey($cle) -and $gele[$cle] -ne $v) { Echec "versions incoherentes avec le modele : $n $v installe, $($gele[$cle]) a l'entrainement" }
}
Copy-Item (Join-Path $ici 'sentiment.cmd'), (Join-Path $ici 'LISEZMOI.txt') $app

# ---------------------------------------------------------------- 4. Vérification
Etape 'Verification de build\app (comme chez le client)'
$cmd = Join-Path $app 'sentiment.cmd'
Push-Location $env:TEMP                      # loin des sources : seul le Python embarqué peut répondre
try {
    $out = (& $cmd --version | Out-String).Trim()
    if ($out -ne "sentiment $version") { Echec "--version a rendu : $out" }
    Ok "sentiment --version -> $out"

    $out = (& $cmd 'Livraison rapide, très satisfait' | Out-String).Trim()
    if ($LASTEXITCODE -ne 0 -or $out -notmatch '^positive \(confiance') { Echec "avis positif : $out" }
    Ok "avis positif -> $out"

    $out = (& $cmd --json 'Colis abîmé, service client injoignable' | Out-String).Trim()
    if ($LASTEXITCODE -ne 0 -or ($out | ConvertFrom-Json).label -ne 'negative') { Echec "avis negatif JSON : $out" }
    Ok "avis negatif --json -> $out"

    $ErrorActionPreference = 'Continue'      # en PS 5.1, rediriger le stderr d'un exe lève une erreur sous 'Stop'
    & $cmd ' ' 2>$null | Out-Null
    $ErrorActionPreference = 'Stop'
    if ($LASTEXITCODE -ne 2) { Echec "texte vide : code $LASTEXITCODE au lieu de 2" }
    Ok 'texte vide -> code de retour 2'
} finally { Pop-Location }
$taille = (Get-ChildItem $app -Recurse -File | Measure-Object Length -Sum).Sum / 1MB
Ok ("build\app : {0:N0} Mo" -f $taille)

# ---------------------------------------------------------------- 5. Compilation
if ($SansCompilation) { Ok 'compilation ignoree (-SansCompilation)'; exit 0 }
Etape 'Compilation Inno Setup'
& $iscc /Q "/DAppVersion=$version" (Join-Path $ici 'sentiment.iss')
if ($LASTEXITCODE -ne 0) { Echec 'Inno Setup (voir le message ci-dessus)' }
$exe = Join-Path $ici "Output\sentiment-app-$version-setup.exe"
Ok "Installateur : $exe  ($([math]::Round((Get-Item $exe).Length / 1MB)) Mo)"
Ok "SHA256 : $((Get-FileHash $exe -Algorithm SHA256).Hash)"
