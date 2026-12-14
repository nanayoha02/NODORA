# Instala NODORA como una aplicación más de Windows (sin permisos de administrador):
#  - copia dist\NODORA a %LOCALAPPDATA%\Programs\NODORA
#  - crea accesos directos en el Escritorio y en el menú Inicio
#  - la registra en «Aplicaciones instaladas» para poder desinstalarla desde Windows
$ErrorActionPreference = 'Stop'
$app   = 'NODORA'
$ver   = '1.0'
$src   = Join-Path $PSScriptRoot 'dist\NODORA'
$dest  = Join-Path $env:LOCALAPPDATA 'Programs\NODORA'
$exe   = Join-Path $dest 'NODORA.exe'

if (-not (Test-Path (Join-Path $src 'NODORA.exe'))) {
    Write-Host 'No encuentro dist\NODORA\NODORA.exe. Primero ejecuta .\build_exe.bat' -ForegroundColor Red
    exit 1
}

Get-Process -Name NODORA -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Milliseconds 500
if (Test-Path $dest) { Remove-Item -LiteralPath $dest -Recurse -Force }
New-Item -ItemType Directory -Force -Path $dest | Out-Null
Copy-Item -Path (Join-Path $src '*') -Destination $dest -Recurse -Force

# desinstalador
$un = Join-Path $dest 'desinstalar.ps1'
@'
$ErrorActionPreference = 'SilentlyContinue'
Get-Process -Name NODORA | Stop-Process -Force
$dest  = Split-Path -Parent $MyInvocation.MyCommand.Path
$desk  = Join-Path ([Environment]::GetFolderPath('Desktop')) 'NODORA.lnk'
$menu  = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\NODORA.lnk'
Remove-Item -LiteralPath $desk, $menu -Force
Remove-Item -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\NODORA' -Recurse -Force
Start-Process cmd -ArgumentList "/c timeout /t 2 >nul & rmdir /s /q `"$dest`"" -WindowStyle Hidden
Write-Host 'NODORA se desinstaló. Tus datos (configuración e historial) siguen en %APPDATA%\NODORA.'
'@ | Set-Content -LiteralPath $un -Encoding UTF8

# accesos directos
$sh = New-Object -ComObject WScript.Shell
foreach ($lnk in @(
        (Join-Path ([Environment]::GetFolderPath('Desktop')) 'NODORA.lnk'),
        (Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\NODORA.lnk'))) {
    $s = $sh.CreateShortcut($lnk)
    $s.TargetPath = $exe
    $s.WorkingDirectory = $dest
    $s.IconLocation = $exe
    $s.Description = 'NODORA · Remote System Management'
    $s.Save()
}

# «Aplicaciones instaladas»
$k = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\NODORA'
New-Item -Path $k -Force | Out-Null
Set-ItemProperty $k DisplayName 'NODORA · Remote System Management'
Set-ItemProperty $k DisplayVersion $ver
Set-ItemProperty $k Publisher 'NODORA'
Set-ItemProperty $k InstallLocation $dest
Set-ItemProperty $k DisplayIcon $exe
Set-ItemProperty $k UninstallString "powershell -NoProfile -ExecutionPolicy Bypass -File `"$un`""
Set-ItemProperty $k NoModify 1 -Type DWord
Set-ItemProperty $k NoRepair 1 -Type DWord

Write-Host "Listo: $app instalada en $dest" -ForegroundColor Green
Write-Host 'Búscala en el menú Inicio o usa el acceso directo del Escritorio.'
