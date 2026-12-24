"""
Figuras humanas por secciones.

Cada parte (torso, manga, pernera, dedo...) es un tubo de secciones elipticas. Asi se
conocen de antemano sus UV y el hueso de cada vertice: los pesos se calculan, no se
adivinan, y nada se estira en laminas al andar. La figura mira a -Y; su izquierda es +X.
"""
import bpy, math
from mathutils import Vector as V

S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(max(0.0, min(1.0, (x - a) / (b - a))))


class Figura:
    def __init__(self):
        self.v, self.f, self.m, self.uv, self.w, self.mats, self.den = [], [], [], [], [], [], []

    def _mat(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)

    def rejilla(self, filas, mat, peso, uvs, cerrado=True, tapas=(True, True), densidad=1.0):
        """filas: lista de anillos de puntos. uvs(i, j) en metros. densidad: resolucion relativa."""
        if not cerrado:
            # Una tela suelta se hace con grueso: Unity no dibuja las caras por detras.
            n0, F0, u0 = len(filas[0]), [[V(p) for p in a] for a in filas], uvs
            def nor(i, j):
                a = F0[min(i+1, len(F0)-1)][j] - F0[max(i-1, 0)][j]; b = F0[i][min(j+1, n0-1)] - F0[i][max(j-1, 0)]
                c = a.cross(b); return c.normalized() if c.length > 1e-9 else V((0, 0, 0))
            filas = []
            for i, a in enumerate(F0):
                g = .003 if len(F0) == 2 else 0.0 if i in (0, len(F0) - 1) else .004
                filas.append(a + [a[j] + nor(i, j) * g for j in range(n0 - 1, -1, -1)])
            def uvs(i, j):
                if j < n0: return u0(i, j)
                w, k = u0(i, n0 - 1)[0], max(0, 2 * n0 - 1 - j)
                return (2 * w - u0(i, k)[0] + .002 * (2 if j == 2 * n0 else 1), u0(i, n0 - 1)[1])
            cerrado, tapas = True, (False, False)
        b, n, k = len(self.v), len(filas[0]), self._mat(mat)
        for a in filas:
            for p in a:
                self.v.append(V(p)); self.w.append(peso(V(p)))
        for i in range(len(filas) - 1):
            for j in range(n if cerrado else n - 1):
                q = (j + 1) % n
                self.f.append((b + i*n + j, b + i*n + q, b + (i+1)*n + q, b + (i+1)*n + j))
                self.uv.append([uvs(i, j), uvs(i, j+1), uvs(i+1, j+1), uvs(i+1, j)])
                self.m.append(k); self.den.append(densidad)
        for fin, si in zip((0, len(filas) - 1), tapas):
            if si and cerrado:
                idx = [b + fin*n + j for j in range(n)]
                if fin == 0: idx.reverse()
                c = sum((self.v[i] for i in idx), V()) / n
                self.f.append(tuple(idx)); self.m.append(k); self.den.append(densidad)
                e1 = (self.v[idx[0]] - c); e1 = e1.normalized() if e1.length > 1e-6 else V((1, 0, 0))
                e2 = max(((self.v[i] - c) - e1 * (self.v[i] - c).dot(e1) for i in idx), key=lambda x: x.length)
                e2 = e2.normalized() if e2.length > 1e-6 else V((0, 1, 0))
                self.uv.append([((self.v[i]-c).dot(e1), (self.v[i]-c).dot(e2)) for i in idx])

    def tubo(self, secc, mat, peso, n=14, tapas=(True, True), arriba=None, pliegue=None, densidad=1.0, eje=None, doble=False):
        """secc: [(centro, rx, ry), ...]; rx va hacia 'arriba' x direccion (el ancho)."""
        cs = [V(s[0]) for s in secc]
        filas, largo, per = [], [0.0], []
        ref = V(arriba or (0, -1, 0))
        for i, (c, rx, ry) in enumerate(secc):
            d = cs[min(i+1, len(cs)-1)] - cs[max(i-1, 0)]
            if eje: d = V(eje)
            d = (d if d.length > 1e-5 else cs[-1] - cs[0]).normalized()
            y = (ref - d * ref.dot(d)).normalized(); x = y.cross(d)
            an = []
            for j in range(n):
                a = 2 * math.pi * j / n
                k = 1.0 + (pliegue(a, i / (len(secc)-1)) if pliegue else 0.0)
                an.append(cs[i] + x * math.cos(a) * rx * k + y * math.sin(a) * ry * k)
            filas.append(an); per.append(math.pi * (rx + ry))
            if i: largo.append(largo[-1] + (cs[i] - cs[i-1]).length + abs(secc[i][1] - secc[i-1][1]) * 0.5)
        ancho = max(per)
        if doble:       # volante o puno abierto: se cierra por dentro para que tenga reves
            for i in range(len(filas) - 1, -1, -1):
                filas.append([cs[i] + (p - cs[i]) * .95 for p in filas[i]])
            filas.append(list(filas[0]))
            for i in range(len(secc) + 1): largo.append(largo[-1] + .02)
        # sentido de las caras hacia fuera
        self.rejilla(filas, mat, peso,
                     lambda i, j: (j / n * ancho, largo[i]), tapas=tapas, densidad=densidad)

    def objeto(self, nombre):
        me = bpy.data.meshes.new(nombre)
        me.from_pydata([tuple(p) for p in self.v], [], self.f)
        for m in self.mats: me.materials.append(m)
        uv = me.uv_layers.new(name="UVMap")
        for p, k, c in zip(me.polygons, self.m, self.uv):
            p.material_index = k; p.use_smooth = True
            for li, u in zip(p.loop_indices, c): uv.data[li].uv = u
        o = bpy.data.objects.new(nombre, me); bpy.context.collection.objects.link(o)
        for i, w in enumerate(self.w):
            t = sum(w.values())
            for h, x in w.items():
                g = o.vertex_groups.get(h) or o.vertex_groups.new(name=h)
                g.add([i], x / t, 'REPLACE')
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True); bpy.context.view_layer.objects.active = o
        me["n"] = 1
        # islas en el atlas, con mas resolucion donde se pida (la cara)
        for p, d in zip(me.polygons, self.den):
            if d != 1.0:
                for li in p.loop_indices: uv.data[li].uv *= d
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(rotate=True, margin=0.004)
        bpy.ops.object.mode_set(mode='OBJECT')
        me.use_auto_smooth = True; me.auto_smooth_angle = math.radians(62)
        return o


# ------------------------------------------------------------------ cabeza

def cabeza(F, c, piel, peso, ancho=1.0, giro=0.0, n=30, m=22):
    """Cabeza con craneo, cuencas, nariz, labios, menton y orejas. c = centro del craneo."""
    c = V(c)
    def punto(a, b, extra=0.0):
        # a: vuelta (0 = frente), b: -1 (barbilla) .. 1 (coronilla)
        lat = b * math.pi / 2
        x, y, z = math.sin(a) * math.cos(lat), -math.cos(a) * math.cos(lat), math.sin(lat)
        fr = max(0.0, -y)
        X, Y, Z = x * 0.076 * ancho, y * 0.096, z * 0.122
        abajo = S(0.05, -0.95, z)
        X *= 1 - 0.30 * abajo; Y *= 1 - (0.34 * abajo if y > 0 else 0.10 * abajo)
        if y > 0: Y *= 1.06 - 0.08 * abajo
        g = lambda x0, z0, sx, sz: math.exp(-((abs(X) - x0) / sx) ** 2 - ((Z - z0) / sz) ** 2)
        if fr > 0.12:
            d = 0.0
            d += 0.0165 * g(0, -0.025, 0.0100, 0.0135) + 0.0105 * g(0, -0.004, 0.0080, 0.020)   # nariz
            d += 0.005 * g(0.011, -0.030, 0.007, 0.007)                                      # aletas
            d -= 0.0095 * g(0.031, 0.006, 0.014, 0.010)                                      # cuencas
            d += 0.0050 * g(0.026, 0.024, 0.022, 0.007)                                      # cejas
            d += 0.0035 * g(0.043, -0.022, 0.014, 0.015)                                     # pomulos
            d += 0.0055 * g(0, -0.054, 0.018, 0.0055) + 0.0055 * g(0, -0.065, 0.015, 0.0055) # labios
            d -= 0.0035 * g(0, -0.0595, 0.020, 0.0022)
            d += 0.0070 * g(0, -0.092, 0.018, 0.013)                                         # menton
            Y -= d
        k = 1 + extra
        p = V((X * k, Y * k, Z * k))
        if giro:
            co, se = math.cos(giro), math.sin(giro)
            p = V((p.x, p.y * co - p.z * se, p.y * se + p.z * co))
        return c + p
    # mas densidad de malla en la cara
    def vuelta(j):
        t = j / n * 2 * math.pi - math.pi
        return t - 0.52 * math.sin(t)
    lat = [-0.985 + 1.97 * i / (m - 1) for i in range(m)]
    filas = [[punto(vuelta(j), b) for j in range(n)] for b in lat]
    F.rejilla(filas, piel, peso, lambda i, j: (j / n * 0.52, i / (m - 1) * 0.30), densidad=1.9)
    for s in (-1, 1):
        o = punto(s * math.pi / 2, -0.05)
        F.tubo([(o + V((s*0.000, 0.004, 0.026)), .004, .009), (o + V((s*.009, .010, .022)), .006, .015),
                (o + V((s*.012, .008, .000)), .006, .015), (o + V((s*.004, .002, -.026)), .004, .007)],
               piel, peso, n=8, arriba=(0, 1, 0))
    return punto


def pelo(F, punto, mat, peso, largo=0.0, entradas=0.0, n=30, m=16):
    """Casco de pelo sobre el mismo craneo, con linea de nacimiento; largo = melena en metros."""
    filas = []
    for i in range(m):
        an = []
        for j in range(n):
            a = j / n * 2 * math.pi - math.pi
            fr = S(1.75, 0.9, abs(a))
            bajo = -0.42 * (1 - fr) + (0.40 + entradas * abs(math.sin(a * 2.2))) * fr
            b = bajo + (0.985 - bajo) * i / (m - 1)
            g = 0.10 + 0.03 * math.sin(a * 11 + i) * (1 - i / m)
            an.append(punto(a, b, g * S(0, 0.16, i / (m - 1)) + 0.012))
        filas.append(an)
    F.rejilla(filas, mat, peso, lambda i, j: (j / n * 0.5, i / (m - 1) * 0.2), tapas=(False, True))
    if largo:
        filas = []
        for i in range(9):
            t = i / 8
            an = []
            for j in range(18):
                a = math.radians(68) + math.radians(224) * j / 17
                p = punto(a, 0.12 - 0.5 * min(1, t * 1.4), 0.15)
                an.append(p + V((0, 0.012 * math.sin(t * 3), -largo * t * 0.8)) + V((0.004 * math.sin(j * 2.1 + t * 5), 0, 0)))
            filas.append(an)
        F.rejilla(filas, mat, peso, lambda i, j: (j / 17 * 0.4, i / 8 * (largo + .1)), cerrado=False)


# ------------------------------------------------------------------ miembros

def mano(F, muneca, dir, palma, lado, mat, hueso, cerrada=0.35, r=1.0):
    """Mano con cuatro dedos y pulgar. palma = hacia donde mira la palma."""
    d = V(dir).normalized(); p = V(palma); p = (p - d * p.dot(d)).normalized(); t = d.cross(p) * lado
    w = lambda _: {hueso: 1.0}
    o = V(muneca)
    F.tubo([(o - d*.02, .027*r, .020*r), (o + d*.02, .032*r, .018*r), (o + d*.06, .041*r, .016*r), (o + d*.092, .040*r, .012*r)],
           mat, w, n=10, arriba=p)
    for k in range(4):
        q = o + d * .088 + t * (.029 - .0195 * k) * r
        L = (.066, .076, .071, .056)[k] * r
        ang, pts = 0.0, [(q - d * .012, .0092 * r, .0088 * r)]
        for s in range(3):
            ang += cerrada * (1.15 if s else 0.9)
            q = q + (d * math.cos(ang) + p * math.sin(ang)) * L / 3 * 1.25
            pts.append((q, (.0088 - .0012 * s) * r, (.0082 - .0012 * s) * r))
        F.tubo(pts, mat, w, n=6, arriba=p)
    q = o + d * .022 + t * .026 * r
    pts = [(q, .013*r, .012*r)]
    for s in range(3):
        q = q + (d * (.75 - .1*s) + t * (.62 - .35 * s) + p * (.25 + .5 * s * cerrada * 2)).normalized() * .027 * r
        pts.append((q, (.0115 - .0015*s)*r, (.0105 - .0015*s)*r))
    F.tubo(pts, mat, w, n=7, arriba=p)


def brazo(F, H, E, W, lado, manga, ancho=1.0, boca=None):
    """Manga continua hombro-codo-muneca. boca = radio de la bocamanga."""
    H, E, W = V(H), V(E), V(W)
    b = boca or .036 * ancho
    u, l = lado + "UpperArm", lado + "LowerArm"
    nU, nL = (E - H), (W - E)
    sg = 1 if lado == "Left" else -1
    pts = [(H + V((-.095 * sg, .004, .018)), .044 * ancho, .034), (H + V((-.045 * sg, .002, .022)), .056 * ancho, .046),
           (H + V((-.008 * sg, 0, .006)) + nU * .03, .062 * ancho, .054)]
    for t, r in ((.20, .060), (.38, .056), (.62, .051), (.84, .047)):
        pts.append((H + nU * t, r * ancho, r * ancho * 1.02))
    pts.append((E + (nU.normalized() - nL.normalized()) * .010, .048 * ancho, .050 * ancho))
    for t, k in ((.16, 0.1), (.45, .45), (.75, .8), (.97, 1.0)):
        r = .047 * ancho * (1 - k) + b * k
        pts.append((E + nL * t, r, r))
    pts.append((W - nL.normalized() * .012, b * .82, b * .82))
    eje = nU.normalized() + nL.normalized()
    def peso(p):
        k = S(-.045, .045, (p - E).dot(eje.normalized()))
        h = max(S(.09, -.03, (p - H).dot(nU.normalized())) * .6, S(.02, .07, (H.x - p.x) * sg))
        return {u: (1 - k) * (1 - h) + 1e-4, l: k + 1e-4, "Chest": h * (1 - k) + 1e-4}
    F.tubo(pts, manga, peso, n=12, arriba=(0, -1, .01),
           pliegue=lambda a, t: .035 * math.sin(a * 3 + t * 19) * math.exp(-((t - .52) / .17) ** 2) + .012 * math.sin(a * 2 + t * 30))


def pierna(F, lado, x, mat, cad=.93, rod=.49, tob=.085, r=1.0, boca=.060, hasta=None):
    s = 1 if lado == "Left" else -1
    fin = hasta or .035
    u, l = lado + "UpperLeg", lado + "LowerLeg"
    pts = []
    for z, rx in ((cad + .015, .066), (cad - .06, .076), (cad - .16, .081), (rod + .16, .075), (rod + .05, .066),
                  (rod - .02, .063), (rod - .11, .064), (.24, boca * 1.02), (.14, boca), (fin + .02, boca * 1.04), (fin, boca)):
        if z < fin: continue
        t = (cad - z) / cad
        pts.append((V((x * s * (1 + .10 * t), .012 * math.sin(t * 3.0), z)), rx * r, rx * r * 1.08))
    def peso(p):
        k = S(rod + .06, rod - .06, p.z); h = S(cad - .10, cad + .03, p.z) * .5
        return {u: (1 - k) * (1 - h) + 1e-4, l: k + 1e-4, "Hips": h + 1e-4}
    F.tubo(pts, mat, peso, n=14, arriba=(0, -1, 0),
           pliegue=lambda a, t: .028 * math.sin(a * 2 + t * 26) * (math.exp(-((t-.5)/.12)**2) + .9 * S(.78, .98, t)))


def zapato(F, lado, x, mat, suela):
    s = 1 if lado == "Left" else -1
    w = lambda p: {lado + "Foot": 1.0}
    o = V((x * s * 1.10, 0, 0))
    F.tubo([(o + V((0, .062, .042)), .026, .030), (o + V((0, .045, .050)), .037, .046), (o + V((0, .0, .052)), .040, .050),
            (o + V((0, -.05, .042)), .042, .038), (o + V((0, -.11, .032)), .046, .027), (o + V((0, -.16, .026)), .038, .020),
            (o + V((0, -.187, .022)), .018, .012)], mat, w, n=12, arriba=(0, 0, 1))
    F.tubo([(o + V((0, .078, .008)), .024, .008), (o + V((0, .05, .008)), .040, .009), (o + V((0, -.04, .008)), .040, .009),
            (o + V((0, -.11, .008)), .049, .009), (o + V((0, -.17, .009)), .038, .008), (o + V((0, -.200, .010)), .012, .005)],
           suela, w, n=10, arriba=(0, 0, 1))


def peso_torso(p):
    a, b, c = S(1.02, 1.12, p.z), S(1.14, 1.28, p.z), S(1.45, 1.52, p.z)
    return {"Hips": 1 - a + 1e-4, "Spine": a * (1 - b) + 1e-4, "Chest": b * (1 - c) + 1e-4, "Neck": c + 1e-4}


def torso(F, mat, bajo=.86, ancho=1.0, barriga=0.0, hombro=.178, vuelo=0.0, faldon=False):
    pts = []
    for z, rx, ry, y in ((bajo, .180 + vuelo, .132 + vuelo, .006), (bajo + .03, .182 + vuelo*.9, .134 + vuelo*.9, .006), (.98, .170, .121, .004),
                         (1.06, .152, .107, .0), (1.14, .152, .106, -.002), (1.22, .163, .112, -.004), (1.30, .172, .117, -.002),
                         (1.37, .166, .108, .006), (1.410, hombro * .80, .088, .012), (1.440, .108, .070, .016), (1.468, .066, .058, .016), (1.485, .056, .054, .013)):
        if z < bajo: continue
        b = barriga * math.exp(-((z - 1.06) / .10) ** 2)
        pts.append((V((0, y - b * .5, z)), rx * ancho, (ry + b) * (.5 + .5 * ancho)))
    def peso(p):
        w = peso_torso(p)
        if p.z < .94:      # los faldones de un abrigo siguen un poco a las piernas
            k = max(S(.94, .60, p.z) * .7, S(.97, .80, p.z) * .55); i = S(-.10, .10, p.x)
            w = {"Hips": 1 - k + 1e-4, "LeftUpperLeg": k * i + 1e-4, "RightUpperLeg": k * (1 - i) + 1e-4}
        return w
    F.tubo(pts, mat, peso, n=24, arriba=(0, -1, 0),
           pliegue=lambda a, t: .012 * math.sin(a * 3 + t * 14) + (.02 * math.sin(a * 7) * S(.35, 0, t) if faldon else 0))


def cuello(F, piel):
    F.tubo([(V((0, .012, 1.44)), .058, .058), (V((0, .008, 1.49)), .052, .054), (V((0, .004, 1.56)), .051, .055)],
           piel, lambda p: {"Neck": 1.0}, n=14)


# ------------------------------------------------------------------ esqueleto

def esqueleto(brazos, x=.092, cab=(0, -.006, 1.625)):
    ar = bpy.data.armatures.new("Rig"); o = bpy.data.objects.new("Rig", ar)
    bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT')
    L = [("Hips", (0, 0, .93), (0, 0, 1.05), None), ("Spine", (0, 0, 1.05), (0, 0, 1.20), "Hips"), ("Chest", (0, 0, 1.20), (0, 0, 1.44), "Spine"),
         ("Neck", (0, .01, 1.46), (0, .005, 1.55), "Chest"), ("Head", (0, .005, 1.55), (0, 0, 1.74), "Neck")]
    for l, s in (("Left", 1), ("Right", -1)):
        H, E, W, f = brazos[l]
        L += [(l+"UpperArm", H, E, "Chest"), (l+"LowerArm", E, W, l+"UpperArm"), (l+"Hand", W, tuple(V(W) + V(f).normalized()*.15), l+"LowerArm"),
              (l+"UpperLeg", (x*s, 0, .93), (x*s*1.05, 0, .49), "Hips"), (l+"LowerLeg", (x*s*1.05, 0, .49), (x*s*1.1, 0, .085), l+"UpperLeg"),
              (l+"Foot", (x*s*1.1, 0, .085), (x*s*1.1, -.13, .03), l+"LowerLeg")]
    for n, a, b, p in L:
        e = ar.edit_bones.new(n); e.head, e.tail = a, b
        if p: e.parent = ar.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    return o


def enlazar(malla, rig):
    malla.parent = rig
    malla.modifiers.new("Armature", 'ARMATURE').object = rig
