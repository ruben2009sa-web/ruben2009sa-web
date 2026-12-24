# ArtSource — produccion de modelos y texturas

Aqui vive el origen de todo lo que se ve en el juego. Nada de esto se genera en
tiempo de ejecucion: se modela, se textura y se hornea aqui, y a Unity llegan
FBX y PNG.

## Herramienta

**Blender 4.0 guiado por Python (`bpy`)**, en modo headless. Se instala con:

```bash
apt-get install -y blender python3-numpy    # numpy hace falta para exportar FBX
```

No se usa como un generador de cubos: se trabaja con perfiles torneados
(modificador Screw), molduras extruidas a lo largo de un recorrido, calados
hechos con booleanas reales, biseles, subdivision y desplazamiento para los
pliegues de la tela.

## Estructura

```
ArtSource/
├── scripts/
│   ├── lib/
│   │   ├── gfigura.py   figuras por secciones: UV y pesos calculados, cabezas, manos
│   │   ├── gmat3.py     materiales a escala real (tejidos, piel, oro tallado, bordado)
│   │   ├── gmat.py      materiales de arquitectura (piedra, teja, madera, enfoscado)
│   │   ├── gbuild.py    torneado, molduras, calados, biseles, pliegues, normales
│   │   ├── gpaso.py     piezas comunes a los dos pasos
│   │   ├── garq.py      muros, ventanas, portadas, tejados
│   │   ├── gbake.py     horneado a mapas de imagen
│   │   ├── gexport.py   FBX, niveles de detalle y .blend original
│   │   └── grender.py   vistas previas
│   ├── paso_palio.py · paso_misterio.py · iglesia_san_pedro.py
│   ├── fachadas_granada.py · personajes.py
│   ├── dibujar_relieves.py     dibujos de bordado y talla
│   ├── empaquetar_texturas.py  metalicidad + suavizado en un mapa
│   ├── revisar_piezas.py       renderiza piezas sueltas
│   ├── revisar_caras.py        pinta de rojo lo que Unity no dibujaria
│   └── revisar_puerta.py       rayos por la puerta de la iglesia
├── texturas/            dibujos de relieve y mapas sin empaquetar
├── blend/               archivos .blend originales y editables
└── previews/            vistas previas renderizadas
```

## Como se producen las texturas

Los materiales se construyen como procedurales (vetas de la madera, pelo del
terciopelo, rayado del bruñido del pan de oro, hilo del bordado) y despues se
**hornean a mapas de imagen**. A Unity no llega ni un nodo procedural.

Para cada modelo se hornean cinco mapas, y uno de emision si tiene llamas o ventanas
encendidas. (Con `-- --ver` los scripts solo renderizan, sin hornear.)

| Mapa | Como se obtiene |
|---|---|
| Albedo | se sustituye el shader por una emision alimentada por el Base Color |
| Roughness | igual, con la rugosidad |
| Metallic | igual, con la metalicidad |
| Normal | horneado de normales en espacio tangente, incluye el relieve del material |
| AO | oclusion ambiental con Cycles |

Un modelo entero cae en **un unico atlas**: se asigna la misma imagen de destino
a todos sus materiales, se hornea una vez y el objeto queda con una sola textura
por canal. Eso significa **una sola llamada de dibujado por paso** en el movil.

## Ejecutar

```bash
blender --background --python ArtSource/scripts/paso_palio.py            # calidad completa (2048)
blender --background --python ArtSource/scripts/paso_palio.py -- --quick # rapido (512), para iterar

# revisar una pieza concreta
blender --background --python ArtSource/scripts/revisar_piezas.py -- paso_palio varales virgen
```

## Medidas: no son decorativas

El paso se modela con el origen en la **cara inferior de la parihuela** y Z
arriba. El juego apoya el paso sobre los costaleros a 1,48 m y compara la altura
del palio con el dintel de la iglesia (4,35 m), asi que el techo tiene que
quedar **exactamente a 3,06 m** del origen. El script lo comprueba e informa en
cada ejecucion.

Al exportar en FBX con `-Z forward / Y up`, el **-Y de Blender** se convierte en
el **+Z de Unity**, que es hacia donde mira el paso. Por eso el llamador y la
candeleria van en -Y, y la Virgen y los candelabros de cola en +Y.
