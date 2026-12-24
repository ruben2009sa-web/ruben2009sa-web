@echo off
title Semana Santa de Granada - instalar y compilar APK
set "GSS_BAT=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$t=[IO.File]::ReadAllText($env:GSS_BAT); Invoke-Expression $t.Substring($t.LastIndexOf('#INICIO'+'-PS#'))"
echo.
pause
exit /b
#INICIO-PS#
# Instala Unity 6000.0.64f1 con Android en C:\GranadaSS, descarga el proyecto y compila la
# APK. Se puede volver a ejecutar: salta lo que ya este hecho. Todo se baja de los
# servidores oficiales de Unity, Google y Adoptium, y se comprueba antes de usarlo.
$ErrorActionPreference = 'Stop'
$Raiz   = if ($env:GSS_RAIZ) { $env:GSS_RAIZ } else { 'C:\GranadaSS' }
$Desc   = Join-Path $Raiz 'descargas'
$Unity  = Join-Path $Raiz 'Unity'
$Proy   = Join-Path $Raiz 'Proyecto'
$Editor = Join-Path $Unity 'Editor'
$Exe    = Join-Path $Editor 'Unity.exe'
$Andr   = [IO.Path]::Combine($Editor, 'Data', 'PlaybackEngines', 'AndroidPlayer')
$Sdk    = Join-Path $Andr 'SDK'
$U      = 'https://download.unity3d.com/download_unity/5360b7cd7953'
$G      = 'https://dl.google.com/android/repository'

function Paso($t) { Write-Host ''; Write-Host "== $t" -ForegroundColor Cyan }

function Bajar($url, $nombre, $algoritmo, $suma) {
    $f = Join-Path $Desc $nombre
    $ok = "$f.ok"
    if ((Test-Path $f) -and (Test-Path $ok)) { return $f }
    Write-Host "Descargando $nombre ..."
    & curl.exe -L --fail --retry 5 --retry-delay 3 -C - -o $f $url
    $codigo = $LASTEXITCODE
    if ($suma) {
        if (-not (Test-Path $f) -or (Get-FileHash $f -Algorithm $algoritmo).Hash -ne $suma) {
            Remove-Item $f -Force -ErrorAction SilentlyContinue
            throw "La descarga de $nombre ha fallado o esta danada. Vuelve a ejecutar este archivo."
        }
    } else {
        # 22/33/36: el archivo ya estaba entero y el servidor no tiene nada que reanudar
        if ($codigo -notin 0, 22, 33, 36) { throw "No se ha podido descargar $nombre (curl $codigo)." }
        $s = Get-AuthenticodeSignature $f
        if ($s.Status -ne 'Valid' -or $s.SignerCertificate.Subject -notmatch 'Unity') {
            Remove-Item $f -Force -ErrorAction SilentlyContinue
            throw "La firma de $nombre no es valida: se ha descartado. Vuelve a ejecutar este archivo."
        }
    }
    Set-Content $ok 'ok'
    return $f
}

# Descomprime un zip que trae una sola carpeta y la deja con el nombre pedido.
function Sacar($zip, $destino) {
    if (Test-Path $destino) { return }
    Write-Host "Descomprimiendo $(Split-Path $zip -Leaf) ..."
    $tmp = Join-Path $Raiz ('tmp_' + [Guid]::NewGuid().ToString('N').Substring(0, 6))
    New-Item -ItemType Directory -Force $tmp, (Split-Path $destino) | Out-Null
    & tar.exe -xf $zip -C $tmp
    if ($LASTEXITCODE -ne 0) { throw "No se ha podido descomprimir $zip" }
    $dentro = @(Get-ChildItem $tmp -Directory)
    if ($dentro.Count -ne 1) { throw "Contenido inesperado en $zip" }
    Move-Item $dentro[0].FullName $destino
    Remove-Item $tmp -Recurse -Force
}

function Instalar($instalador, $argumentos) {
    $p = Start-Process -FilePath $instalador -ArgumentList $argumentos -Wait -PassThru
    if ($p.ExitCode -ne 0) { throw "El instalador $(Split-Path $instalador -Leaf) ha terminado con el codigo $($p.ExitCode)." }
}

try {
    Write-Host 'Semana Santa de Granada - instalar Unity y compilar la APK' -ForegroundColor Yellow
    Write-Host "Carpeta de trabajo: $Raiz"
    Write-Host 'Descarga unos 6 GB. Puede tardar bastante; no cierres esta ventana.'
    Write-Host 'Al continuar aceptas las condiciones de Unity y del SDK de Android.'
    if (-not $env:GSS_RAIZ) {
        if (-not [Environment]::Is64BitOperatingSystem) { throw 'Hace falta Windows de 64 bits.' }
        if (-not (Test-Path $Exe) -and (Get-PSDrive C).Free -lt 30GB) { throw 'Hacen falta 30 GB libres en el disco C.' }
        Read-Host 'Pulsa INTRO para empezar (o cierra la ventana)' | Out-Null
    }
    New-Item -ItemType Directory -Force $Raiz, $Desc | Out-Null

    Paso '1 de 6. Editor de Unity (Windows pedira permiso)'
    if (-not (Test-Path $Exe)) {
        $f = Bajar "$U/Windows64EditorInstaller/UnitySetup64-6000.0.64f1.exe" 'UnitySetup64.exe'
        Write-Host 'Instalando en silencio, varios minutos ...'
        Instalar $f "/S /D=$Unity"
        if (-not (Test-Path $Exe)) { throw 'Unity no se ha instalado. Acepta el permiso que pide Windows y repite.' }
    }

    Paso '2 de 6. Modulo de Android (Windows pedira permiso)'
    $dll = Join-Path $Andr 'UnityEditor.Android.Extensions.dll'
    if (-not (Test-Path $dll)) {
        $f = Bajar "$U/TargetSupportInstaller/UnitySetup-Android-Support-for-Editor-6000.0.64f1.exe" 'UnityAndroid.exe' 'MD5' 'cadfad4ab2c23ce2f9339765a13df425'
        Instalar $f "/S /D=$Unity"
        if (-not (Test-Path $dll)) { Instalar $f "/S /D=$Andr" }
        if (-not (Test-Path $dll)) { throw 'El modulo de Android no se ha instalado.' }
    }

    Paso '3 de 6. JDK, SDK y NDK de Android'
    Sacar (Bajar 'https://github.com/adoptium/temurin17-binaries/releases/download/jdk-17.0.9%2B9.1/OpenJDK17U-jdk_x64_windows_hotspot_17.0.9_9.zip' 'jdk.zip' 'SHA256' 'd1b2bb5a074ba33a0cf4e84aa558f7a563b827f999a71c8e47bdb0dd02af6b9c') (Join-Path $Andr 'OpenJDK')
    Sacar (Bajar "$G/android-ndk-r27c-windows.zip" 'ndk.zip' 'SHA1' 'ac5f7762764b1f15341094e148ad4f847d050c38') (Join-Path $Andr 'NDK')
    Sacar (Bajar "$G/commandlinetools-win-12266719_latest.zip" 'cmdline.zip' 'SHA1' '32787c10f55911fd109848906b1275723e79f659') ([IO.Path]::Combine($Sdk, 'cmdline-tools', '16.0'))
    Sacar (Bajar "$G/platform-tools_r37.0.4-win.zip" 'platform-tools.zip' 'SHA1' '1f41bf0a29e264e62226a9800c7e5b7c0f2b39e8') (Join-Path $Sdk 'platform-tools')
    Sacar (Bajar "$G/build-tools_r36_windows.zip" 'bt36.zip' 'SHA1' 'f16ccffd34de8790dede813a6c7d8e2c11a27b50') ([IO.Path]::Combine($Sdk, 'build-tools', '36.0.0'))
    Sacar (Bajar "$G/build-tools_r34-windows.zip" 'bt34.zip' 'SHA1' '62cfde1b6fcc3ad12a4d2ba1b537e752768bfd47') ([IO.Path]::Combine($Sdk, 'build-tools', '34.0.0'))
    Sacar (Bajar "$G/platform-36_r02.zip" 'p36.zip' 'SHA1' '2c1a80dd4d9f7d0e6dd336ec603d9b5c55a6f576') ([IO.Path]::Combine($Sdk, 'platforms', 'android-36'))
    Sacar (Bajar "$G/platform-34-ext7_r03.zip" 'p34.zip' 'SHA1' '1f2e9478d6a7601425ceaa553311dc43191f103d') ([IO.Path]::Combine($Sdk, 'platforms', 'android-34'))

    Paso '4 de 6. Proyecto'
    $zip = Join-Path $Desc 'proyecto.zip'
    & curl.exe -L --fail --retry 5 -o $zip 'https://codeload.github.com/ruben2009sa-web/ruben2009sa-web/zip/refs/heads/ccr-f81585db-fxpki9'
    if ($LASTEXITCODE -ne 0) { throw 'No se ha podido descargar el proyecto de GitHub.' }
    $nuevo = Join-Path $Raiz 'proyecto_nuevo'
    if (Test-Path $nuevo) { Remove-Item $nuevo -Recurse -Force }
    Sacar $zip $nuevo
    New-Item -ItemType Directory -Force $Proy | Out-Null
    # Se copia encima, sin borrar: asi se conserva lo que Unity ya haya importado.
    foreach ($c in 'Assets', 'Packages', 'ProjectSettings') {
        Copy-Item ([IO.Path]::Combine($nuevo, 'GranadaSemanaSanta', $c)) $Proy -Recurse -Force
    }
    Remove-Item $nuevo -Recurse -Force

    Paso '5 de 6. Licencia gratuita de Unity'
    $hub = Join-Path $env:ProgramFiles 'Unity Hub\Unity Hub.exe'
    $hayHub = (Test-Path $hub) -or [bool](Get-AppxPackage *Unity*Hub* -ErrorAction SilentlyContinue)
    if (-not $hayHub) {
        Start-Process -FilePath (Bajar 'https://public-cdn.cloud.unity3d.com/hub/prod/UnityHubSetup-x64.exe' 'UnityHubSetup.exe')
        Write-Host 'Se ha abierto el instalador de Unity Hub. Completalo.'
    }

    $apk = [IO.Path]::Combine($Proy, 'Builds', 'SemanaSantaGranada.apk')
    $log = Join-Path $Raiz 'compilacion.log'
    $avisar = -not $hayHub
    while ($true) {
        if ($avisar) {
            Write-Host ''
            Write-Host 'Este paso solo puedes hacerlo tu:' -ForegroundColor Yellow
            Write-Host '  1. Abre Unity Hub e inicia sesion (o crea una cuenta gratuita).'
            Write-Host '  2. En Preferencias > Licencias comprueba que aparece "Personal"; si no, anadela.'
            Read-Host '  3. Vuelve aqui y pulsa INTRO' | Out-Null
        }
        Paso '6 de 6. Compilando la APK (la primera vez puede tardar mas de media hora)'
        if (Test-Path $apk) { Remove-Item $apk -Force }
        if (Test-Path $log) { Remove-Item $log -Force }
        $a = "-quit -batchmode -projectPath `"$Proy`" -buildTarget Android -executeMethod Granada.EditorTools.GranadaBuild.CommandLine -logFile `"$log`""
        $p = Start-Process -FilePath $Exe -ArgumentList $a -PassThru
        $null = $p.Handle
        $t0 = Get-Date
        while (-not $p.WaitForExit(20000)) { Write-Host ("  trabajando ... {0:N0} min" -f ((Get-Date) - $t0).TotalMinutes) }
        if ((Test-Path $log) -and (Select-String -Path $log -Pattern 'No valid Unity Editor license' -Quiet)) {
            Write-Host 'Unity todavia no encuentra la licencia.' -ForegroundColor Yellow
            $avisar = $true
            continue
        }
        break
    }

    if ($p.ExitCode -eq 0 -and (Test-Path $apk)) {
        Write-Host ''
        Write-Host "APK CREADA: $apk" -ForegroundColor Green
        Write-Host 'Pasala al movil y abrela para instalarla (Android pedira permiso para apps desconocidas).'
        if (-not $env:GSS_RAIZ) { Start-Process explorer.exe "/select,`"$apk`"" }
    } else {
        Write-Host ''
        Write-Host "La compilacion ha fallado (codigo $($p.ExitCode)). Errores encontrados:" -ForegroundColor Red
        if (Test-Path $log) {
            Select-String -Path $log -Pattern 'error CS\d+', 'Shader error', 'BuildFailedException', '\[Granada\].*fallado', 'FAILURE:', 'What went wrong', '^Error' |
                Select-Object -ExpandProperty Line -Unique | Select-Object -First 25 | ForEach-Object { Write-Host "  $_" }
        }
        Write-Host "Copia estas lineas en el chat, o adjunta el archivo $log" -ForegroundColor Yellow
    }
} catch {
    Write-Host ''
    Write-Host "SE HA PARADO: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host 'Puedes volver a ejecutar este archivo: seguira por donde iba.' -ForegroundColor Yellow
}
