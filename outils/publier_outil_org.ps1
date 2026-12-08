# Publie la version actuelle de l'outil de collecte (app_collecte, dernier commit) sur le site
# de l'organisation : https://monia-waci.github.io (dépôt monia-waci/monia-waci.github.io).
# Les envois sont signés « MONIA » : aucun nom de personne dans l'historique de ce dépôt.
# L'ancien site (dépôt personnel) n'est pas touché : il reste en marche pour les personnes qui l'utilisent déjà.
# Usage (PowerShell) :  powershell -ExecutionPolicy Bypass -File outils\publier_outil_org.ps1

$ErrorActionPreference = 'Stop'
$racine  = Split-Path -Parent $PSScriptRoot
$source  = Join-Path $racine 'app_collecte'
$miroir  = Join-Path $racine 'publication_org'
$distant = 'https://github.com/monia-waci/monia-waci.github.io.git'

if (-not (Test-Path (Join-Path $miroir '.git'))) {
    New-Item -ItemType Directory -Force $miroir | Out-Null
    git -C $miroir init -q -b main
    git -C $miroir remote add origin $distant
}
git -C $miroir config user.name 'MONIA'
git -C $miroir config user.email 'monia@noreply.invalid'

# On remplace le contenu par celui du dernier commit de app_collecte (fichiers suivis seulement).
Get-ChildItem -Force $miroir | Where-Object { $_.Name -ne '.git' } | Remove-Item -Recurse -Force
$archive = Join-Path $env:TEMP 'monia_app_collecte.zip'
git -C $source archive --format=zip -o $archive HEAD
Expand-Archive -Path $archive -DestinationPath $miroir -Force
Remove-Item $archive

$version = (Select-String -Path (Join-Path $miroir 'app.js') -Pattern "VERSION = '([0-9.]+)'").Matches[0].Groups[1].Value
git -C $miroir add -A
if (git -C $miroir status --porcelain) {
    git -C $miroir commit -q -m "Outil de collecte MONIA, version $version"
    git -C $miroir push -q -u origin main
    Write-Host "Publié : version $version sur https://monia-waci.github.io"
} else {
    Write-Host "Rien de nouveau à publier (version $version)."
}
