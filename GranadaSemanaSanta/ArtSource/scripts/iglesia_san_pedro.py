"""
IGLESIA DE SAN PEDRO Y SAN PABLO — modelo 3D.

    blender --background --python ArtSource/scripts/iglesia_san_pedro.py -- [--quick]

Se levanta sobre la HUELLA REAL del edificio, tomada de OpenStreetMap y
guardada en Assets/Resources/granada_map.json. El origen del modelo es el
centroide de esa huella a nivel de calle, asi que en Unity se coloca en su
posicion geografica exacta.

La puerta mide 3,60 x 4,35 m, que es lo que el juego usa para la salida: el
palio mide 4,54 m de pie y solo pasa con la cuadrilla de rodillas.
"""
import bpy, sys, os, math, json
from mathutils import Vector

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "scripts", "lib"))
PROY = os.path.dirname(RAIZ)

import gbuild as B
import gmat as M
import gmat3 as M3
import garq as A
import gbake
import gexport
import grender

QUICK = "--quick" in sys.argv
VER = "--ver" in sys.argv      # solo vistas previas

ANCHO_PUERTA = 3.60
ALTO_PUERTA  = 4.35
ALTO_MURO    = 14.0
GROSOR_MURO  = 1.05
ALTO_ZOCALO  = 0.85


def mats():
    return {
        "cristal": M3.liso("CristalV", (.018, .024, .035), .08), "ventana_luz": M3.liso("CristalLuz", (.80, .52, .24), .3, 0, (.62, .33, .10)),
        "piedra":    M.piedra("PiedraIglesia", color=(0.76, 0.71, 0.59)),
        "enfoscado": M.enfoscado("EnfoscadoIglesia", color=(0.82, 0.78, 0.69)),
        "teja":      M.teja(),
        "madera":    M.madera("MaderaPuerta", color=(0.16, 0.09, 0.05)),
        "hierro":    M.hierro(),
        "oro":       M.pan_de_oro(),
        "vidrio":    M.vidrio(),
        "suelo":     M.piedra("SueloNave", color=(0.52, 0.49, 0.44)),
    }


# ----------------------------------------------------------------- datos reales

def cargar_huella():
    ruta = os.path.join(PROY, "Assets", "Resources", "granada_map.json")
    datos = json.load(open(ruta))
    land = next(l for l in datos["landmarks"] if l["id"] == "san_pedro")
    poly = [(p[0], p[1]) for p in land["points"]]
    # OSM cierra el anillo repitiendo el primer punto
    if len(poly) > 2 and abs(poly[0][0] - poly[-1][0]) < 1e-6 and abs(poly[0][1] - poly[-1][1]) < 1e-6:
        poly = poly[:-1]
    puerta = datos["pois"]["SP_DOOR"]
    cx = sum(p[0] for p in poly) / len(poly)
    cy = sum(p[1] for p in poly) / len(poly)
    local = [(p[0] - cx, p[1] - cy) for p in poly]
    antes = len(local)
    local = A.simplificar(local, tol=1.3)
    print(f"[IGLESIA] planta simplificada de {antes} a {len(local)} lados "
          f"(los tramos de centimetros de OSM impiden operar con fiabilidad)")
    puerta_local = (puerta[0] - cx, puerta[1] - cy)
    return local, puerta_local, (cx, cy)


def borde_de_la_puerta(poly, puerta, minimo=5.0):
    """
    Elige el lado donde va la portada: el mas cercano a la puerta real de entre
    los que miden lo suficiente. Buscar solo el mas cercano no vale, porque en
    la huella real el mas cercano puede medir setenta centimetros.
    """
    mejor, mejor_d = -1, 1e9
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        if math.dist(a, b) < minimo:
            continue
        p = _cercano(puerta, a, b)
        d = math.dist(p, puerta)
        if d < mejor_d:
            mejor_d, mejor = d, i
    if mejor < 0:      # ningun lado llega al minimo: se coge el mas largo
        mejor = max(range(len(poly)),
                    key=lambda i: math.dist(poly[i], poly[(i + 1) % len(poly)]))
    a, b = poly[mejor], poly[(mejor + 1) % len(poly)]
    largo = math.dist(a, b)
    dx, dy = (b[0] - a[0]) / largo, (b[1] - a[1]) / largo
    centro = _cercano(puerta, a, b)
    t = (centro[0] - a[0]) * dx + (centro[1] - a[1]) * dy
    t = max(ANCHO_PUERTA * 0.9, min(largo - ANCHO_PUERTA * 0.9, t))
    centro = (a[0] + dx * t, a[1] + dy * t)
    # normal saliente
    nx, ny = dy, -dx
    cx = sum(p[0] for p in poly) / len(poly)
    cy = sum(p[1] for p in poly) / len(poly)
    if (centro[0] - cx) * nx + (centro[1] - cy) * ny < 0:
        nx, ny = -nx, -ny
    return mejor, centro, (nx, ny), (dx, dy), largo


def _cercano(p, a, b):
    abx, aby = b[0] - a[0], b[1] - a[1]
    l2 = abx * abx + aby * aby
    if l2 < 1e-9:
        return a
    t = max(0.0, min(1.0, ((p[0] - a[0]) * abx + (p[1] - a[1]) * aby) / l2))
    return (a[0] + abx * t, a[1] + aby * t)


# ----------------------------------------------------------------- cuerpo

def muros(mt, poly):
    """Caja muraria hueca: exterior, interior vaciado, zocalo y cornisa."""
    partes = []
    interior_poly = A.offset_poligono(poly, -GROSOR_MURO)
    exterior = A.muro_anillo(poly, interior_poly, 0.0, ALTO_MURO, "Muros")
    B.asignar_material(exterior, mt["enfoscado"])
    partes.append(exterior)

    # suelo de la nave
    suelo = A.prisma(A.offset_poligono(poly, -GROSOR_MURO + 0.04), -0.30, 0.02,
                     "SueloNave", tapa=True, suelo=True)
    B.asignar_material(suelo, mt["suelo"])
    partes.append(suelo)

    # zocalo de piedra
    zoc = A.moldura_poligono(poly, [(0.0, 0.0), (0.10, 0.0), (0.10, ALTO_ZOCALO),
                                    (0.05, ALTO_ZOCALO + 0.10), (0.0, ALTO_ZOCALO + 0.12),
                                    (0.0, 0.0)],      # cerrado: se corta con una booleana
                             0.0, "Zocalo")
    B.asignar_material(zoc, mt["piedra"])
    partes.append(zoc)

    # imposta a media altura
    imp = A.moldura_poligono(poly, [(0.0, 0.0), (0.11, 0.02), (0.13, 0.09),
                                    (0.08, 0.15), (0.0, 0.17)],
                             ALTO_MURO * 0.52, "Imposta")
    B.asignar_material(imp, mt["piedra"])
    partes.append(imp)

    # cornisa de remate
    cor = A.moldura_poligono(poly, [(0.0, 0.0), (0.16, 0.05), (0.30, 0.16),
                                    (0.34, 0.30), (0.20, 0.40), (0.0, 0.44)],
                             ALTO_MURO - 0.52, "Cornisa")
    B.asignar_material(cor, mt["piedra"])
    partes.append(cor)
    return partes, exterior


def abrir_ventanas(mt, muro, poly, borde_puerta, centro_puerta=None, libre=6.5):
    """Abre huecos de verdad en los muros y los viste con recercado y reja."""
    extras = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        largo = math.dist(a, b)
        if largo < 5.0:
            continue
        dx, dy = (b[0] - a[0]) / largo, (b[1] - a[1]) / largo
        nx, ny = dy, -dx
        cx = sum(p[0] for p in poly) / n
        cy = sum(p[1] for p in poly) / n
        mx, my = (a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5
        if (mx - cx) * nx + (my - cy) * ny < 0:
            nx, ny = -nx, -ny
        rot = math.atan2(ny, nx) - math.pi * 0.5

        cuantas = max(1, int(largo / 6.0))
        for k in range(cuantas):
            t = (k + 0.5) / cuantas * largo
            px, py = a[0] + dx * t, a[1] + dy * t
            # en la fachada de la portada se deja libre el pano de la entrada
            if i == borde_puerta and centro_puerta is not None and \
               math.dist((px, py), centro_puerta) < libre:
                continue
            for nivel, (ancho, alto, z, arco) in enumerate(
                    ((1.15, 2.10, 2.60, False), (1.30, 2.40, 8.60, True))):
                if arco:
                    h = A.hueco_arco(ancho, alto, GROSOR_MURO * 3.0, f"HV_{i}_{k}_{nivel}")
                else:
                    h = A.hueco_rect(ancho, alto, GROSOR_MURO * 3.0, f"HV_{i}_{k}_{nivel}")
                    h.location = (0, 0, alto * 0.5)
                    bpy.ops.object.transform_apply(location=True)
                h.rotation_euler = (0, 0, rot)
                h.location = (px, py, z)
                B.aplicar_en(h)
                B.recortar(muro, h)

                vent = A.ventana(ancho, alto, GROSOR_MURO, f"V_{i}_{k}_{nivel}",
                                 arco=arco, reja=(nivel == 0), mt=mt, encendida=(nivel == 1 and k % 2 == 0))
                grupo = B.unir(vent, f"Ventana_{i}_{k}_{nivel}")
                # la pieza mira a -Y con el muro centrado en y=0; la huella es la cara exterior
                grupo.rotation_euler = (0, 0, rot + math.pi)
                grupo.location = (px - nx * GROSOR_MURO * 0.5, py - ny * GROSOR_MURO * 0.5, z)
                B.aplicar_en(grupo)
                extras.append(grupo)
    return extras


def abrir_puerta(mt, muro, centro, normal, direccion, zocalo=None):
    """Abre el hueco de la portada y la viste."""
    rot = math.atan2(normal[1], normal[0]) - math.pi * 0.5
    h = A.hueco_rect(ANCHO_PUERTA, ALTO_PUERTA, GROSOR_MURO * 3.2, "HuecoPuerta")
    h.location = (0, 0, ALTO_PUERTA * 0.5)
    bpy.ops.object.transform_apply(location=True)
    h.rotation_euler = (0, 0, rot)
    h.location = (centro[0], centro[1], 0.0)
    B.aplicar_en(h)
    if zocalo is not None:      # el zocalo corria por delante del hueco
        z = B.clonar(h, tuple(h.location), tuple(h.rotation_euler)); B.recortar(zocalo, z)
    B.recortar(muro, h)

    piezas = A.portada(ANCHO_PUERTA, ALTO_PUERTA, GROSOR_MURO, "Portada", mt)
    grupo = B.unir(piezas, "Portada")
    grupo.rotation_euler = (0, 0, rot + math.pi)
    grupo.location = (centro[0] - normal[0] * GROSOR_MURO * 0.5,
                      centro[1] - normal[1] * GROSOR_MURO * 0.5, 0.0)
    B.aplicar_en(grupo)

    # sin gradas: los dias de salida se cubren con una rampa a ras de calle
    return [grupo]


def torre(mt, poly, centro_puerta, normal, direccion=None, largo_lado=0.0):
    """Torre campanario con cuerpo de campanas y chapitel de teja."""
    partes = []
    cx = sum(p[0] for p in poly) / len(poly)
    cy = sum(p[1] for p in poly) / len(poly)
    # junto a la fachada, desplazada a un lado
    # Al extremo de la fachada, no en el centro: ahi una torre parece que
    # brota del tejado en vez de rematar el edificio.
    lado = direccion if direccion else (-normal[1], normal[0])
    desplaz = max(9.0, largo_lado * 0.5 - 4.2)
    tx = centro_puerta[0] + lado[0] * desplaz - normal[0] * 0.6
    ty = centro_puerta[1] + lado[1] * desplaz - normal[1] * 0.6
    lado_t = 6.4
    alto_t = 25.0
    rot = math.atan2(normal[1], normal[0]) - math.pi * 0.5

    base = [(-lado_t * 0.5, -lado_t * 0.5), (lado_t * 0.5, -lado_t * 0.5),
            (lado_t * 0.5, lado_t * 0.5), (-lado_t * 0.5, lado_t * 0.5)]
    cuerpo = A.prisma(base, 0.0, alto_t, "Torre", tapa=True, suelo=True)
    B.asignar_material(cuerpo, mt["enfoscado"])

    # cuerpo de campanas: un hueco de medio punto por cara
    for k in range(4):
        a = k * math.pi * 0.5
        h = A.hueco_arco(2.3, 3.4, lado_t * 1.6, f"Campana_{k}")
        h.rotation_euler = (0, 0, a)
        h.location = (0, 0, alto_t - 5.4)
        B.aplicar_en(h)
        B.recortar(cuerpo, h)
    partes.append(cuerpo)

    for z, perfil in ((alto_t * 0.46, [(0.0, 0.0), (0.12, 0.04), (0.14, 0.12), (0.0, 0.16)]),
                      (alto_t - 6.2, [(0.0, 0.0), (0.16, 0.05), (0.22, 0.14), (0.0, 0.20)]),
                      (alto_t - 0.85, [(0.0, 0.0), (0.22, 0.08), (0.40, 0.26),
                                       (0.44, 0.44), (0.24, 0.58), (0.0, 0.62)])):
        m = A.moldura_poligono(base, perfil, z, f"TorreMoldura_{z:.0f}")
        B.asignar_material(m, mt["piedra"])
        partes.append(m)

    chapitel = A.tejado(base, alto_t + 0.30, 4.6, alero=0.35, name="Chapitel")
    B.asignar_material(chapitel, mt["teja"])
    partes.append(chapitel)

    # cruz de remate
    for sc, nm in (((0.09, 0.09, 1.25), "CruzTorreV"), ((0.62, 0.09, 0.09), "CruzTorreH")):
        bpy.ops.mesh.primitive_cube_add(size=1)
        c = bpy.context.active_object
        c.name = nm
        c.scale = sc
        c.location = (0, 0, alto_t + 5.4 + (0.0 if "V" in nm else 0.30))
        bpy.ops.object.transform_apply(scale=True, location=True)
        B.asignar_material(c, mt["hierro"])
        partes.append(c)

    grupo = B.unir(partes, "TorreCampanario")
    grupo.rotation_euler = (0, 0, rot)
    grupo.location = (tx, ty, 0.0)
    B.aplicar_en(grupo)
    return [grupo]


def sillares(mt, poly):
    """
    Cadenas de sillares en las esquinas: piedra vista alternada sobre el
    revoco. Es el recurso que mas identifica una fachada granadina de epoca.
    """
    piezas = []
    n = len(poly)
    for i in range(n):
        prev, cur, nxt = poly[(i - 1) % n], poly[i], poly[(i + 1) % n]
        d0 = A._norm((cur[0] - prev[0], cur[1] - prev[1]))
        d1 = A._norm((nxt[0] - cur[0], nxt[1] - cur[1]))
        if not d0 or not d1:
            continue
        # solo en esquinas marcadas
        if d0[0] * d1[0] + d0[1] * d1[1] > 0.80:
            continue
        for k in range(14):
            z = ALTO_ZOCALO + 0.25 + k * 0.92
            if z > ALTO_MURO - 1.0:
                break
            ancho = 0.95 if k % 2 == 0 else 0.62
            for (dx, dy) in (d0, d1):
                bpy.ops.mesh.primitive_cube_add(size=1)
                sil = bpy.context.active_object
                sil.name = f"Sillar_{i}_{k}"
                sil.scale = (ancho, 0.07, 0.56)
                sil.rotation_euler = (0, 0, math.atan2(dy, dx))
                # casi a haces con el revoco: un sillar que sobresale ocho
                # centimetros parece un diente pegado a la esquina.
                sil.location = (cur[0] - dx * ancho * 0.5 + dy * 0.012,
                                cur[1] - dy * ancho * 0.5 - dx * 0.012, z)
                bpy.ops.object.select_all(action='DESELECT')
                sil.select_set(True)
                bpy.context.view_layer.objects.active = sil
                bpy.ops.object.transform_apply(scale=True, rotation=True, location=True)
                B.bisel(sil, 0.012, 1)
                B.asignar_material(sil, mt["piedra"])
                piezas.append(sil)
    return piezas


# ----------------------------------------------------------------- montaje

def main():
    B.limpiar_escena()
    mt = mats()
    poly, puerta, centro_mapa = cargar_huella()
    idx, centro_puerta, normal, direccion, largo = borde_de_la_puerta(poly, puerta)
    print(f"[IGLESIA] huella real de {len(poly)} lados, "
          f"centroide en el mapa = ({centro_mapa[0]:.1f}, {centro_mapa[1]:.1f}) m")
    print(f"[IGLESIA] puerta en el lado {idx} (de {largo:.1f} m), "
          f"centro local = ({centro_puerta[0]:.2f}, {centro_puerta[1]:.2f})")

    partes, muro = muros(mt, poly)
    partes += abrir_ventanas(mt, muro, poly, idx, centro_puerta)
    partes += abrir_puerta(mt, muro, centro_puerta, normal, direccion,
                           next(o for o in partes if o.name.startswith("Zocalo")))

    partes += sillares(mt, poly)

    cub = A.tejado(poly, ALTO_MURO - 0.10, 3.2, alero=0.62, name="Cubierta")
    B.asignar_material(cub, mt["teja"])
    partes.append(cub)

    partes += torre(mt, poly, centro_puerta, normal, direccion, largo)

    iglesia = B.unir(partes, "IglesiaSanPedro")
    B.orientar(iglesia)
    info = gexport.informe(iglesia)
    alto = max((iglesia.matrix_world @ Vector(c)).z for c in iglesia.bound_box)
    print(f"[IGLESIA] {info['triangulos']} triangulos, {info['vertices']} vertices, "
          f"altura {alto:.1f} m")

    if not VER:
        size = 512 if QUICK else 2048
        gbake.desplegar(iglesia, margen=0.003, angulo=66)
        rutas = gbake.hornear(iglesia, "IglesiaSanPedro",
                              os.path.join(PROY, "Assets", "Resources", "Art", "Textures"),
                              size=size, ao_samples=6 if QUICK else 32)
        for k, v in rutas.items():
            print(f"[TEX] {k}: {os.path.basename(v)}")

        # Datos de colocacion para Unity: donde va el edificio y donde esta su puerta
        colocacion = {
            "modelo": "IglesiaSanPedro.fbx",
            "centro_mapa_xz": [round(centro_mapa[0], 3), round(centro_mapa[1], 3)],
            "puerta_local_xz": [round(centro_puerta[0], 3), round(centro_puerta[1], 3)],
            "puerta_normal_xz": [round(normal[0], 4), round(normal[1], 4)],
            "puerta_ancho": ANCHO_PUERTA,
            "puerta_alto": ALTO_PUERTA,
            "alto_muro": ALTO_MURO,
        }
        destino = os.path.join(PROY, "Assets", "Resources", "Art", "Models", "IglesiaSanPedro.placement.json")
        json.dump(colocacion, open(destino, "w"), indent=1)
        print("[IGLESIA] colocacion ->", os.path.basename(destino))

        gexport.guardar_blend(os.path.join(RAIZ, "blend", "iglesia_san_pedro.blend"))
        gexport.exportar_fbx(gexport.con_lod(iglesia, "IglesiaSanPedro"), os.path.join(PROY, "Assets", "Resources", "Art", "Models",
                                                     "IglesiaSanPedro.fbx"))
    # La camara se coloca mirando a la portada, que es lo que hay que juzgar.
    ang_portada = math.degrees(math.atan2(normal[0], -normal[1]))
    grender.preview([iglesia], os.path.join(RAIZ, "previews", "iglesia_portada.png"),
                    angulo=ang_portada + 24, elevacion=11, size=(1000, 820),
                    samples=10 if QUICK else 36)
    bpy.ops.mesh.primitive_cube_add(size=5, location=(centro_puerta[0], centro_puerta[1], 2.9))
    cerca = bpy.context.active_object; cerca.hide_render = True
    grender.preview([cerca], os.path.join(RAIZ, "previews", "iglesia_puerta_cerca.png"),
                    angulo=ang_portada + 20, elevacion=4, size=(800, 820), samples=36)
    grender.preview([iglesia], os.path.join(RAIZ, "previews", "iglesia_noche.png"),
                    angulo=ang_portada + 8, elevacion=6, size=(1000, 820),
                    samples=10 if QUICK else 44, nocturno=True)
    print("[OK] iglesia terminada")


main()
