# Datos reales de Granada

`Assets/Resources/granada_map.json` **no está dibujado a mano**: sale de OpenStreetMap.

## Qué contiene

| Campo | Origen |
|---|---|
| `streets` | Ejes reales de 61 tramos de calle del centro (Nominatim, geometría `polygon_geojson`) |
| `plazas` | Polígonos reales de Plaza Nueva, Santa Ana, Pasiegas, Puerta Real, Bibataubín, Campillo, Mariana Pineda, Isabel la Católica, Romanilla, Trinidad, Carmen, Fuente de las Batallas |
| `landmarks` | Huellas reales de la Catedral, San Pedro y San Pablo, Capilla Real, Sagrario y Madraza |
| `river` | Cauce del Darro |
| `route` | Itinerario oficial, cosido sobre esa geometría real (ver abajo) |
| `pois` | Puntos clave: puerta de la iglesia, puerta de la Catedral, palco de horas, tribuna… |

Las coordenadas están proyectadas a **metros locales con Plaza Nueva en el origen**
(X este, Z norte), que es justo lo que Unity necesita: 1 unidad = 1 metro.

## El itinerario

Se corresponde con el de una cofradía que sale de **San Pedro y San Pablo**
(Carrera del Darro) y cuyo esquema es el publicado por la Real Federación de
Hermandades y Cofradías de Granada:

```
Salida San Pedro → Carrera del Darro → Plaza de Santa Ana → Plaza Nueva →
Reyes Católicos → Puerta Real → Fuente de las Batallas → Acera del Darro →
Carrera de la Virgen (palco de horas, INICIO CARRERA OFICIAL) → Bibataubín →
Campillo → Mariana Pineda → Ángel Ganivet (TRIBUNA OFICIAL) → Puerta Real →
Mesones → Marqués de Gerona → Plaza de las Pasiegas → CATEDRAL (fin Carrera Oficial) →
Cárcel Baja → Gran Vía de Colón → Plaza Isabel la Católica → Reyes Católicos →
Plaza Nueva → Plaza de Santa Ana → Carrera del Darro → entrada en el templo
```

Longitud total: **3.809 m**.

Cada tramo del recorrido se construye tomando los puntos reales de esa calle en
OSM, promediando las calzadas paralelas (Carrera de la Virgen y Gran Vía son
bulevares con dos calzadas) y ordenándolos a lo largo del eje del tramo.

### Dónde se interpola

Nominatim no devuelve el eje completo de todas las calles. Donde faltaba, el
recorrido se interpola en línea recta entre dos puntos reales. Son tramos rectos
o cruces de plaza, así que el trazado sigue siendo fiel, pero conviene saberlo:

| Tramo | Metros interpolados |
|---|---|
| Acera del Darro (Puerta Real → Carrera de la Virgen) | 288 + 95 |
| Fuente de las Batallas | 168 |
| Gran Vía de Colón (dos huecos) | 113 + 111 |
| Reyes Católicos (cruce de Isabel la Católica) | 98 |
| Plaza de Santa Ana (cruce de plaza) | 95 |

## Regenerar los datos

Los scripts se ejecutan en orden desde esta carpeta y necesitan acceso de red a
`nominatim.openstreetmap.org`:

```bash
python3 01_descargar_centro.py        # callejero del centro histórico
python3 02_descargar_faltantes.py     # reintenta lo que tumbó el límite de tasa
python3 03_descargar_calles_largas.py # tramos sueltos de las calles largas
python3 04_proyectar.py               # lat/lon -> metros locales
python3 05_construir_recorrido.py     # cose el itinerario y escribe granada_map.json
```

El resultado hay que copiarlo a `Assets/Resources/granada_map.json`.

> Se intentó usar la API Overpass (que daría también las huellas reales de todos
> los edificios); el proxy de red del entorno de desarrollo la rechazó, así que
> las manzanas que no son monumentos se generan procedimentalmente ajustadas a
> los ejes reales de las calles.

## Licencia de los datos

Los datos geográficos son **© colaboradores de OpenStreetMap**, bajo
[ODbL 1.0](https://opendatacommons.org/licenses/odbl/). Si distribuyes el juego
tienes que mantener esa atribución visible.

## Comprobación visual

![Recorrido sobre el callejero real](recorrido.png)

Plano cenital de los datos ya procesados. Gris: callejero real. Ocre: la Catedral
y San Pedro sobre su huella real. Verde: salida y entrada. Amarillo: ida.
Rojo: Carrera Oficial. Azul: regreso. Los puntos blancos son los anclajes del
itinerario (puerta de la iglesia, Plaza Nueva, Puerta Real, palco de horas,
tribuna, puerta de la Catedral…).
