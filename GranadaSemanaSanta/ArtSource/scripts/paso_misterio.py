"""
PASO DE MISTERIO (paso de Cristo) — modelo 3D.

    blender --background --python ArtSource/scripts/paso_misterio.py -- [--quick]

Origen en la cara inferior de la parihuela, Z arriba, frente en -Y.
La cruz remata a 3,05 m del origen: con el paso cargado a 1,48 m eso da 4,53 m
de altura total, que solo pasa el dintel de la iglesia (4,35 m) con la
cuadrilla de rodillas, igual que el palio.
"""
import bpy, sys, os, math
from mathutils import Vector

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "scripts", "lib"))
PROY = os.path.dirname(RAIZ)

import gbuild as B
import gmat as M
import gmat3 as M3
import gfigura as G
from gfigura import V, S
from mathutils import Matrix, Euler
import gpaso as P
import gbake
import gexport
import grender

QUICK = "--quick" in sys.argv
VER = "--ver" in sys.argv      # solo vistas previas, sin hornear

ANCHO        = 2.60
LARGO        = 4.20
Z_PARIHUELA  = 0.12
Z_RESP       = 0.13
ALTO_RESP    = 0.30
Z_CANASTO    = 0.44      # arranque del canasto
ALTO_CANASTO = 0.64
Z_CANASTO_TOP = Z_CANASTO + ALTO_CANASTO     # 1.08
Z_CRUZ_TOP   = 3.05      # <-- lo mide el juego contra el dintel
Z_FALDON     = -1.22

HW, HL = ANCHO * 0.5, LARGO * 0.5


def mats():
    return {
        "oro": M3.oro(), "orotalla": M3.oro("OroTalla", .46), "mesa": M3.oro("Mesa", .46), "plata": M3.plata(),
        "terciopelo": M3.terciopelo("Terciopelo", (.030, .010, .040)), "madera": M.madera(),
        "maderacruz": M.madera("MaderaCruz", color=(0.10, 0.055, 0.03)), "cera": M3.liso("Cera", (.82, .73, .55), .4), "llama": M3.llama(),
        "hoja": M3.tejido("Hoja", (.035, .085, .025), .6, .003), "clavel": M3.tejido("Clavel", (.36, .010, .018), .7, .003), "lirio": M3.tejido("Lirio", (.10, .03, .20), .7, .003),
        "pano": M3.tejido("PanoPureza", (.74, .69, .58), .8, .004), "vidrio": M3.liso("Tulipa", (.95, .80, .58), .12, 0, (.40, .21, .07)),
        "pelo": M3.cabello("Melena", (.045, .025, .014)), "espino": M3.liso("Espino", (.07, .045, .02), .8),
    }


# ----------------------------------------------------------------- canasto

def canasto(mt):
    """
    El canasto: el cuerpo de madera tallada y dorada sobre el que va el
    misterio. Lleva panel rehundido, molduras, cartelas y capillas en las
    esquinas, que es lo que le da la talla.
    """
    partes = []
    ancho_c = ANCHO - 0.14
    largo_c = LARGO - 0.14

    # cuerpo
    bpy.ops.mesh.primitive_cube_add(size=1)
    cuerpo = bpy.context.active_object
    cuerpo.name = "Canasto"
    cuerpo.scale = (ancho_c, largo_c, ALTO_CANASTO)
    cuerpo.location = (0, 0, Z_CANASTO + ALTO_CANASTO * 0.5)
    bpy.ops.object.transform_apply(scale=True, location=True)
    B.bisel(cuerpo, 0.012, 2)
    B.asignar_material(cuerpo, mt["orotalla"])
    partes.append(cuerpo)

    # panel rehundido en cada costero: se talla quitando material
    for lado in range(4):
        lengthwise = lado < 2
        signo = 1 if lado % 2 == 0 else -1
        span = largo_c if lengthwise else ancho_c
        bpy.ops.mesh.primitive_cube_add(size=1)
        hueco = bpy.context.active_object
        if lengthwise:
            hueco.scale = (0.05, span - 0.52, ALTO_CANASTO - 0.26)
            hueco.location = (signo * (ancho_c * 0.5 - 0.012), 0,
                              Z_CANASTO + ALTO_CANASTO * 0.5)
        else:
            hueco.scale = (span - 0.52, 0.05, ALTO_CANASTO - 0.26)
            hueco.location = (0, signo * (largo_c * 0.5 - 0.012),
                              Z_CANASTO + ALTO_CANASTO * 0.5)
        bpy.ops.object.transform_apply(scale=True, location=True)
        B.recortar(cuerpo, hueco)

    # tapa: al recortar los paneles el cuerpo se queda sin cara superior
    bpy.ops.mesh.primitive_cube_add(size=1)
    tapa = bpy.context.active_object
    tapa.scale = (ancho_c - .01, largo_c - .01, .02); tapa.location = (0, 0, Z_CANASTO_TOP - .004)
    B.aplicar_en(tapa); B.asignar_material(tapa, mt["mesa"]); partes.append(tapa)

    # molduras de arranque y remate
    perfil = [(0.0, 0.0), (0.034, 0.014), (0.042, 0.034), (0.032, 0.052), (0.0, 0.060)]
    for z, nombre in ((Z_CANASTO - 0.012, "MolduraCanastoBaja"),
                      (Z_CANASTO_TOP - 0.048, "MolduraCanastoAlta")):
        m = B.moldura_rectangular(perfil, ancho_c, largo_c, nombre, radio_esquina=0.06)
        m.location = (0, 0, z)
        B.aplicar_en(m)
        B.suavizar(m, 40)
        B.asignar_material(m, mt["oro"])
        partes.append(m)

    # cartelas: los relieves ovalados repartidos por los costeros
    for lado in range(4):
        lengthwise = lado < 2
        signo = 1 if lado % 2 == 0 else -1
        span = largo_c if lengthwise else ancho_c
        n = 3 if lengthwise else 2
        for i in range(n):
            u = (i + 0.5) / n * (span - 0.5) - (span - 0.5) * 0.5
            bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=8, radius=0.11)
            c = bpy.context.active_object
            c.name = f"Cartela_{lado}_{i}"
            if lengthwise:
                c.scale = (0.30, 1.0, 1.45)
                c.location = (signo * (ancho_c * 0.5 - 0.005), u,
                              Z_CANASTO + ALTO_CANASTO * 0.52)
            else:
                c.scale = (1.0, 0.30, 1.45)
                c.location = (u, signo * (largo_c * 0.5 - 0.005),
                              Z_CANASTO + ALTO_CANASTO * 0.52)
            bpy.ops.object.transform_apply(scale=True, location=True)
            B.suavizar(c, 50)
            B.asignar_material(c, mt["oro"])
            partes.append(c)

    # capillas de esquina: columnillas torneadas
    perfil_col = [(0.000, 0.000), (0.062, 0.000), (0.066, 0.030), (0.046, 0.058),
                  (0.040, 0.300), (0.052, 0.360), (0.062, 0.400), (0.048, 0.440),
                  (0.000, 0.455)]
    col = B.torno(perfil_col, "CapillaBase", segmentos=12)
    B.suavizar(col, 40)
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        c = B.clonar(col, name=f"Capilla_{i}")
        c.location = (sx * (ancho_c * 0.5 - 0.02), sy * (largo_c * 0.5 - 0.02), Z_CANASTO)
        B.aplicar_en(c)
        B.asignar_material(c, mt["oro"])
        partes.append(c)
    bpy.data.objects.remove(col, do_unlink=True)

    # tapa del canasto
    bpy.ops.mesh.primitive_cube_add(size=1)
    tapa = bpy.context.active_object
    tapa.name = "TapaCanasto"
    tapa.scale = (ancho_c - 0.06, largo_c - 0.06, 0.04)
    tapa.location = (0, 0, Z_CANASTO_TOP - 0.02)
    bpy.ops.object.transform_apply(scale=True, location=True)
    B.asignar_material(tapa, mt["oro"])
    partes.append(tapa)
    return partes


# ----------------------------------------------------------------- hachones

def hachones(mt):
    """
    Cuatro candelabros de guardabrisas en las esquinas: la vela va protegida
    dentro de un tubo de cristal, que es lo que permite que aguante la noche.
    """
    partes = []
    perfil = [(0.000, 0.000), (0.120, 0.000), (0.126, 0.026), (0.086, 0.054),
              (0.058, 0.092), (0.072, 0.130), (0.050, 0.170), (0.044, 0.300),
              (0.062, 0.348), (0.078, 0.382), (0.060, 0.410), (0.000, 0.420)]
    base = B.torno(perfil, "HachonBase", segmentos=14)
    B.suavizar(base, 40)

    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        x = sx * (ANCHO * 0.5 - 0.30)
        y = sy * (LARGO * 0.5 - 0.34)
        h = B.clonar(base, name=f"Hachon_{i}")
        h.location = (x, y, Z_CANASTO_TOP)
        B.aplicar_en(h)
        B.asignar_material(h, mt["oro"])
        partes.append(h)

        # guardabrisas: tubo de cristal
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.085, depth=0.46)
        g = bpy.context.active_object
        g.name = f"Guardabrisa_{i}"
        g.location = (x, y, Z_CANASTO_TOP + 0.42 + 0.23)
        bpy.ops.object.transform_apply(location=True)
        # se vacia para que sea un tubo y no un cilindro macizo
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.074, depth=0.52)
        hueco = bpy.context.active_object
        hueco.location = (x, y, Z_CANASTO_TOP + 0.42 + 0.23)
        bpy.ops.object.transform_apply(location=True)
        B.recortar(g, hueco)
        B.suavizar(g, 50)
        B.asignar_material(g, mt["vidrio"])
        partes.append(g)

        # vela dentro
        v = P.candelero(f"VelaHachon_{i}", 0.34, mt, radio=0.024, segs=8)
        v.location = (x, y, Z_CANASTO_TOP + 0.42)
        B.aplicar_en(v)
        partes.append(v)

        # remate superior
        perfil_r = [(0.000, 0.000), (0.092, 0.006), (0.078, 0.038), (0.040, 0.064),
                    (0.000, 0.072)]
        r = B.torno(perfil_r, f"RemateHachon_{i}", segmentos=12)
        B.suavizar(r, 40)
        r.location = (x, y, Z_CANASTO_TOP + 0.88)
        B.aplicar_en(r)
        B.asignar_material(r, mt["oro"])
        partes.append(r)
    bpy.data.objects.remove(base, do_unlink=True)
    return partes


# ----------------------------------------------------------------- monte y Cristo

def monte(mt):
    """Monte de claveles rojos, con lirios morados, que cubre el pie de la cruz."""
    F = G.Figura(); a, l = 1.10, 1.86; h = lambda x, y: .30 * max(0, 1 - (x/a)**2 - (y/l)**2) ** .6
    F.rejilla([[V((math.cos(t) * a * r, math.sin(t) * l * r, Z_CANASTO_TOP + h(math.cos(t)*a*r, math.sin(t)*l*r) - .02)) for t in [2*math.pi*j/32 for j in range(32)]] for r in (1, .9, .7, .4, .05)],
              mt["hoja"], lambda p: {"x": 1}, lambda i, j: (j * .15, i * .2))
    n = 520
    for k in range(n):
        r = math.sqrt((k + .5) / n); t = k * 2.39996; x, y = math.cos(t) * r * a, math.sin(t) * r * l
        if abs(x) < .06 and abs(y) < .06: continue
        P.flor_clavel(F, (x, y, Z_CANASTO_TOP + h(x, y) + .012 * math.sin(k * 5.3)), .086, mt["lirio"] if (k * 7919) % 23 == 0 else mt["clavel"], k)
    return [F.objeto("Monte")]


def cristo(mt):
    """
    Crucificado de 1,32 m: del canasto al dintel quedan 1,97 m de cruz, y con una talla de
    tamano natural el paso no saldria por su puerta. No copia ninguna imagen real.
    """
    w = lambda p: {"x": 1.0}; z_pie = Z_CANASTO_TOP + .10; esc = .755
    T = Matrix.Translation(V((0, -.115, z_pie + .33))) @ Matrix.Scale(esc, 4)
    cz = G.Figura(); mc = mt["maderacruz"]; z_br = (T @ V((0, 0, 1.585))).z
    arbol = lambda a, t: .05 * math.sin(a * 3 + t * 9)
    cz.tubo([(V((0, 0, z_pie + (Z_CRUZ_TOP - z_pie) * k / 9)), .058, .052) for k in range(10)], mc, w, n=12, pliegue=arbol)
    cz.tubo([(V((-.72 + 1.44 * k / 9, 0, z_br)), .052, .046) for k in range(10)], mc, w, n=12, arriba=(0, -1, 0), pliegue=arbol)
    cz.tubo([(V((-.13, -.066, Z_CRUZ_TOP - .12)), .012, .055), (V((.13, -.066, Z_CRUZ_TOP - .12)), .012, .055)], mt["pano"], w, n=4, arriba=(0, -.7, .7))
    F = G.Figura(); K = lambda x, y, z: V((x, y, z))
    Mh = Matrix.Translation(K(-.055, -.085, 1.575)) @ Euler((math.radians(20), math.radians(-12), math.radians(-14))).to_matrix().to_4x4()
    piel = M3.piel_en("PielCristo", T @ Mh, (.50, .31, .20), barba=.75, labio=(.26, .10, .08), ceja=(.04, .025, .015), cerrado=True)
    F_p = G.cabeza(F, (0, 0, 0), piel, w, ancho=.92); G.pelo(F, F_p, mt["pelo"], w, largo=.24, entradas=.05)
    F.tubo([(K(0, -.085, -.070), .034, .016), (K(0, -.088, -.105), .034, .022), (K(0, -.080, -.140), .022, .018), (K(0, -.074, -.168), .006, .006)], mt["pelo"], w, n=10, pliegue=lambda a, t: .12 * math.sin(a * 5 + t * 5))
    for k in range(3): F.tubo([(K(math.sin(a) * (.092 + .006 * math.sin(a * 5 + k * 2)), -math.cos(a) * .112, .058 + .012 * math.sin(a * 4 + k * 2.1) + .008 * k), .006, .006) for a in [2 * math.pi * q / 24 for q in range(25)]], mt["espino"], w, n=5, arriba=(0, 0, 1))
    for k in range(26):
        a = k * 2.4; u = K(math.sin(a), -math.cos(a), .5 * math.sin(k * 3)); q = K(math.sin(a) * .094, -math.cos(a) * .114, .064)
        F.tubo([(q, .004, .004), (q + u * .034, .0005, .0005)], mt["espino"], w, n=4, arriba=(0, 0, 1))
    for g in (-50, 0, 50):    # potencias
        a = math.radians(g); u = K(math.sin(a), .25, math.cos(a)).normalized(); q = K(math.sin(a) * .07, .03, .10)
        F.tubo([(q, .010, .003), (q + u * .07, .026, .003), (q + u * .10, .012, .003), (q + u * .125, .030, .003), (q + u * .15, .002, .002)], mt["oro"], w, n=5, arriba=(0, 1, 0))
    F.v = [Mh @ p for p in F.v]
    # torso: torax levantado, vientre hundido, caderas
    F.tubo([(K(0, .0, .86), .135, .105), (K(.0, .0, .95), .150, .112), (K(0, -.004, 1.02), .135, .098), (K(0, -.004, 1.09), .124, .084), (K(0, -.012, 1.16), .134, .092), (K(0, -.026, 1.24), .152, .112),
            (K(0, -.030, 1.33), .166, .118), (K(0, -.020, 1.40), .166, .100), (K(0, -.012, 1.445), .125, .078), (K(-.01, -.03, 1.49), .058, .058), (K(-.03, -.055, 1.54), .050, .054)],
           piel, w, n=28, pliegue=lambda a, t: (.022 * math.sin(t * 62) * math.exp(-((t - .52) / .10) ** 2) * abs(math.cos(a)) + .030 * math.exp(-((t - .64) / .05) ** 2) * max(0, math.sin(a)) * abs(math.sin(a * 2)) - .02 * math.exp(-((math.sin(a) - 1) / .02) ** 2) * S(.1, .3, t)))
    for l, s in (("Left", 1), ("Right", -1)):
        H, E, W = K(.170 * s, -.010, 1.405), K(.425 * s, .010, 1.500), K(.675 * s, .035, 1.590)
        d = [(H + K(-.09 * s, 0, -.030), .058, .060), (H, .056, .058), (H.lerp(E, .3), .046, .048), (H.lerp(E, .6), .045, .047), (E, .037, .038), (E.lerp(W, .25), .041, .039), (E.lerp(W, .65), .033, .030), (W, .026, .022)]
        F.tubo(d, piel, w, n=14, arriba=(0, -1, 0)); G.mano(F, W, (s, .05, .25), (0, -1, 0), s, piel, "x", cerrada=.42, r=.92)
        F.tubo([(W + K(.05 * s, -.028, .012), .012, .012), (W + K(.05 * s, -.045, .012), .015, .015), (W + K(.05 * s, -.052, .012), .004, .004)], mt["espino"], w, n=8, arriba=(0, 0, 1))
        ad = 0 if s > 0 else -.050      # la pierna derecha cruza por delante
        A, Kn, C = K(.080 * s, 0, .90), K(.060 * s - .02, -.115 + ad * .5, .50), K(.012 * s, .02 + ad, .115)
        F.tubo([(A, .085, .088), (A.lerp(Kn, .3), .078, .082), (A.lerp(Kn, .7), .062, .064), (Kn, .052, .056), (Kn.lerp(C, .22), .050, .056), (Kn.lerp(C, .5), .046, .052), (Kn.lerp(C, .85), .031, .034), (C, .032, .036)], piel, w, n=14)
        F.tubo([(C + K(0, .030, .0), .026, .028), (C + K(0, -.01, -.03), .034, .036), (C + K(0, -.05, -.10), .040, .024), (C + K(0, -.07, -.155), .038, .016), (C + K(0, -.08, -.18), .020, .008)], piel, w, n=12, arriba=(0, -1, .3))
    # pano de pureza, con nudo y caida al costado
    pl = lambda a, t: .035 * math.sin(a * 3 + t * 16) + .02 * math.sin(a * 7 - t * 9)
    F.tubo([(K(0, 0, .985), .140, .104), (K(0, 0, .990), .156, .120), (K(0, -.005, .93), .172, .138), (K(0, -.014, .86), .178, .152), (K(-.004, -.025, .78), .170, .156), (K(-.006, -.03, .725), .158, .148), (K(-.006, -.03, .73), .140, .130)], mt["pano"], w, n=36, pliegue=pl)
    F.tubo([(K(.16, -.02, .985), .02, .03), (K(.185, -.03, .955), .045, .045), (K(.19, -.03, .915), .03, .035)], mt["pano"], w, n=12, pliegue=pl)
    F.tubo([(K(.185, -.03, .94), .020, .030), (K(.215, -.04, .84), .030, .062), (K(.225, -.03, .70), .028, .080), (K(.215, -.02, .56), .022, .070), (K(.21, -.02, .52), .010, .050)], mt["pano"], w, n=16, pliegue=lambda a, t: .22 * math.sin(a * 4 + t * 5))
    F.v = [T @ p for p in F.v]
    return [cz.objeto("Cruz"), F.objeto("Cristo")]


# ----------------------------------------------------------------- montaje

def main():
    B.limpiar_escena()
    mt = mats()

    partes = []
    partes += P.parihuela(mt, ANCHO, LARGO, Z_PARIHUELA, trabajaderas=7)
    partes += P.respiraderos(mt, ANCHO, LARGO, Z_RESP, ALTO_RESP,
                             forma='GOTICO', material="orotalla", paso_hueco=0.185)
    partes += P.faldones(mt, ANCHO, LARGO, 0.13, Z_FALDON)
    partes += P.maniguetas(mt, ANCHO, LARGO, z=0.30, material="oro")
    partes += P.llamador(mt, LARGO, z=0.30)
    partes += canasto(mt)
    partes += hachones(mt)
    partes += monte(mt)
    partes += cristo(mt)

    paso = B.unir(partes, "PasoDeMisterio")
    B.orientar(paso)
    info = gexport.informe(paso)
    print(f"[PASO] {info['triangulos']} triangulos, {info['vertices']} vertices, "
          f"{info['materiales']} materiales")
    alto = max((paso.matrix_world @ Vector(c)).z for c in paso.bound_box)
    print(f"[PASO] altura total desde la parihuela = {alto:.3f} m (objetivo 3.050)")

    if not VER:
        size = 512 if QUICK else 2048
        gbake.desplegar(paso, margen=0.004, angulo=66)
        rutas = gbake.hornear(paso, "PasoMisterio",
                              os.path.join(PROY, "Assets", "Resources", "Art", "Textures"),
                              size=size, ao_samples=8 if QUICK else 48)
        for k, v in rutas.items():
            print(f"[TEX] {k}: {os.path.basename(v)}")

        gexport.guardar_blend(os.path.join(RAIZ, "blend", "paso_misterio.blend"))
        gexport.exportar_fbx([paso], os.path.join(PROY, "Assets", "Resources", "Art", "Models",
                                                  "PasoMisterio.fbx"))
    grender.preview([paso], os.path.join(RAIZ, "previews", "paso_misterio_estudio.png"),
                    angulo=36, elevacion=12, samples=12 if QUICK else 40)
    grender.preview([paso], os.path.join(RAIZ, "previews", "paso_misterio_noche.png"),
                    angulo=10, elevacion=6, samples=12 if QUICK else 48, nocturno=True)
    print("[OK] paso de misterio terminado")


main()
