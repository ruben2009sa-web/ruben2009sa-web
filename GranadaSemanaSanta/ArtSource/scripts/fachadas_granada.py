"""
FACHADAS DE GRANADA — kit de edificios modulares.

    blender --background --python ArtSource/scripts/fachadas_granada.py -- [--quick]

Cuatro tipos de casa que cubren lo que se ve desde el recorrido: la casa baja
encalada con rejas de la Carrera del Darro, la casa de balcones de Reyes
Catolicos, el edificio decimononico de Gran Via y la casa con mirador.

Cada tipo se modela con huecos de verdad (booleanas), balcones de forja,
zocalo, cornisa y tejado de teja, y sale con su propio atlas PBR.

El origen de cada modelo esta en el CENTRO DE LA FACHADA a nivel de calle, con
la fachada mirando a -Y (que en Unity es +Z). Asi el generador de ciudad solo
tiene que colocarlos sobre el eje real de la calle y girarlos.
"""
import bpy, sys, os, math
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


def mats(color_muro):
    return {
        "cristal": M3.liso("CristalV", (.018, .024, .035), .08), "ventana_luz": M3.liso("CristalLuz", (.80, .52, .24), .3, 0, (.62, .33, .10)),
        "postigo": M3.liso("Postigo", (.05, .085, .06), .6),
        "piedra":  M.piedra("PiedraFachada", color=(0.72, 0.68, 0.58)),
        "muro":    M.enfoscado("MuroFachada", color=color_muro),
        "teja":    M.teja(),
        "madera":  M.madera("MaderaCarpinteria", color=(0.17, 0.10, 0.06)),
        "hierro":  M.hierro(),
        "vidrio":  M.vidrio(),
    }


def balcon(ancho, name, mt, vuelo=0.52, barrotes=None):
    """Balcon de forja: losa de piedra y baranda de barrotes con pasamanos."""
    piezas = []
    bpy.ops.mesh.primitive_cube_add(size=1)
    losa = bpy.context.active_object
    losa.name = name + "_losa"
    losa.scale = (ancho + 0.34, vuelo, 0.09)
    losa.location = (0, -vuelo * 0.5, 0)
    bpy.ops.object.transform_apply(scale=True, location=True)
    B.bisel(losa, 0.012, 1)
    B.asignar_material(losa, mt["piedra"])
    piezas.append(losa)

    n = barrotes or max(6, int((ancho + 0.3) / 0.11))
    barras = []
    for i in range(n):
        x = (i / (n - 1) - 0.5) * (ancho + 0.28)
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.011, depth=0.92)
        b = bpy.context.active_object
        b.location = (x, -vuelo + 0.07, 0.50)
        bpy.ops.object.transform_apply(location=True)
        barras.append(b)
    for sx in (-1, 1):
        for d in range(2):
            bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.011, depth=vuelo - 0.12)
            b = bpy.context.active_object
            b.rotation_euler = (math.radians(90), 0, 0)
            b.location = (sx * (ancho + 0.28) * 0.5, -vuelo * 0.5 - 0.02, 0.18 + d * 0.64)
            bpy.ops.object.select_all(action='DESELECT')
            b.select_set(True)
            bpy.context.view_layer.objects.active = b
            bpy.ops.object.transform_apply(rotation=True, location=True)
            barras.append(b)
    for z in (0.14, 0.94):
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.015, depth=ancho + 0.30)
        b = bpy.context.active_object
        b.rotation_euler = (0, math.radians(90), 0)
        b.location = (0, -vuelo + 0.07, z)
        bpy.ops.object.select_all(action='DESELECT')
        b.select_set(True)
        bpy.context.view_layer.objects.active = b
        bpy.ops.object.transform_apply(rotation=True, location=True)
        barras.append(b)
    reja = B.unir(barras, name + "_baranda")
    B.asignar_material(reja, mt["hierro"])
    piezas.append(reja)
    return piezas


def edificio(nombre, ancho, fondo, plantas, alto_planta, mt,
             estilo="balcones", alto_bajo=4.0, tejado_dos_aguas=False):
    partes = []
    alto = alto_bajo + (plantas - 1) * alto_planta
    hw = ancho * 0.5
    hd = fondo * 0.5
    planta = [(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)]

    # cuerpo
    cuerpo = A.prisma(planta, 0.0, alto, nombre + "_cuerpo", tapa=True, suelo=True)
    B.asignar_material(cuerpo, mt["muro"])

    huecos_info = []

    # --- planta baja: portal y, segun estilo, comercio ---
    portal_ancho, portal_alto = 1.55, 2.95
    h = A.hueco_arco(portal_ancho, portal_alto, fondo * 1.2, nombre + "_hportal") \
        if estilo in ("encalada", "mirador") else \
        A.hueco_rect(portal_ancho, portal_alto, fondo * 1.2, nombre + "_hportal")
    if estilo not in ("encalada", "mirador"):
        h.location = (0, 0, portal_alto * 0.5)
        bpy.ops.object.transform_apply(location=True)
    h.location = (-hw * 0.45, -hd, 0.0)
    B.aplicar_en(h)
    B.recortar(cuerpo, h)

    # --- huecos por planta ---
    vanos = max(2, int(ancho / 2.45))
    for p in range(plantas):
        z = alto_bajo + (p - 1) * alto_planta + (0.95 if p == 0 else 0.0)
        if p == 0:
            z = 1.05
        for v in range(vanos):
            x = (v + 0.5) / vanos * ancho - hw
            if p == 0 and abs(x - (-hw * 0.45)) < 1.4:
                continue
            if p == 0:
                ancho_v, alto_v = 1.05, 1.95
            elif estilo == "decimononico":
                ancho_v, alto_v = 1.15, 2.30
            else:
                ancho_v, alto_v = 1.00, 2.15
            hv = A.hueco_rect(ancho_v, alto_v, fondo * 1.2, f"{nombre}_h{p}_{v}")
            hv.location = (x, -hd, z + alto_v * 0.5)
            B.aplicar_en(hv)
            B.recortar(cuerpo, hv)
            huecos_info.append((x, z, ancho_v, alto_v, p))
    partes.append(cuerpo)

    # --- vestir los huecos ---
    for (x, z, ancho_v, alto_v, p) in huecos_info:
        piezas = A.ventana(ancho_v, alto_v, fondo, f"{nombre}_v{p}_{x:.1f}",
                           reja=(p == 0 and estilo == "encalada"), mt=mt,
                           mat_piedra="piedra", mat_hierro="hierro", mat_madera="madera",
                           encendida=(int(x * 7.3 + p * 5 + 100) % 10) < 3,
                           postigos=(estilo in ("encalada", "mirador") and p >= 1))
        g = B.unir(piezas, f"{nombre}_ventana_{p}_{x:.2f}")
        g.location = (x, -hd + fondo * 0.5, z)
        B.aplicar_en(g)
        partes.append(g)

        con_balcon = (estilo == "balcones" and p >= 1) or \
                     (estilo == "decimononico" and p in (1, 2)) or \
                     (estilo == "mirador" and p == 1)
        if con_balcon:
            piezas = balcon(ancho_v, f"{nombre}_b{p}_{x:.1f}", mt,
                            vuelo=0.46 if estilo != "decimononico" else 0.60)
            g = B.unir(piezas, f"{nombre}_balcon_{p}_{x:.2f}")
            g.location = (x, -hd, z - 0.06)
            B.aplicar_en(g)
            partes.append(g)

    # --- portal vestido ---
    bpy.ops.mesh.primitive_cube_add(size=1)
    hoja = bpy.context.active_object
    hoja.name = nombre + "_portal"
    hoja.scale = (portal_ancho - 0.06, 0.10, portal_alto - 0.05)
    hoja.location = (-hw * 0.45, -hd + 0.14, (portal_alto - 0.05) * 0.5)
    bpy.ops.object.transform_apply(scale=True, location=True)
    B.asignar_material(hoja, mt["madera"])
    partes.append(hoja)

    # --- zocalo, impostas y cornisa ---
    zoc = A.moldura_poligono(planta, [(0.0, 0.0), (0.09, 0.0), (0.09, 0.95),
                                      (0.03, 1.02), (0.0, 1.04)], 0.0, nombre + "_zocalo")
    B.asignar_material(zoc, mt["piedra"])
    partes.append(zoc)

    for p in range(1, plantas):
        z = alto_bajo + (p - 1) * alto_planta - 0.22
        imp = A.moldura_poligono(planta, [(0.0, 0.0), (0.07, 0.02), (0.09, 0.08),
                                          (0.05, 0.13), (0.0, 0.15)], z,
                                 f"{nombre}_imposta_{p}")
        B.asignar_material(imp, mt["piedra"])
        partes.append(imp)

    cor = A.moldura_poligono(planta, [(0.0, 0.0), (0.12, 0.04), (0.28, 0.14),
                                      (0.32, 0.26), (0.16, 0.34), (0.0, 0.38)],
                             alto - 0.44, nombre + "_cornisa")
    B.asignar_material(cor, mt["piedra"])
    partes.append(cor)

    # --- cubierta ---
    if tejado_dos_aguas:
        cumbre = alto + 1.9
        verts = [(-hw - 0.5, -hd - 0.5, alto), (hw + 0.5, -hd - 0.5, alto),
                 (hw + 0.5, hd + 0.5, alto), (-hw - 0.5, hd + 0.5, alto),
                 (-hw - 0.5, 0.0, cumbre), (hw + 0.5, 0.0, cumbre)]
        faces = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (3, 2, 1, 0)]
        cub = B.nuevo_objeto(nombre + "_tejado", verts, faces)
    else:
        cub = A.tejado(planta, alto, 2.1, alero=0.52, name=nombre + "_tejado")
    B.asignar_material(cub, mt["teja"])
    partes.append(cub)

    if estilo == "mirador":
        # cierro de madera de la ultima planta: antepecho de cuarterones, cristales con
        # montantes y travesanos, cornisa y mensulas
        z0 = alto_bajo + (plantas - 2) * alto_planta + 0.05
        an, al, xc, yc, f = ancho * .44, alto_planta - .35, hw * .28, -hd - .40, .85
        def pieza(sc, loc, m, b=0):
            bpy.ops.mesh.primitive_cube_add(size=1); c = bpy.context.active_object
            c.scale = sc; c.location = (xc + loc[0], yc + loc[1], z0 + loc[2]); B.aplicar_en(c)
            if b: B.bisel(c, b, 1)
            B.asignar_material(c, mt[m]); partes.append(c)
        pieza((an - .08, f - .08, al - .1), (0, 0, al * .5), "ventana_luz")
        pieza((an, f, .80), (0, 0, .40), "postigo")
        for z, h, v in ((.02, .14, .10), (.80, .09, .05), (al * .74, .06, .02), (al, .20, .16)): pieza((an + v, f + v, h), (0, 0, z), "postigo", .02)
        n = max(4, round(an / .62))
        for k in range(n + 1):
            pieza((.075, .06, al), (-an * .5 + an * k / n, -f * .5, al * .5), "postigo")
            if k < n: pieza((an / n * .62, .05, .46), (-an * .5 + an * (k + .5) / n, -f * .5, .40), "postigo", .015)
        for s in (-1, 1):
            for y in (-f * .5, 0): pieza((.06, .075, al), (s * an * .5, y, al * .5), "postigo")
            pieza((.16, .60, .34), (s * an * .34, .10, -.20), "piedra", .03)

    casa = B.unir(partes, nombre)
    B.orientar(casa)
    return casa


TIPOS = [
    # nombre,                ancho, fondo, plantas, alto_planta, estilo,         color muro,          dos aguas
    ("FachadaDarro",          9.0,  11.0, 3, 3.05, "encalada",     (0.88, 0.86, 0.80), True),
    ("FachadaReyesCatolicos", 11.5, 14.0, 5, 3.15, "balcones",     (0.80, 0.73, 0.60), False),
    ("FachadaGranVia",        13.0, 15.0, 6, 3.35, "decimononico", (0.74, 0.70, 0.63), False),
    ("FachadaMirador",        10.0, 12.0, 4, 3.10, "mirador",      (0.84, 0.78, 0.66), True),
]


def main():
    size = 512 if QUICK else 1024
    resumen = []
    for (nombre, ancho, fondo, plantas, alto_planta, estilo, color, dos_aguas) in [t for t in TIPOS if t[0] in sys.argv or not any(u[0] in sys.argv for u in TIPOS)]:
        B.limpiar_escena()
        mt = mats(color)
        obj = edificio(nombre, ancho, fondo, plantas, alto_planta, mt,
                       estilo=estilo, tejado_dos_aguas=dos_aguas)
        info = gexport.informe(obj)
        alto = max((obj.matrix_world @ Vector(c)).z for c in obj.bound_box)
        print(f"[{nombre}] {info['triangulos']} tri, {ancho:.1f}x{fondo:.1f} m, "
              f"{plantas} plantas, {alto:.1f} m de alto")
        resumen.append((nombre, ancho, fondo, alto, info['triangulos']))

        if not VER:
            gbake.desplegar(obj, margen=0.004, angulo=66)
            gbake.hornear(obj, nombre, os.path.join(PROY, "Assets", "Resources", "Art", "Textures"),
                          size=size, ao_samples=6 if QUICK else 28)
            gexport.guardar_blend(os.path.join(RAIZ, "blend", nombre.lower() + ".blend"))
            gexport.exportar_fbx(gexport.con_lod(obj, nombre), os.path.join(PROY, "Assets", "Resources", "Art", "Models",
                                                     nombre + ".fbx"))
        grender.preview([obj], os.path.join(RAIZ, "previews", "fachadas",
                                            nombre + ".png"),
                        angulo=28, elevacion=10, size=(620, 760),
                        samples=30)
    print("[OK] fachadas terminadas")
    for r in resumen:
        print("   ", r)


main()
