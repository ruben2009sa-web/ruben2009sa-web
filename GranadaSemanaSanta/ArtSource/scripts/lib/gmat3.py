"""
Materiales a escala real: las coordenadas son metros y ningun detalle es mas fino que un
texel del atlas. Los primeros materiales tenian trama de decimas de milimetro, y al hornear
se convertia en ruido de arena.
"""
import bpy, os
TEX = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "texturas")


class Mat:
    def __init__(s, nombre):
        s.m = bpy.data.materials.new(nombre); s.m.use_nodes = True; s.t = s.m.node_tree
        s.b = s.t.nodes["Principled BSDF"]; s.pos = s.n("ShaderNodeTexCoord").outputs["Object"]

    def n(s, tipo, **k):
        x = s.t.nodes.new(tipo)
        for a, v in k.items(): setattr(x, a, v)
        return x

    def u(s, a, b): s.t.links.new(a, b)

    def val(s, op, a, b=0.0, c=None, clamp=False):
        x = s.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b) if c is None else (a, b, c)):
            if hasattr(v, "links"): s.u(v, x.inputs[i])
            else: x.inputs[i].default_value = v
        return x.outputs[0]

    def ruido(s, porm, det=3.0, estira=(1, 1, 1), dist=0.0):
        mp = s.n("ShaderNodeMapping"); mp.inputs["Scale"].default_value = estira; s.u(s.pos, mp.inputs[0])
        x = s.n("ShaderNodeTexNoise"); s.u(mp.outputs[0], x.inputs["Vector"])
        x.inputs["Scale"].default_value = porm; x.inputs["Detail"].default_value = det; x.inputs["Distortion"].default_value = dist
        return x.outputs["Fac"]

    def rampa(s, f, a, b, desde=.3, hasta=.7):
        x = s.n("ShaderNodeValToRGB"); e = x.color_ramp.elements
        e[0].position, e[0].color, e[1].position, e[1].color = desde, (*a[:3], 1), hasta, (*b[:3], 1)
        s.u(f, x.inputs[0]); return x.outputs[0]

    def mezcla(s, f, a, b):
        x = s.n("ShaderNodeMixRGB")
        for i, v in enumerate((f, a, b)):
            if hasattr(v, "links"): s.u(v, x.inputs[i])
            else: x.inputs[i].default_value = v if i == 0 else (*v[:3], 1)
        return x.outputs[0]

    def mancha(s, c, r, borde=.25, sim=True):
        """Elipsoide suave en coordenadas del objeto; sim = tambien en el lado contrario."""
        v = s.pos
        if sim:
            q = s.n("ShaderNodeVectorMath", operation='ABSOLUTE'); sp = s.n("ShaderNodeSeparateXYZ"); s.u(v, sp.inputs[0]); s.u(v, q.inputs[0])
            sq = s.n("ShaderNodeSeparateXYZ"); s.u(q.outputs[0], sq.inputs[0]); co = s.n("ShaderNodeCombineXYZ")
            s.u(sq.outputs[0], co.inputs[0]); s.u(sp.outputs[1], co.inputs[1]); s.u(sp.outputs[2], co.inputs[2]); v = co.outputs[0]
        a = s.n("ShaderNodeVectorMath", operation='SUBTRACT'); s.u(v, a.inputs[0]); a.inputs[1].default_value = c
        d = s.n("ShaderNodeVectorMath", operation='DIVIDE'); s.u(a.outputs[0], d.inputs[0]); d.inputs[1].default_value = r
        l = s.n("ShaderNodeVectorMath", operation='LENGTH'); s.u(d.outputs[0], l.inputs[0])
        x = s.n("ShaderNodeMapRange", clamp=True); s.u(l.outputs["Value"], x.inputs[0])
        for i, k in enumerate((1 - borde, 1 + borde, 1, 0)): x.inputs[i + 1].default_value = k
        return x.outputs[0]

    def franja(s, eje, a, b, borde=.004):
        sp = s.n("ShaderNodeSeparateXYZ"); s.u(s.pos, sp.inputs[0]); z = sp.outputs["XYZ".index(eje)]
        def paso(u, sg):
            x = s.n("ShaderNodeMapRange", clamp=True); s.u(z, x.inputs[0])
            for i, k in enumerate((u - borde, u + borde, 0 if sg else 1, 1 if sg else 0)): x.inputs[i+1].default_value = k
            return x.outputs[0]
        return s.val('MULTIPLY', paso(a, 1), paso(b, 0))

    def dibujo(s, archivo, metros=.5):
        """Imagen de relieve en proyeccion de caja, repetida cada `metros`."""
        im = bpy.data.images.load(os.path.join(TEX, archivo), check_existing=True); im.colorspace_settings.name = 'Non-Color'
        mp = s.n("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1/metros,)*3; s.u(s.pos, mp.inputs[0])
        x = s.n("ShaderNodeTexImage", image=im, projection='BOX', projection_blend=.15); s.u(mp.outputs[0], x.inputs[0])
        return x.outputs[0]

    def fin(s, color, rug=.7, metal=0.0, relieve=None, dist=.002, luz=None):
        for k, v in (("Base Color", color), ("Roughness", rug), ("Metallic", metal)):
            if hasattr(v, "links"): s.u(v, s.b.inputs[k])
            else: s.b.inputs[k].default_value = (*v[:3], 1) if k == "Base Color" else v
        if relieve is not None:
            b = s.n("ShaderNodeBump"); b.inputs["Strength"].default_value = 1; b.inputs["Distance"].default_value = dist
            s.u(relieve, b.inputs["Height"]); s.u(b.outputs[0], s.b.inputs["Normal"])
        if luz:
            s.m["luz"] = list(luz); s.b.inputs["Emission Color"].default_value = (*luz, 1); s.b.inputs["Emission Strength"].default_value = 3
        return s.m


mul = lambda c, k: tuple(min(1, x * k) for x in c)


def tejido(nombre, color, rug=.82, arruga=.004, marcas=()):
    """marcas: [(mascara(Mat) -> factor, color)] pintadas encima, p. ej. camisa bajo la solapa."""
    m = Mat(nombre)
    g = m.ruido(5, 3); f = m.ruido(16, 2, (1, 1, .45), .6)
    c = m.mezcla(m.val('MULTIPLY', f, .35), m.rampa(g, mul(color, .74), mul(color, 1.15)), mul(color, .55))
    for mk, col in marcas: c = m.mezcla(mk(m), c, col)
    fino = m.ruido(220, 1)
    return m.fin(c, rug, 0, m.val('ADD', f, m.val('MULTIPLY', fino, .12)), arruga)


def piel(nombre="PielH", tono=(.62, .39, .27), c=(0, -.006, 1.625), barba=0.0, labio=(.45, .16, .13), ojo=(.10, .055, .03), ceja=(.05, .03, .02), cerrado=False):
    m = Mat(nombre); x, y, z = c
    col = m.rampa(m.ruido(22, 3), mul(tono, .86), mul(tono, 1.10))
    P = lambda dx, dz, rx, rz, b=.3, sim=True: m.mancha((x + dx, y - .085, z + dz), (rx, .05, rz), b, sim)
    col = m.mezcla(m.val('MULTIPLY', P(.042, -.030, .022, .020, .8), .45), col, mul((tono[0], tono[1]*.72, tono[2]*.68), 1.0))
    if barba: col = m.mezcla(m.val('MULTIPLY', P(0, -.075, .062, .042, .45, False), barba), col, mul(ceja, 1.6))
    col = m.mezcla(m.val('MULTIPLY', P(.031, .008, .019, .012, .6), .5), col, mul(tono, .55))
    col = m.mezcla(m.val('MULTIPLY', P(0, -.0595, .021, .0095, .35, False), .75), col, labio)
    col = m.mezcla(m.val('MULTIPLY', P(0, -.0595, .021, .0012, .5, False), .8), col, (.12, .03, .03))
    col = m.mezcla(P(.031, .007, .0135, .0058, .18), col, (.02, .012, .01))     # pestanas
    if cerrado:      # el parpado cubre todo menos la linea de pestanas
        col = m.mezcla(P(.031, .0088, .0145, .0062, .25), col, mul(tono, .72))
    else:
        col = m.mezcla(P(.031, .0062, .0118, .0044, .15), col, (.72, .68, .64))
        col = m.mezcla(P(.031, .0068, .0048, .0052, .15), col, ojo)
        col = m.mezcla(P(.031, .0068, .0022, .0024, .2), col, (.01, .01, .01))
    col = m.mezcla(m.val('MULTIPLY', P(.030, .0245, .018, .0036, .5), .85), col, ceja)
    return m.fin(col, .52, 0, m.ruido(140, 2), .0006)


def cabello(nombre, color):
    m = Mat(nombre); h = m.ruido(60, 3, (1, 1, .12), .4)
    return m.fin(m.rampa(h, mul(color, .45), mul(color, 1.6)), .48, 0, h, .004)


def liso(nombre, color, rug=.5, metal=0.0, luz=None, rel=.0006):
    m = Mat(nombre); g = m.ruido(18, 3)
    return m.fin(m.rampa(g, mul(color, .82), mul(color, 1.1)), rug, metal, m.ruido(90, 2), rel, luz)


LLAMA = (1.0, .55, .16)
def llama(nombre="Llama3"): return liso(nombre, (1, .62, .22), .9, 0, LLAMA)


# ------------------------------------------------------------------ paso
def oro(nombre="Oro", metros=None):
    m = Mat(nombre); g = m.ruido(9, 3)
    if not metros: return m.fin(m.rampa(g, (.62, .38, .10), (.86, .58, .20)), .27, 1.0, m.ruido(45, 2), .0008)
    h = m.dibujo("talla.png", metros); f = m.val('SUBTRACT', .50, m.val('MULTIPLY', h, .28))
    return m.fin(m.mezcla(m.val('MULTIPLY', h, 1.0, clamp=True), (.27, .13, .03), m.rampa(g, (.70, .44, .12), (.90, .62, .22))), f, 1.0, h, .012 * metros / .4)


def plata(nombre="Plata", metros=None):
    m = Mat(nombre); g = m.ruido(8, 3)
    c = m.rampa(g, (.60, .60, .62), (.86, .86, .88))
    if not metros: return m.fin(c, .24, 1.0, m.ruido(40, 2), .0006)
    h = m.dibujo("talla.png", metros)
    return m.fin(m.mezcla(h, (.20, .20, .22), c), .30, 1.0, h, .010)


def terciopelo(nombre, color):
    m = Mat(nombre); f = m.ruido(3.5, 3)
    return m.fin(m.rampa(f, mul(color, .60), mul(color, 1.25)), .90, 0, m.ruido(180, 1), .0006)


def bordado(nombre, fondo, metros=.5, hilo=(.80, .54, .17)):
    m = Mat(nombre); h = m.dibujo("bordado.png", metros); k = m.val('MULTIPLY', m.val('SUBTRACT', h, .12), 6, clamp=True)
    f = m.ruido(4, 3); base_ = m.rampa(f, mul(fondo, .65), mul(fondo, 1.2))
    hc = m.mezcla(h, mul(hilo, .42), hilo)
    return m.fin(m.mezcla(k, base_, hc), m.val('SUBTRACT', .90, m.val('MULTIPLY', k, .50)), m.val('MULTIPLY', k, .9), h, .006)


def piel_en(nombre, matriz, tono, **k):
    """Piel con el rostro pintado, para una cabeza colocada con `matriz`."""
    global Mat
    loc, rot, esc = matriz.decompose(); orig = Mat
    class Colocado(orig):
        def __init__(s, n):
            orig.__init__(s, n); mp = s.n("ShaderNodeMapping", vector_type='TEXTURE'); s.u(s.pos, mp.inputs["Vector"])
            mp.inputs["Location"].default_value = loc; mp.inputs["Rotation"].default_value = rot.to_euler(); mp.inputs["Scale"].default_value = esc
            s.pos = mp.outputs[0]
    Mat = Colocado
    try: return piel(nombre, tono, (0, 0, 0), **k)
    finally: Mat = orig
