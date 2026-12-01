"""
PASO DE PALIO — modelo 3D.

Ejecutar:
    blender --background --python ArtSource/scripts/paso_palio.py -- [--quick]

Medidas en metros, con el origen en la CARA INFERIOR DE LA PARIHUELA y Z arriba.
Esto no es decorativo: el juego coloca el paso sobre los costaleros a 1,48 m y
comprueba la altura del palio contra el dintel de la iglesia (4,35 m), asi que
el techo tiene que quedar exactamente a 3,06 m del origen.
"""
import bpy, sys, os, math
from mathutils import Vector

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # ArtSource
sys.path.insert(0, os.path.join(RAIZ, "scripts", "lib"))
PROY = os.path.dirname(RAIZ)                                          # GranadaSemanaSanta

import gbuild as B
import gmat as M
import gbake
import gexport
import grender

QUICK = "--quick" in sys.argv

# ----------------------------------------------------------------- medidas
# IMPORTANTE: el FRENTE del paso es -Y en Blender (donde va el llamador).
# Al exportar en FBX con -Z forward / Y up, Blender -Y pasa a ser el +Z de
# Unity, que es hacia donde mira el paso. Candeleria delante, Virgen detras.
ANCHO        = 2.45     # X, de costero a costero
LARGO        = 3.70     # Y, de delante a atras
Z_PARIHUELA  = 0.12     # espesor del tablero
Z_RESP_TOP   = 0.46     # alto de los respiraderos
Z_TECHO      = 3.06     # cara superior del techo de palio  <-- lo mide el juego
Z_TECHO_BAJO = 2.98
Z_FALDON     = -1.22    # hasta donde cae el faldon (0,26 m del suelo al cargar)

HW, HL = ANCHO * 0.5, LARGO * 0.5


def mats():
    return {
        "oro":        M.pan_de_oro(),
        "plata":      M.plata(),
        "terciopelo": M.terciopelo(color=(0.24, 0.03, 0.06)),
        "bordado":    M.bordado(fondo=(0.20, 0.02, 0.05)),
        "madera":     M.madera(),
        "cera":       M.cera(),
        "flor":       M.flor(),
        "hoja":       M.hoja(),
        "piel":       M.piel(),
        "saya":       M.bordado("Saya", fondo=(0.62, 0.58, 0.48)),
    }


# ----------------------------------------------------------------- partes

def parihuela(mt):
    partes = []
    # tablero
    bpy.ops.mesh.primitive_cube_add(size=1)
    tabla = bpy.context.active_object
    tabla.name = "Parihuela"
    tabla.scale = (ANCHO - 0.10, LARGO - 0.10, Z_PARIHUELA)
    tabla.location = (0, 0, Z_PARIHUELA * 0.5)
    bpy.ops.object.transform_apply(scale=True, location=True)
    B.bisel(tabla, 0.008, 2)
    B.asignar_material(tabla, mt["madera"])
    partes.append(tabla)

    # trabajaderas: las que cargan los costaleros
    for i in range(6):
        y = -HL + 0.42 + i * ((LARGO - 0.84) / 5.0)
        bpy.ops.mesh.primitive_cube_add(size=1)
        t = bpy.context.active_object
        t.name = f"Trabajadera_{i}"
        t.scale = (ANCHO + 0.04, 0.075, 0.075)
        t.location = (0, y, -0.03)
        bpy.ops.object.transform_apply(scale=True, location=True)
        B.bisel(t, 0.006, 1)
        B.asignar_material(t, mt["madera"])
        partes.append(t)
    return partes


def respiraderos(mt):
    """Los respiraderos van calados de verdad: se ve la luz a traves."""
    partes = []
    alto = 0.30
    z0 = 0.13
    grosor = 0.022

    for lado in range(4):
        largo_panel = (ANCHO - 0.14) if lado < 2 else (LARGO - 0.14)
        panel = B.panel_calado(largo_panel, alto, grosor, f"Respiradero_{lado}",
                               filas=1, columnas=max(8, int(largo_panel / 0.155)),
                               forma='GOTICO', margen=0.026)
        B.bisel(panel, 0.003, 1)
        if lado == 0:
            panel.location = (0, -HL + 0.05, z0 + alto * 0.5)
        elif lado == 1:
            panel.location = (0, HL - 0.05, z0 + alto * 0.5)
        elif lado == 2:
            panel.rotation_euler = (0, 0, math.radians(90))
            panel.location = (-HW + 0.05, 0, z0 + alto * 0.5)
        else:
            panel.rotation_euler = (0, 0, math.radians(90))
            panel.location = (HW - 0.05, 0, z0 + alto * 0.5)
        bpy.ops.object.transform_apply(rotation=True, location=True)
        B.asignar_material(panel, mt["plata"])
        partes.append(panel)

    # molduras de remate, arriba y abajo
    perfil_alto = [(0.0, 0.0), (0.030, 0.012), (0.038, 0.030), (0.030, 0.048), (0.0, 0.058)]
    for z, nombre in ((z0 - 0.01, "MolduraBaja"), (z0 + alto - 0.046, "MolduraAlta")):
        m = B.moldura_rectangular(perfil_alto, ANCHO - 0.10, LARGO - 0.10, nombre,
                                  radio_esquina=0.05)
        m.location = (0, 0, z)
        bpy.ops.object.transform_apply(location=True)
        B.suavizar(m, 40)
        B.asignar_material(m, mt["oro"])
        partes.append(m)
    return partes


def maniguetas(mt):
    """Las asas por las que se mueve el paso a mano."""
    perfil = [(0.000, 0.00), (0.030, 0.00), (0.034, 0.04), (0.022, 0.09),
              (0.030, 0.15), (0.034, 0.20), (0.022, 0.25), (0.000, 0.27)]
    base = B.torno(perfil, "Manigueta", segmentos=12)
    B.suavizar(base, 45)
    partes = []
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        m = B.clonar(base, name=f"Manigueta_{i}")
        m.rotation_euler = (math.radians(90), 0, 0) if abs(sy) else (0, 0, 0)
        m.location = (sx * (HW - 0.06), sy * (HL - 0.30), 0.30)
        m.rotation_euler = (0, math.radians(90 * sx), 0)
        bpy.ops.object.select_all(action='DESELECT')
        m.select_set(True)
        bpy.context.view_layer.objects.active = m
        bpy.ops.object.transform_apply(rotation=True, location=True)
        B.asignar_material(m, mt["plata"])
        partes.append(m)
    bpy.data.objects.remove(base, do_unlink=True)
    return partes


def llamador(mt):
    """El llamador: con el pide el capataz la levanta."""
    perfil = [(0.0, 0.0), (0.055, 0.0), (0.060, 0.018), (0.042, 0.030),
              (0.030, 0.052), (0.016, 0.062), (0.0, 0.066)]
    ll = B.torno(perfil, "Llamador", segmentos=16)
    B.suavizar(ll, 40)
    ll.rotation_euler = (math.radians(-90), 0, 0)
    ll.location = (0, -HL + 0.02, 0.30)
    bpy.ops.object.select_all(action='DESELECT')
    ll.select_set(True)
    bpy.context.view_layer.objects.active = ll
    bpy.ops.object.transform_apply(rotation=True, location=True)
    B.asignar_material(ll, mt["oro"])

    bpy.ops.mesh.primitive_torus_add(major_radius=0.052, minor_radius=0.009,
                                     major_segments=20, minor_segments=8)
    aro = bpy.context.active_object
    aro.name = "LlamadorAro"
    aro.rotation_euler = (math.radians(90), 0, 0)
    aro.location = (0, -HL - 0.03, 0.255)
    bpy.ops.object.transform_apply(rotation=True, location=True)
    B.asignar_material(aro, mt["oro"])
    return [ll, aro]


def _pano_con_pliegues(ancho, alto, name, segs_u=28, segs_v=10, amplitud=0.022,
                       pliegues=9, curva=0.02):
    """Un pano de tela: no es un plano, tiene caida y pliegues."""
    verts, faces = [], []
    for j in range(segs_v + 1):
        v = j / segs_v
        for i in range(segs_u + 1):
            u = i / segs_u
            x = (u - 0.5) * ancho
            z = -v * alto
            # los pliegues se abren hacia abajo
            onda = math.sin(u * math.pi * pliegues) * amplitud * (0.35 + 0.65 * v)
            y = onda + curva * v * v
            verts.append((x, y, z))
    for j in range(segs_v):
        for i in range(segs_u):
            a = j * (segs_u + 1) + i
            faces.append((a, a + 1, a + segs_u + 2, a + segs_u + 1))
    obj = B.nuevo_objeto(name, verts, faces)
    B.engrosar(obj, 0.006, 0.0)
    B.suavizar(obj, 50)
    return obj


def faldones(mt):
    partes = []
    alto = 0.13 - Z_FALDON
    for lado in range(4):
        ancho = (ANCHO - 0.12) if lado < 2 else (LARGO - 0.12)
        p = _pano_con_pliegues(ancho, alto, f"Faldon_{lado}",
                               segs_u=max(20, int(ancho * 12)), segs_v=12,
                               amplitud=0.026, pliegues=max(7, int(ancho * 4)))
        if lado == 0:
            p.location = (0, -HW * 0 - HL + 0.02, 0.13)
            p.rotation_euler = (0, 0, 0)
        elif lado == 1:
            p.location = (0, HL - 0.02, 0.13)
            p.rotation_euler = (0, 0, math.radians(180))
        elif lado == 2:
            p.location = (-HW + 0.02, 0, 0.13)
            p.rotation_euler = (0, 0, math.radians(-90))
        else:
            p.location = (HW - 0.02, 0, 0.13)
            p.rotation_euler = (0, 0, math.radians(90))
        bpy.ops.object.select_all(action='DESELECT')
        p.select_set(True)
        bpy.context.view_layer.objects.active = p
        bpy.ops.object.transform_apply(rotation=True, location=True)
        B.asignar_material(p, mt["terciopelo"])
        partes.append(p)
    return partes


def _candelero(nombre, alto_vela, mt, radio=0.030, segs=10):
    """Candelero torneado + vela de cera + llama."""
    perfil = [(0.000, 0.000), (radio * 1.5, 0.000), (radio * 1.6, 0.012),
              (radio * 0.7, 0.022), (radio * 0.55, 0.055), (radio * 0.9, 0.072),
              (radio * 1.25, 0.082), (radio * 0.75, 0.092), (0.0, 0.094)]
    pie = B.torno(perfil, nombre + "_pie", segmentos=segs)
    B.suavizar(pie, 40)
    B.asignar_material(pie, mt["oro"])

    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=radio * 0.62,
                                        depth=alto_vela)
    vela = bpy.context.active_object
    vela.name = nombre + "_vela"
    vela.location = (0, 0, 0.094 + alto_vela * 0.5)
    bpy.ops.object.transform_apply(location=True)
    B.bisel(vela, 0.002, 1)
    B.asignar_material(vela, mt["cera"])

    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=radio * 0.28, radius2=0.0,
                                    depth=0.075)
    llama = bpy.context.active_object
    llama.name = nombre + "_llama"
    llama.location = (0, 0, 0.094 + alto_vela + 0.038)
    bpy.ops.object.transform_apply(location=True)
    B.asignar_material(llama, mt["cera"])
    return B.unir([pie, vela, llama], nombre)


def candeleria(mt):
    """
    Candeleria: filas escalonadas delante de la Virgen, subiendo hacia ella.
    Es lo que de verdad ilumina un palio por la noche.
    """
    partes = []
    filas = 6
    for f in range(filas):
        y = -(HL - 0.52 - f * 0.185)     # candeleria DELANTE de la Virgen
        n = 9 - f
        alto = 0.34 + f * 0.085
        for i in range(n):
            x = 0.0 if n == 1 else (i / (n - 1) - 0.5) * (ANCHO - 0.78)
            c = _candelero(f"Cand_{f}_{i}", alto, mt, radio=0.028, segs=8)
            c.location = (x, y, Z_RESP_TOP)
            bpy.ops.object.select_all(action='DESELECT')
            c.select_set(True)
            bpy.context.view_layer.objects.active = c
            bpy.ops.object.transform_apply(location=True)
            partes.append(c)
    return partes


def _ramo(nombre, mt, radio=0.17, n=16):
    flores = []
    for i in range(n):
        a = i * 2.39996
        r = radio * math.sqrt((i + 0.5) / n)
        h = 0.05 + 0.10 * (1.0 - r / max(radio, 1e-5))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.030)
        p = bpy.context.active_object
        p.name = f"{nombre}_f{i}"
        p.scale = (1.0, 1.0, 0.75)
        p.location = (math.cos(a) * r, math.sin(a) * r, h)
        bpy.ops.object.transform_apply(scale=True, location=True)
        B.asignar_material(p, mt["flor"] if i % 4 else mt["hoja"])
        flores.append(p)
    return B.unir(flores, nombre)


def jarras(mt):
    """Jarras de flores entre los varales."""
    perfil = [(0.000, 0.000), (0.052, 0.000), (0.058, 0.014), (0.036, 0.030),
              (0.030, 0.055), (0.050, 0.085), (0.062, 0.120), (0.055, 0.150),
              (0.040, 0.165), (0.000, 0.168)]
    base = B.torno(perfil, "JarraBase", segmentos=10)
    B.suavizar(base, 40)
    partes = []
    k = 0
    for sx in (-1, 1):
        for i in range(4):
            y = -(HL - 1.70 + i * 0.42)
            j = B.clonar(base, name=f"Jarra_{k}")
            j.location = (sx * (HW - 0.30), y, Z_RESP_TOP)
            bpy.ops.object.select_all(action='DESELECT')
            j.select_set(True)
            bpy.context.view_layer.objects.active = j
            bpy.ops.object.transform_apply(location=True)
            B.asignar_material(j, mt["plata"])
            ramo = _ramo(f"Ramo_{k}", mt, radio=0.15, n=14)
            ramo.location = (sx * (HW - 0.30), y, Z_RESP_TOP + 0.16)
            bpy.ops.object.select_all(action='DESELECT')
            ramo.select_set(True)
            bpy.context.view_layer.objects.active = ramo
            bpy.ops.object.transform_apply(location=True)
            partes += [j, ramo]
            k += 1
    bpy.data.objects.remove(base, do_unlink=True)
    return partes


def varales(mt):
    """
    Doce varales de plata, seis por costero.

    Proporciones reales: el fuste es esbelto (unos 4 cm de diametro) y los
    nudos apenas lo engordan. Si los nudos doblan el fuste, el varal deja de
    parecer un varal y parece una vela derretida.
    """
    largo = Z_TECHO_BAJO - Z_RESP_TOP
    R = 0.021                      # radio del fuste (unos 4 cm de diametro)
    # La macolla tiene que medir de verdad: con 1,6 cm de alto desaparece a
    # escala real y el varal parece una aguja.
    perfil = [
        (0.000, 0.000), (0.058, 0.000), (0.062, 0.028), (0.058, 0.060),
        (0.046, 0.092), (0.050, 0.118), (0.040, 0.146), (0.030, 0.172),
        (R,     0.200),
    ]
    # dos nudos bien marcados, repartidos por el fuste
    for n in range(2):
        z = 0.62 + n * (largo - 1.26) / 1.0
        perfil += [(R, z), (0.030, z + 0.022), (0.036, z + 0.050),
                   (0.030, z + 0.078), (R, z + 0.100)]
    # capitel bajo el techo
    perfil += [(R, largo - 0.30), (0.034, largo - 0.268), (0.042, largo - 0.228),
               (0.034, largo - 0.188), (R, largo - 0.150),
               (0.040, largo - 0.092), (0.048, largo - 0.050),
               (0.038, largo - 0.018), (0.000, largo)]

    base = B.torno(perfil, "VaralBase", segmentos=12)
    B.suavizar(base, 30)
    partes = []
    k = 0
    for sx in (-1, 1):
        for i in range(6):
            y = -HL + 0.42 + i * ((LARGO - 0.84) / 5.0)
            v = B.clonar(base, name=f"Varal_{k}")
            v.location = (sx * (HW - 0.13), y, Z_RESP_TOP)
            bpy.ops.object.select_all(action='DESELECT')
            v.select_set(True)
            bpy.context.view_layer.objects.active = v
            bpy.ops.object.transform_apply(location=True)
            B.asignar_material(v, mt["plata"])
            partes.append(v)
            k += 1
    bpy.data.objects.remove(base, do_unlink=True)
    return partes


def techo_y_bambalinas(mt):
    partes = []
    ancho_t = ANCHO - 0.20
    largo_t = LARGO - 0.20

    # techo
    bpy.ops.mesh.primitive_cube_add(size=1)
    techo = bpy.context.active_object
    techo.name = "TechoPalio"
    techo.scale = (ancho_t, largo_t, Z_TECHO - Z_TECHO_BAJO)
    techo.location = (0, 0, (Z_TECHO + Z_TECHO_BAJO) * 0.5)
    bpy.ops.object.transform_apply(scale=True, location=True)
    B.bisel(techo, 0.010, 2)
    B.asignar_material(techo, mt["bordado"])
    partes.append(techo)

    # moldura perimetral del techo
    perfil = [(0.0, 0.0), (0.028, 0.010), (0.034, 0.026), (0.024, 0.040), (0.0, 0.046)]
    m = B.moldura_rectangular(perfil, ancho_t, largo_t, "MolduraTecho", radio_esquina=0.04)
    m.location = (0, 0, Z_TECHO_BAJO - 0.046)
    bpy.ops.object.transform_apply(location=True)
    B.suavizar(m, 40)
    B.asignar_material(m, mt["oro"])
    partes.append(m)

    # gloria: el panel bordado de la cara interior
    bpy.ops.mesh.primitive_cube_add(size=1)
    gloria = bpy.context.active_object
    gloria.name = "Gloria"
    gloria.scale = (ancho_t - 0.16, largo_t - 0.16, 0.012)
    gloria.location = (0, 0, Z_TECHO_BAJO - 0.012)
    bpy.ops.object.transform_apply(scale=True, location=True)
    B.asignar_material(gloria, mt["bordado"])
    partes.append(gloria)

    # bambalinas: caen del techo, con caida festoneada y pliegues
    alto_b = 0.46
    for lado in range(4):
        ancho = ancho_t if lado < 2 else largo_t
        segs_u = max(24, int(ancho * 14))
        verts, faces = [], []
        segs_v = 8
        for j in range(segs_v + 1):
            v = j / segs_v
            for i in range(segs_u + 1):
                u = i / segs_u
                # festoneado: el borde bajo ondula
                festoneo = abs(math.sin(u * math.pi * max(3, int(ancho * 2.2)))) * 0.085
                z = -(v * (alto_b - festoneo))
                y = math.sin(u * math.pi * max(6, int(ancho * 5))) * 0.016 * (0.3 + 0.7 * v)
                verts.append(((u - 0.5) * ancho, y, z))
        for j in range(segs_v):
            for i in range(segs_u):
                a = j * (segs_u + 1) + i
                faces.append((a, a + 1, a + segs_u + 2, a + segs_u + 1))
        b = B.nuevo_objeto(f"Bambalina_{lado}", verts, faces)
        B.engrosar(b, 0.008, 0.0)
        B.suavizar(b, 50)
        if lado == 0:
            b.location = (0, -largo_t * 0.5, Z_TECHO_BAJO - 0.04)
        elif lado == 1:
            b.location = (0, largo_t * 0.5, Z_TECHO_BAJO - 0.04)
            b.rotation_euler = (0, 0, math.radians(180))
        elif lado == 2:
            b.location = (-ancho_t * 0.5, 0, Z_TECHO_BAJO - 0.04)
            b.rotation_euler = (0, 0, math.radians(-90))
        else:
            b.location = (ancho_t * 0.5, 0, Z_TECHO_BAJO - 0.04)
            b.rotation_euler = (0, 0, math.radians(90))
        bpy.ops.object.select_all(action='DESELECT')
        b.select_set(True)
        bpy.context.view_layer.objects.active = b
        bpy.ops.object.transform_apply(rotation=True, location=True)
        B.asignar_material(b, mt["bordado"])
        partes.append(b)
    return partes


def candelabros_cola(mt):
    """Los candelabros de cola, detras, donde cae el manto."""
    partes = []
    for k, sx in enumerate((-1, 1)):
        perfil = [(0.000, 0.000), (0.085, 0.000), (0.090, 0.022), (0.050, 0.045),
                  (0.034, 0.090), (0.050, 0.130), (0.034, 0.175), (0.028, 0.260),
                  (0.044, 0.300), (0.030, 0.330), (0.000, 0.340)]
        c = B.torno(perfil, f"CandelabroCola_{k}", segmentos=10)
        B.suavizar(c, 40)
        B.asignar_material(c, mt["plata"])
        c.location = (sx * (HW - 0.42), HL - 0.42, Z_RESP_TOP)   # a la cola, detras
        bpy.ops.object.select_all(action='DESELECT')
        c.select_set(True)
        bpy.context.view_layer.objects.active = c
        bpy.ops.object.transform_apply(location=True)
        partes.append(c)
        # brazos con velas
        for b in range(5):
            ang = (b / 4.0 - 0.5) * math.pi * 0.9
            r = 0.16 + 0.04 * abs(b - 2)
            alto = 0.26 + 0.07 * (2 - abs(b - 2))
            vela = _candelero(f"ColaVela_{k}_{b}", alto, mt, radio=0.024, segs=8)
            vela.location = (sx * (HW - 0.42) + math.sin(ang) * r,
                             HL - 0.42 - math.cos(ang) * r * 0.4,
                             Z_RESP_TOP + 0.34)
            bpy.ops.object.select_all(action='DESELECT')
            vela.select_set(True)
            bpy.context.view_layer.objects.active = vela
            bpy.ops.object.transform_apply(location=True)
            partes.append(vela)
    return partes


def _manto_abierto(name, alto, r_hombro, r_bajo, cola, apertura=58.0,
                   segs_a=26, segs_v=14):
    """
    El manto no es un cono cerrado: se abre por delante y se derrama hacia
    atras formando la cola. Se construye como una superficie barrida entre dos
    angulos, no como una revolucion completa.
    """
    verts, faces = [], []
    a0 = math.radians(apertura)
    a1 = math.radians(360.0 - apertura)
    for j in range(segs_v + 1):
        v = j / segs_v
        z = alto * (1.0 - v)
        r = r_hombro + (r_bajo - r_hombro) * (v ** 1.35)
        for i in range(segs_a + 1):
            t = i / segs_a
            a = a0 + (a1 - a0) * t
            # la cola se alarga hacia atras (y negativo) cuanto mas abajo
            atras = max(0.0, -math.cos(a))      # 1 en la espalda, 0 en el pecho
            y = math.sin(a - math.pi * 0.5) * r
            x = math.cos(a - math.pi * 0.5) * r
            y += atras * cola * (v ** 1.8)
            pliegue = math.sin(t * math.pi * 7.0) * 0.018 * (0.3 + 0.7 * v)
            verts.append((x + pliegue * math.cos(a), y + pliegue * math.sin(a), z))
    for j in range(segs_v):
        for i in range(segs_a):
            a = j * (segs_a + 1) + i
            faces.append((a, a + 1, a + segs_a + 2, a + segs_a + 1))
    obj = B.nuevo_objeto(name, verts, faces)
    B.engrosar(obj, 0.012, 0.0)
    B.suavizar(obj, 50)
    return obj


def virgen(mt):
    """
    La imagen. No es una talla de artista: es una figura con silueta correcta
    —peana, saya acampanada, busto con hombros, manto abierto que cae por
    detras, rostro, toca y corona con rafaga—, que es lo que se lee a la
    distancia a la que la camara la ve.
    """
    partes = []
    y0 = 0.58            # la Virgen va hacia la cola, mirando al frente
    z0 = Z_RESP_TOP

    # peana
    perfil = [(0.000, 0.000), (0.300, 0.000), (0.310, 0.020), (0.270, 0.045),
              (0.250, 0.085), (0.280, 0.115), (0.240, 0.140), (0.000, 0.145)]
    peana = B.torno(perfil, "Peana", segmentos=20)
    B.suavizar(peana, 40)
    peana.location = (0, y0, z0)
    B.aplicar_en(peana)
    B.asignar_material(peana, mt["oro"])
    partes.append(peana)

    base_z = z0 + 0.145

    # saya: falda acampanada con pliegues
    perfil_saya = [(0.000, 0.000), (0.400, 0.000), (0.392, 0.090), (0.340, 0.280),
                   (0.288, 0.470), (0.244, 0.640), (0.212, 0.780), (0.196, 0.860),
                   (0.000, 0.872)]
    saya = B.torno(perfil_saya, "Saya", segmentos=22)
    B.desplazar_ruido(saya, fuerza=0.014, escala=16.0, name="PlieguesSaya")
    B.suavizar(saya, 45)
    saya.location = (0, y0, base_z)
    B.aplicar_en(saya)
    B.asignar_material(saya, mt["saya"])
    partes.append(saya)

    # busto con hombros y cuello
    perfil_busto = [(0.000, 0.000), (0.196, 0.000), (0.188, 0.070), (0.178, 0.140),
                    (0.196, 0.205), (0.204, 0.250), (0.166, 0.288), (0.096, 0.315),
                    (0.062, 0.340), (0.058, 0.372), (0.000, 0.378)]
    busto = B.torno(perfil_busto, "Busto", segmentos=20)
    B.suavizar(busto, 45)
    busto.location = (0, y0, base_z + 0.866)
    B.aplicar_en(busto)
    B.asignar_material(busto, mt["saya"])
    partes.append(busto)

    # manto: abierto por delante, con cola hacia atras
    manto = _manto_abierto("Manto", alto=1.22, r_hombro=0.182, r_bajo=0.62,
                           cola=0.58, apertura=48.0, segs_a=34, segs_v=18)
    manto.location = (0, y0, base_z + 0.040)
    B.aplicar_en(manto)
    B.asignar_material(manto, mt["bordado"])
    partes.append(manto)

    # rostro
    bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=0.079)
    cara = bpy.context.active_object
    cara.name = "Rostro"
    cara.scale = (0.86, 0.92, 1.08)
    cara.rotation_euler = (math.radians(9), 0, 0)      # la mirada, algo baja
    cara.location = (0, y0 - 0.052, base_z + 1.292)
    bpy.ops.object.transform_apply(scale=True, rotation=True, location=True)
    B.suavizar(cara, 60)
    B.asignar_material(cara, mt["piel"])
    partes.append(cara)

    # toca: enmarca el rostro por detras y los lados, abierta por delante
    # _manto_abierto se construye HACIA ABAJO desde su origen: el origen es el
    # borde superior, no el inferior.
    toca = _manto_abierto("Toca", alto=0.35, r_hombro=0.108, r_bajo=0.196,
                          cola=0.05, apertura=72.0, segs_a=20, segs_v=8)
    toca.location = (0, y0 - 0.012, base_z + 1.072)
    B.aplicar_en(toca)
    B.asignar_material(toca, mt["saya"])
    partes.append(toca)

    # manos juntas delante del pecho
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.040)
        mano = bpy.context.active_object
        mano.name = f"Mano_{sx}"
        mano.scale = (0.68, 1.45, 0.58)
        mano.rotation_euler = (math.radians(-28), 0, math.radians(14 * sx))
        mano.location = (sx * 0.050, y0 - 0.215, base_z + 1.040)
        bpy.ops.object.transform_apply(scale=True, rotation=True, location=True)
        B.suavizar(mano, 60)
        B.asignar_material(mano, mt["piel"])
        partes.append(mano)

    # corona
    perfil_corona = [(0.000, 0.000), (0.098, 0.004), (0.104, 0.030), (0.090, 0.054),
                     (0.098, 0.082), (0.080, 0.106), (0.044, 0.120), (0.000, 0.124)]
    corona = B.torno(perfil_corona, "Corona", segmentos=18)
    B.suavizar(corona, 40)
    corona.location = (0, y0 - 0.020, base_z + 1.402)
    B.aplicar_en(corona)
    B.asignar_material(corona, mt["oro"])
    partes.append(corona)

    # rafaga
    rayos = []
    for i in range(16):
        a = i / 16.0 * math.pi * 2
        largo_rayo = 0.19 if i % 2 == 0 else 0.13
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.012, radius2=0.0,
                                        depth=largo_rayo)
        r = bpy.context.active_object
        r.name = f"Rayo_{i}"
        r.rotation_euler = (math.radians(34) * math.cos(a), math.radians(34) * math.sin(a), 0)
        r.location = (math.cos(a) * 0.112, y0 - 0.020 + math.sin(a) * 0.112,
                      base_z + 1.512)
        bpy.ops.object.transform_apply(rotation=True, location=True)
        B.asignar_material(r, mt["oro"])
        rayos.append(r)
    partes.append(B.unir(rayos, "Rafaga"))
    return partes


# ----------------------------------------------------------------- montaje

def main():
    B.limpiar_escena()
    mt = mats()

    partes = []
    partes += parihuela(mt)
    partes += respiraderos(mt)
    partes += maniguetas(mt)
    partes += llamador(mt)
    partes += faldones(mt)
    partes += varales(mt)
    partes += techo_y_bambalinas(mt)
    partes += candeleria(mt)
    partes += jarras(mt)
    partes += candelabros_cola(mt)
    partes += virgen(mt)

    paso = B.unir(partes, "PasoDePalio")
    info = gexport.informe(paso)
    print(f"[PASO] {info['triangulos']} triangulos, {info['vertices']} vertices, "
          f"{info['materiales']} materiales")

    alto = max((paso.matrix_world @ Vector(c)).z for c in paso.bound_box)
    print(f"[PASO] altura total desde la parihuela = {alto:.3f} m "
          f"(objetivo 3.060, el juego lo mide contra el dintel)")

    # UV + horneado
    size = 512 if QUICK else 2048
    gbake.desplegar(paso, margen=0.004, angulo=66)
    carpeta_tex = os.path.join(PROY, "Assets", "Resources", "Art", "Textures")
    rutas = gbake.hornear(paso, "PasoPalio", carpeta_tex, size=size,
                          ao_samples=8 if QUICK else 48, hacer_ao=True)
    for k, v in rutas.items():
        print(f"[TEX] {k}: {os.path.basename(v)}")

    gexport.guardar_blend(os.path.join(RAIZ, "blend", "paso_palio.blend"))
    gexport.exportar_fbx([paso], os.path.join(PROY, "Assets", "Resources", "Art", "Models",
                                              "PasoPalio.fbx"))

    grender.preview([paso], os.path.join(RAIZ, "previews", "paso_palio_estudio.png"),
                    angulo=36, elevacion=14, samples=12 if QUICK else 40)
    grender.preview([paso], os.path.join(RAIZ, "previews", "paso_palio_noche.png"),
                    angulo=8, elevacion=6, samples=12 if QUICK else 48, nocturno=True)
    print("[OK] paso de palio terminado")


main()
