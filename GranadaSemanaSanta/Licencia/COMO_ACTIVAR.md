# Compilar el APK: que falta y como hacerlo

> **En Windows, lo más corto:** descarga `INSTALAR_Y_COMPILAR.bat` (en la raíz del proyecto) y
> ábrelo con doble clic. Instala Unity 6000.0.64f1, el módulo de Android, JDK 17, SDK y NDK r27c
> en `C:\GranadaSS`, descarga el proyecto y compila la APK. Solo tienes que iniciar sesión en
> Unity Hub cuando lo pida. Ensayado con los instaladores y Unity simulados, no en un Windows real.

El APK **no existe todavia**. Unity no abre un proyecto ni compila sin una licencia
activada, y la licencia va ligada a una cuenta personal.

> **Correccion.** Una version anterior de este documento decia que subieras un archivo
> `.alf` a license.unity3d.com para recibir un `.ulf`. Eso **no sirve** para la licencia
> gratuita: Unity retiro la activacion manual de Unity Personal. Ese archivo se ha borrado.

## Camino recomendado: compilarlo en tu ordenador

1. Instala **Unity Hub** (https://unity.com/download) e inicia sesion. La licencia
   *Personal* es gratuita y se activa desde el propio Hub.
2. En *Installs*, instala **Unity 6000.0.64f1** con el modulo **Android Build Support**,
   marcando tambien *OpenJDK* y *Android SDK & NDK Tools*.
3. *Add project from disk* y elige la carpeta `GranadaSemanaSanta`.
4. Menu **Granada > Compilar APK de Android**. Prepara modelos, texturas y materiales
   y deja el APK en `Builds/`.

Si algo falla, el mensaje de la ventana *Console* es lo que hace falta para arreglarlo.

## Con una licencia de pago

Pro y Enterprise llevan numero de serie y si se pueden activar sin Hub. No escribas el
numero de serie ni la contrasena en el chat ni en el repositorio.
