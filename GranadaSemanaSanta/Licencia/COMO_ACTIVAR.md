# Activar Unity para poder compilar el APK

Unity esta instalado en este contenedor (`/opt/unity`, version **6000.0.64f1 LTS**)
con el modulo de Android completo: player, OpenJDK 17, NDK r23b y SDK con
build-tools 34 y plataforma android-34.

Lo unico que falta es la **licencia**, y ese paso solo puedes darlo tu, porque va
ligado a tu cuenta de Unity. No necesito tus credenciales en ningun momento.

## Pasos

1. Descarga el archivo **`Unity_v6000.0.64f1.alf`** que esta en esta carpeta.
2. Entra en **https://license.unity3d.com/manual** e inicia sesion con tu cuenta
   de Unity (la gratuita *Personal* sirve).
3. Sube el `.alf`. Elige **Unity Personal Edition** y, cuando pregunte, la opcion
   de uso no comercial / menos de 100.000 $ de ingresos.
4. Te devolvera un archivo **`.ulf`** (se llamara algo como
   `Unity_v6000.x.ulf`). Guardalo.
5. Pasamelo y lo activo aqui con:

   ```
   /opt/unity/Editor/Unity -quit -batchmode -nographics \
       -manualLicenseFile Unity_v6000.x.ulf -logFile /dev/stdout
   ```

A partir de ahi puedo abrir el proyecto, importar los modelos, generar los
prefabs y compilar el APK sin molestarte mas.

## Si prefieres no hacerlo

Tambien vale: me lo dices y te entrego el proyecto completo con todo integrado
para que lo compiles tu desde el editor con **Granada -> Compilar APK de Android**.
Es un clic.
