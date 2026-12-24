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
import gmat3 as M3
import gfigura as G
import gpaso as P
from gfigura import V, S
from mathutils import Matrix, Euler
import gbake
import gexport
import grender

QUICK = "--quick" in sys.argv
VER = "--ver" in sys.argv      # solo vistas previas, sin hornear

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
        "oro": M3.oro(), "plata": M3.plata(), "platatalla": M3.plata("PlataTalla", .30), "mesa": M3.plata("Mesa", .42),
        "terciopelo": M3.terciopelo("Terciopelo", (.115, .008, .022)), "bordado": M3.bordado("Bordado", (.115, .008, .022), .46),
        "manto": M3.bordado("Manto", (.020, .024, .105), .52), "saya": M3.bordado("Saya", (.60, .55, .44), .34),
        "encaje": M3.tejido("Encaje", (.78, .75, .68), .8, .003), "madera": M.madera(), "cera": M3.liso("Cera", (.82, .73, .55), .4),
        "llama": M3.llama(), "flor": M3.tejido("Flor", (.80, .78, .72), .7, .002), "hoja": M3.tejido("Hoja", (.05, .11, .035), .6, .003),
    }


# ----------------------------------------------------------------- partes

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
            c = P.candelero(f"Cand_{f}_{i}", alto, mt, radio=0.028, segs=8)
            c.location = (x, y, Z_RESP_TOP)
            bpy.ops.object.select_all(action='DESELECT')
            c.select_set(True)
            bpy.context.view_layer.objects.active = c
            bpy.ops.object.transform_apply(location=True)
            partes.append(c)
    return partes


def _ramo(nombre, mt, radio=0.17, n=22):
    F = G.Figura()
    for i in range(n):
        a = i * 2.39996; r = radio * math.sqrt((i + .5) / n); h = .06 + .16 * (1 - (r / radio) ** 2)
        P.flor_clavel(F, (math.cos(a) * r, math.sin(a) * r, h), .062, mt["flor"], i)
    F.tubo([(V((0, 0, -.03)), .03, .03), (V((0, 0, .04)), radio * .95, radio * .95), (V((0, 0, .15)), radio * .6, radio * .6)], mt["hoja"], lambda p: {"x": 1}, n=12, arriba=(1, 0, 0))
    return F.objeto(nombre)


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
            vela = P.candelero(f"ColaVela_{k}_{b}", alto, mt, radio=0.024, segs=8)
            vela.location = (sx * (HW - 0.42) + math.sin(ang) * r,
                             HL - 0.42 - math.cos(ang) * r * 0.4,
                             Z_RESP_TOP + 0.34)
            bpy.ops.object.select_all(action='DESELECT')
            vela.select_set(True)
            bpy.context.view_layer.objects.active = vela
            bpy.ops.object.transform_apply(location=True)
            partes.append(vela)
    return partes


def virgen(mt):
    """
    Dolorosa: rostro inclinado, encaje que lo enmarca, saya y manto bordados con cola,
    manos adelantadas con el panuelo, corona y rafaga. No copia ninguna imagen real.
    """
    y0, zb = 0.58, Z_RESP_TOP + 0.145
    perfil = [(0, 0), (.42, 0), (.43, .02), (.37, .05), (.35, .09), (.39, .115), (.33, .14), (0, .145)]
    peana = B.torno(perfil, "Peana", segmentos=28); B.suavizar(peana, 40); peana.location = (0, y0, Z_RESP_TOP); B.aplicar_en(peana)
    B.asignar_material(peana, mt["platatalla"])
    F = G.Figura(); w = lambda p: {"x": 1.0}; K = lambda x, y, z: V((x, y, z))
    cab = Matrix.Translation(V((0, y0 - .015, zb + 1.52))) @ Euler((math.radians(13), 0, math.radians(-5))).to_matrix().to_4x4()
    piel = M3.piel_en("PielVirgen", cab, (.66, .45, .34), labio=(.42, .13, .11), ojo=(.06, .035, .02), ceja=(.20, .115, .07))
    ini = len(F.v); G.pelo(F, G.cabeza(F, (0, 0, 0), piel, w, ancho=.92), M3.cabello('PeloVirgen', (.05, .028, .016)), w, entradas=-.14)
    for k in range(ini, len(F.v)): F.v[k] = cab @ F.v[k]
    # todo lo demas en ejes de la figura (0 = peana)
    ini = len(F.v)
    F.tubo([(K(0, .01, 1.30), .06, .06), (K(0, .0, 1.45), .05, .054)], piel, w, n=14)
    F.tubo([(K(0, 0, 0), .335, .300), (K(0, 0, .03), .335, .300), (K(0, 0, .35), .285, .245), (K(0, 0, .70), .215, .180), (K(0, 0, .92), .150, .120),
            (K(0, 0, 1.0), .140, .112), (K(0, 0, 1.12), .165, .130), (K(0, 0, 1.24), .165, .118), (K(0, .005, 1.31), .12, .085), (K(0, .01, 1.35), .055, .055)],
           mt["saya"], w, n=40, pliegue=lambda a, t: .05 * S(.6, 0, t) * math.sin(a * 9 + .8 * math.sin(a * 3)))
    F.tubo([(K(0, 0, .955), .150, .121), (K(0, 0, 1.01), .148, .119)], mt["oro"], w, n=30)
    # encaje: rizo alrededor del rostro y pechera en pico
    for capa, (R, dz) in enumerate(((.088, 0), (.100, .010), (.112, .018))):
        filas = []
        for i in range(3):
            an = []
            for j in range(41):
                a = math.radians(-158 + 316 * j / 40); r = R + .006 + i * .017 + .006 * math.sin(j * 1.9 + capa)
                y = -.060 + i * .020 + capa * .018 + .010 * math.sin(j * 2.4 + capa * 2) * i
                an.append(K(math.sin(a) * r * .98, y + .010, 1.530 + math.cos(a) * r * (1.22 if abs(j - 20) < 9 else 1.30) - dz))
            filas.append(an)
        F.rejilla(filas, mt["encaje"], w, lambda i, j: (j * .015, i * .02), cerrado=False)
    for capa in range(6):
        z = 1.385 - capa * .045; an = .088 - capa * .010
        F.rejilla([[K(x * an, -.100 - .034 * (1 - x * x) - i * .012 - .010 * math.sin(x * 14 + capa * 2) * i, z - i * .048 - .05 * (1 - abs(x))) for x in [q / 9 - 1 for q in range(19)]] for i in range(2)],
                  mt["encaje"], w, lambda i, j: (j * .02, i * .05), cerrado=False)
    # manto: sobre la cabeza, abierto delante y con cola
    filas = []
    for k, (z, rx, ry, yc, ab) in enumerate(((1.715, .035, .045, .025, 178), (1.695, .095, .100, .015, 150), (1.60, .134, .138, .016, 128), (1.50, .148, .142, .018, 124), (1.42, .165, .142, .012, 128), (1.355, .235, .155, .015, 128), (1.22, .295, .185, .03, 130),
                                             (1.0, .345, .235, .07, 130), (.75, .405, .325, .14, 128), (.50, .475, .440, .22, 126), (.27, .550, .570, .30, 124), (.08, .620, .690, .37, 122), (-.06, .670, .760, .41, 120), (-.135, .700, .790, .425, 120))):
        an = []
        for j in range(57):
            t = j / 56 * 2 - 1; a = math.radians(ab * t); f = 1 + .045 * S(2, 12, k) * math.sin(j * .92 + .7 * math.sin(k * .5))
            an.append(K(math.sin(a) * rx * f, yc + math.cos(a) * ry * f, z))
        filas.append(an)
    F.rejilla(filas, mt["manto"], w, lambda i, j: (j / 56 * 2.6, i * .15), cerrado=False)
    for lado in (0, -1):      # puntilla de oro en el canto
        F.tubo([(f[lado], .010, .010) for f in filas[1:]], mt["oro"], w, n=6, arriba=(1, 0, .01))
    # brazos y manos
    for s in (-1, 1):
        E, W = K(.215 * s, -.02, 1.07), K(.125 * s, -.225, 1.105)
        F.tubo([(K(.13 * s, .01, 1.30), .06, .06), (K(.19 * s, 0, 1.18), .062, .062), (E, .062, .060), ((E + W) / 2, .066, .064), (W + (E - W) * .12, .070, .068)], mt["saya"], w, n=14, arriba=(0, 0, 1))
        for q in range(3): F.tubo([(W + (E - W) * (.13 - q * .06), .045, .043), (W + (E - W) * (.07 - q * .06), .066, .062)], mt["encaje"], w, n=18, arriba=(0, 0, 1), tapas=(False, False), doble=True, pliegue=lambda a, t: .12 * math.sin(a * 9) * t)
        G.mano(F, W, (-.12 * s, -1, .10), (-.8 * s, 0, .6), s, piel, "x", cerrada=.22, r=.88)
    F.tubo([(K(.10, -.30, 1.10), .030, .008), (K(.105, -.315, 1.05), .030, .012), (K(.10, -.31, .97), .040, .014), (K(.10, -.30, .91), .048, .010)], mt["encaje"], w, n=14, pliegue=lambda a, t: .15 * math.sin(a * 5 + t * 6))
    # corona: aro, imperiales y cruz
    c = K(0, .010, 1.706)
    F.tubo([(c, .092, .100), (c + K(0, 0, .006), .098, .106), (c + K(0, 0, .034), .098, .106), (c + K(0, 0, .04), .090, .098)], mt["oro"], w, n=28, arriba=(0, -1, 0), tapas=(False, False))
    for k in range(8):
        a = 2 * math.pi * k / 8; u = K(math.sin(a), -math.cos(a), 0)
        F.tubo([(c + u * r + K(0, 0, z), .010, .005) for r, z in ((.098, .03), (.128, .075), (.118, .125), (.070, .155), (.0, .160))], mt["oro"], w, n=6, arriba=tuple(u + K(0, 0, .01)))
        F.tubo([(c + u * .102 + K(0, 0, .035), .014, .004), (c + u * .108 + K(0, 0, .058), .019, .005), (c + u * .110 + K(0, 0, .082), .003, .003)], mt["oro"], w, n=6, arriba=tuple(u + K(0, 0, .01)))
    F.tubo([(c + K(0, 0, .155), .012, .012), (c + K(0, 0, .172), .016, .016), (c + K(0, 0, .188), .006, .006)], mt["oro"], w, n=8)
    # rafaga: aureola de rayos en el plano de la espalda
    h = K(0, .060, 1.735)
    for k in range(37):
        a = math.radians(-126 + 7 * k); L = (.105, .068, .086)[k % 3]; u = K(math.sin(a), 0, math.cos(a))
        F.tubo([(h + u * .150, .0085, .003), (h + u * (.150 + L * .8), .006, .002), (h + u * (.150 + L), .001, .001)], mt["oro"], w, n=4, arriba=(0, 1, .01))
        if k % 6 == 0: F.tubo([(h + u * (.156 + L) + K(0, -.004, 0), .012, .012), (h + u * (.156 + L) + K(0, .004, 0), .012, .012)], mt["oro"], w, n=5, arriba=(0, 0, 1))
    F.tubo([(h + K(math.sin(a), 0, math.cos(a)) * .150, .007, .005) for a in [math.radians(-128 + 8 * k) for k in range(33)]], mt["oro"], w, n=6, arriba=(0, 1, 0))
    for k in range(ini, len(F.v)): F.v[k] = F.v[k] + V((0, y0, zb))
    return [peana, F.objeto("Virgen")]


# ----------------------------------------------------------------- montaje

def main():
    B.limpiar_escena()
    mt = mats()

    partes = []
    partes += P.parihuela(mt, ANCHO, LARGO)
    partes += P.respiraderos(mt, ANCHO, LARGO, material="platatalla")
    partes += P.maniguetas(mt, ANCHO, LARGO)
    partes += P.llamador(mt, LARGO)
    partes += P.faldones(mt, ANCHO, LARGO)
    partes += varales(mt)
    partes += techo_y_bambalinas(mt)
    partes += candeleria(mt)
    partes += jarras(mt)
    partes += candelabros_cola(mt)
    partes += virgen(mt)

    paso = B.unir(partes, "PasoDePalio")
    B.orientar(paso)
    info = gexport.informe(paso)
    print(f"[PASO] {info['triangulos']} triangulos, {info['vertices']} vertices, "
          f"{info['materiales']} materiales")

    alto = max((paso.matrix_world @ Vector(c)).z for c in paso.bound_box)
    print(f"[PASO] altura total desde la parihuela = {alto:.3f} m "
          f"(objetivo 3.060, el juego lo mide contra el dintel)")

    # UV + horneado
    if not VER:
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
