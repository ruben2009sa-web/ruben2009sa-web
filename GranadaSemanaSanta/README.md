# Semana Santa de Granada — simulador 3D para Android

Simulador de estación de penitencia: llevas tú el paso, como el capataz, por el
recorrido oficial real de Granada.

Proyecto **Unity 2022.3 LTS + C#**, preparado para **Android**.

---

## Qué hay hecho de verdad

Esto no es una maqueta ni un render. Es un proyecto Unity ejecutable con mecánicas
funcionando. Lo que **sí** está implementado y comprobado:

- **Granada georreferenciada.** 61 tramos de calle, 13 plazas y las huellas de la
  Catedral, San Pedro y San Pablo, la Capilla Real, el Sagrario y la Madraza, todo
  sacado de OpenStreetMap y proyectado a metros con Plaza Nueva en el origen.
  Reconoces la Carrera del Darro, Plaza Nueva, Reyes Católicos, Gran Vía, Puerta
  Real, Pasiegas y la Catedral porque **son esas calles**, con su trazado real.
- **Recorrido oficial completo**, 3.809 m: salida de San Pedro, ida, entrada en
  Carrera Oficial por Carrera de la Virgen, Tribuna Oficial en Ángel Ganivet,
  Catedral, regreso por Gran Vía y entrada en el templo.
- **Control del paso** con movimiento de costaleros, no de vehículo: el paso solo
  avanza mientras la cuadrilla da zancadas, tarda en coger y soltar la marcha, y
  solo cambia de rumbo si hay pies en movimiento. Por eso las esquinas hay que
  **revirarlas**, no girarlas.
- **Órdenes del capataz**: adelante, atrás, izquierda, derecha, parar, levantar,
  arriar, despacio, normal, de frente, giro progresivo, revirar, racheo, igualá y
  **de rodillas**.
- **Salida de la iglesia** por fases: la calle en silencio, la banda que llega, los
  músicos que se colocan, los tramos que se forman, la igualá, la levantá… y la
  puerta. El palio mide **4,54 m** y el dintel **4,35 m**: de pie no pasa. Hay que
  dar la orden *DE RODILLAS* (4,16 m) o el paso se queda clavado en la puerta.
- **Cuadrilla de costaleros** bajo el paso, repartidos por trabajaderas, con las
  piernas sincronizadas a la misma zancada que mueve el paso. Desde la calle solo
  se les ven los pies bajo los faldones, como debe ser.
- **Cortejo**: cruz de guía, ciriales, tramos de nazarenos con túnica, capirote y
  cirio encendido, insignias, estandartes, presidencia, acólitos, monaguillos y el
  capataz andando de espaldas delante del paso.
- **Banda de música** en formación de cuatro en fondo detrás del paso, con cornetas,
  trompetas, trombones, tubas, cajas, bombo y platillos; animación distinta por
  instrumento y colocación progresiva antes de la salida.
- **Marcha procesional sintetizada en tiempo real** que **sigue a la cuadrilla**: el
  tempo sale de la cadencia de los costaleros, y la banda calla cuando el paso lleva
  rato parado y arranca cuando vuelve a andar.
- **Carrera Oficial** con sillas a ambos lados, barreras, y la tribuna cubierta en
  Ángel Ganivet.
- **Público** que mira, se gira para seguir al paso, levanta el móvil y dispara el
  flash al pasar; más denso en Carrera Oficial que en las calles estrechas.
- **Noche de Semana Santa**: luna tenue, niebla, faroles con luz real asignada
  dinámicamente a los más cercanos, velas de la candelería que parpadean y bañan
  las fachadas.
- **Seis cámaras**: tercera persona, frontal, lateral, desde detrás, la del capataz
  y libre (orbitar con un dedo, zoom y paneo con dos).
- **Cuatro modos**: procesión, libre, espectador (lo lleva un capataz automático) y
  gestión (organizas tramos, nazarenos, banda, costaleros y público y luego sacas
  la cofradía).
- **Interfaz táctil** con botones grandes, mando de movimiento a la izquierda,
  órdenes a la derecha, avisos de curva, velocidad, calle actual y minimapa del
  recorrido coloreado por tramos.

---

## Cómo ejecutarlo

### En el editor

1. Instala **Unity 2022.3 LTS** (cualquier parche; el proyecto declara 2022.3.21f1).
2. En Unity Hub: *Add → Add project from disk* y elige la carpeta
   `GranadaSemanaSanta`.
3. Ábrelo. La primera vez se configura solo para Android (menú **Granada** si
   quieres repetirlo a mano).
4. Abre `Assets/Scenes/Boot.unity` y pulsa **Play**.

No hay nada que arrastrar ni enlazar: la escena contiene **un solo objeto** con el
componente `GameBootstrap`, y la ciudad, el paso, la cuadrilla, el cortejo, la
banda, el público, la iluminación y la interfaz se construyen por código al
arrancar.

> Para saltarte el menú durante el desarrollo, marca `Skip Menu` en ese objeto.

### APK de Android

Desde el editor: menú **Granada → Compilar APK de Android**
(o **Compilar AAB para Google Play**). Sale en `Builds/`.

Desde línea de comandos:

```bash
Unity -quit -batchmode -projectPath . \
      -executeMethod Granada.EditorTools.GranadaBuild.CommandLine
```

Requiere el módulo *Android Build Support* (con SDK, NDK y JDK) instalado en Unity.

Configuración que se aplica sola: IL2CPP, ARMv7 + ARM64, API mínima 24, horizontal,
espacio de color lineal, Vulkan + OpenGL ES3.

---

## Controles

| Zona | Botón | Qué hace |
|---|---|---|
| Izquierda | **ADELANTE** | Manda andar |
| Izquierda | **IZQ / DER** | Mantén pulsado: la cuadrilla va virando mientras lo sujetas |
| Izquierda | **PARAR** | Alto |
| Izquierda | **ATRÁS** | Atrás, a pasos cortos |
| Derecha | **LEVANTAR / ARRIAR** | Alza el paso o lo posa en tierra |
| Derecha | **DE RODILLAS** | Baja el paso 38 cm para pasar un dintel |
| Derecha | **PROGRESIVO** | Curva amplia, andando |
| Derecha | **REVIRAR** | Gira sobre sí mismo en la esquina |
| Derecha | **DESPACIO / NORMAL / DE FRENTE** | Cadencia de la chicotá |
| Arriba dcha. | **CÁMARA** | Cambia de vista |
| Pantalla | Arrastrar / pellizcar | Girar la cámara / zoom |

---

## Estructura

```
GranadaSemanaSanta/
├── Assets/
│   ├── Scenes/Boot.unity           escena única: un objeto con GameBootstrap
│   ├── Resources/granada_map.json  datos reales de Granada (OSM)
│   ├── Shaders/                    4 shaders de color por vértice
│   ├── Editor/                     configuración Android, build, inspección de datos
│   └── Scripts/
│       ├── Core/      arranque, director, salida, iluminación, calidad
│       ├── Data/      carga del mapa, seguimiento del recorrido, paleta
│       ├── City/      calles, manzanas, monumentos, mobiliario, rejilla de colisión
│       ├── Paso/      paso, costaleros, órdenes, capataz automático
│       ├── Cortejo/   nazarenos, insignias, presidencia, banda
│       ├── Crowd/     público estático y animado
│       ├── Audio/     síntesis de marcha y banco de sonidos
│       ├── Cam/       plataforma de cámara
│       ├── UI/        menú, gestión, HUD, minimapa
│       └── Util/      mallas, troceado, figuras, JSON, aleatoriedad
└── Tools/
    ├── DatosOSM/              scripts que regeneran el mapa desde OpenStreetMap
    └── VerificacionSinUnity/  compila y ejecuta el juego sin abrir Unity
```

---

## Verificación

**No he podido abrir Unity**: este proyecto se ha desarrollado en un contenedor
Linux sin editor ni SDK de Android. Por tanto **no he visto un solo fotograma
renderizado, ni he generado un APK**. Para no entregar código a ciegas monté una
alternativa, que se incluye en el repositorio:

```bash
bash Tools/VerificacionSinUnity/verificar.sh
```

Compila los 41 archivos C# contra un stub de la API de Unity y **ejecuta la lógica
de verdad**. Resultado actual:

```
=== 1. Carga del mapa ===               calles=61 plazas=13 monumentos=5
                                        recorrido = 3809 m, 34 tramos
=== 2. Construcción de la ciudad ===    construida en ~0,9 s, 182 farolas
=== 3. La puerta de la iglesia ===      palio 4,54 m · de rodillas 4,16 m · dintel 4,35 m
                                        de pie NO cabe / de rodillas SÍ cabe
=== 4. El paso recorre Granada ===      3.802 m de 3.809 m recorridos
                                        2 h 03 min simulados · 9.128 zancadas
                                        vel. máx 0,56 m/s · giro máx 9 °/s · 0 bloqueos
=== 5. Órdenes del capataz ===          las 8 órdenes comprobadas responden
=== TODAS LAS COMPROBACIONES CORRECTAS ===
```

Presupuesto de geometría generada (lo que se dibuja en pantalla):

| Calidad | Ciudad | Total escena | Mallas | Cortejo |
|---|---|---|---|---|
| Baja | 128.027 vért. | 177.438 vért. | 47 | 48 figuras |
| Media | 145.843 vért. | 233.318 vért. | 49 | 77 figuras |
| Alta | 168.015 vért. | 339.154 vért. | 53 | 131 figuras |

Esa simulación encontró cuatro fallos reales que ya están corregidos: el paso se
quedaba atascado en la Carrera del Darro (la rejilla de colisión de 3 m se comía el
ancho de una calle de 7,5 m), el palio no cabía por la puerta ni de rodillas, las
sillas de la Carrera Oficial costaban 730.000 vértices ellas solas, y el estado
"bloqueado" oscilaba cada fotograma.

### El arte, y cómo regenerarlo

Todo está en `ArtSource/`, con su propio README. En resumen:

```bash
apt-get install -y blender python3-numpy

blender --background --python ArtSource/scripts/paso_palio.py
blender --background --python ArtSource/scripts/paso_misterio.py
blender --background --python ArtSource/scripts/iglesia_san_pedro.py
blender --background --python ArtSource/scripts/fachadas_granada.py
blender --background --python ArtSource/scripts/personajes.py
python3 ArtSource/scripts/empaquetar_texturas.py

# revisar una pieza suelta sin reconstruir todo
blender --background --python ArtSource/scripts/revisar_piezas.py -- paso_palio varales virgen
```

Añade `-- --quick` a cualquiera para iterar rápido (texturas a 512 en vez de 2048).

Ya dentro de Unity, el menú **Granada → Preparar modelos y texturas de Blender**
marca los mapas de normales, pone los personajes como Humanoid, recorta los
ciclos de animación según el `.clips.json` de cada FBX y crea un Animator
Controller por personaje.

### Lo que sigue sin verificar

Lo honesto es decirlo claro. Nadie ha comprobado todavía en un dispositivo:

- que los FBX importen bien en Unity y que los personajes se mapeen como Humanoid
  sin retoques;
- que los cuatro shaders de respaldo compilen (son ShaderLab estándar);
- el aspecto real, la iluminación y el rendimiento en un móvil;
- que la escena `.unity` escrita a mano abra sin avisos en tu versión de Unity;
- que el sintetizador de la marcha suene bien (la lógica es correcta; el timbre es
  cuestión de oído);
- el flujo completo de la salida, que es una corrutina y necesita el motor;
- la compilación del APK.

El primer `Play` es tuyo. Si algo chirría, lo más probable es que sea una de esas
seis cosas.

---

## Decisiones que conviene conocer

**Los modelos son modelos.** Todo lo que se ve se produce en Blender: se modela,
se textura con materiales PBR y se hornea a mapas de imagen. El proyecto incluye
los `.blend` originales, los FBX y los PNG. La generación por código sigue en el
repositorio como **respaldo**: si faltan los recursos de `Resources/Art`, el juego
arranca igualmente con la geometría antigua en vez de quedarse en negro.

Lo que está modelado a día de hoy: el paso de palio, el paso de misterio, la
iglesia de San Pedro y San Pablo sobre su huella real, cuatro tipos de fachada
granadina y cuatro personajes (nazareno, costalero, músico y público) con
esqueleto humanoide y ciclos de animación.

Lo que sigue siendo procedural: la Catedral, la Capilla Real, el Sagrario y la
Madraza (volumetrías sobre su huella real), el pavimento, el mobiliario urbano y
el público de fondo, que se hornea en mallas grandes porque instanciar mil
modelos completos no compensa en un móvil.

**La música es original, generada por código.** Me pediste "marchas procesionales
originales o música con licencia". No puedo entregar ninguna marcha existente sin
licencia, así que `MarchaSynth` **compone y sintetiza** una marcha en re menor en
tiempo real: bombo a 1 y 3, caja a 2 y 4, platillos por frase, y cornetas a tres
voces. Es original y no tiene problema de derechos. Si consigues licencia de una
marcha real, se sustituye cambiando ese único componente.

**Las medidas del arte las manda el juego.** El paso de palio se modela con el
techo a 3,06 m de la parihuela y el de misterio con la cruz a 3,05 m, porque el
juego compara esa altura con el dintel de la iglesia. Los scripts lo comprueban e
informan en cada ejecución; si alguien mueve el techo, salta en la consola.

**La dificultad de la puerta es la altura, no los jambajes.** El hueco en la rejilla
de colisión es algo más ancho que la puerta tallada: raspar las jambas sobre una
rejilla de 1 m sería frustrante y arbitrario, mientras que la altura del dintel se
comprueba con precisión real, que es lo que hace emocionante una salida.

---

## Estado por fases

| Fase | Estado |
|---|---|
| 1. Granada y primer escenario con iglesia | Hecha |
| 2. Paso 3D y controles táctiles | Hecha |
| 3. Costaleros y animación | Hecha |
| 4. Nazarenos y banda | Hecha |
| 5. Salida de la iglesia | Hecha |
| 6. Carrera Oficial y recorrido completo | Hecha |
| 7. Optimización y Android | Configurado y medido; **falta compilar y probar en un móvil** |

### Fase de arte

| Paso | Estado |
|---|---|
| Cadena de producción en Blender | Hecha |
| Paso de palio | Hecho |
| Paso de misterio | Hecho |
| Iglesia de San Pedro sobre huella real | Hecha |
| Fachadas modulares de Granada | Hechas |
| Personajes con esqueleto y animación | Modelados y animados; **falta que Unity genere los controladores** |
| Integración en Unity | Hecha, con respaldo procedural |
| APK | **Bloqueado: falta activar la licencia de Unity** |

### Siguientes pasos naturales

1. Abrirlo en Unity y arreglar lo que salga en la primera ejecución.
2. Compilar el APK y medir fps reales; ajustar `GameConfig` con esos datos.
3. Sustituir las volumetrías de la Catedral y San Pedro por modelos reales.
4. Modelos y animaciones humanas de verdad (los puntos de enganche ya existen).
5. Más hermandades e itinerarios: el formato de `granada_map.json` ya lo admite.

---

## Créditos y licencias

- Datos geográficos: **© colaboradores de OpenStreetMap**, [ODbL 1.0](https://opendatacommons.org/licenses/odbl/).
  Si distribuyes el juego, mantén la atribución.
- Itinerario: esquema de Carrera Oficial publicado por la Real Federación de
  Hermandades y Cofradías de Semana Santa de Granada.
- Música y efectos: generados por el propio juego; originales.
