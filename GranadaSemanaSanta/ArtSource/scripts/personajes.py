"""
PERSONAJES. blender --background --python ArtSource/scripts/personajes.py -- [--ver] [tipo...]
--ver: solo vistas previas (rapido). Sin el, hornea, guarda el .blend y exporta el FBX.
Los tipos se pueden repartir en varios procesos a la vez.
"""
import bpy, sys, os, math
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PROY = os.path.dirname(RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "scripts", "lib"))
import gbuild as B, gfigura as G, gmat3 as M, gbake, gexport, grender
from gfigura import V, S
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
VER = "--ver" in ARGS
CAB = (0, -.006, 1.625)
ABAJO = {l: ((.188*s, .010, 1.395), (.222*s, .028, 1.115), (.232*s, -.022, .872), (.02*s, -.10, -1)) for l, s in (("Left", 1), ("Right", -1))}


def base(F, brazos, manga, piel_mano, palmas=None, cerrada=.35, ancho=1.0, boca=None):
    for l, s in (("Left", 1), ("Right", -1)):
        H, E, W, d = brazos[l]
        G.brazo(F, H, E, W, l, manga, ancho, boca)
        G.mano(F, W, d, (palmas or {}).get(l, (-s, 0, 0)), s, piel_mano, l + "Hand", (cerrada[l] if isinstance(cerrada, dict) else cerrada))


def rigido(hueso): return lambda p: {hueso: 1.0}


def cuello_prenda(F, mat, r=1.0, alto=.045):
    F.tubo([(V((0, .014, 1.452)), .072*r, .070*r), (V((0, .012, 1.452 + alto)), .064*r, .064*r), (V((0, .012, 1.450 + alto)), .058*r, .058*r), (V((0, .014, 1.455)), .060*r, .058*r)],
           mat, G.peso_torso, n=18, tapas=(False, False))


def solapa(color):   # triangulo de camisa en el pecho
    def f(m):
        sp = m.n("ShaderNodeSeparateXYZ"); m.u(m.pos, sp.inputs[0]); ax = m.val('ABSOLUTE', sp.outputs[0])
        lim = m.val('MULTIPLY', m.val('SUBTRACT', sp.outputs[2], 1.24), .26)
        dentro = m.val('MULTIPLY', m.val('SUBTRACT', lim, ax), 250, clamp=True)
        return m.val('MULTIPLY', dentro, m.val('LESS_THAN', sp.outputs[1], -.03))
    return (f, color)


def cremallera(x=0.0, w=.004, z=(.5, 1.47), color=(.02, .02, .02)):
    return (lambda m: m.val('MULTIPLY', m.franja("X", x - w, x + w, .002), m.val('MULTIPLY', m.franja("Z", *z), m.franja("Y", -9, -.03))), color)


def telefono(F, W, mat, pant):
    c = V(W) + V((.012, -.022, -.105))
    F.tubo([(c + V((0, .0, -.075)), .036, .004), (c + V((0, 0, .075)), .036, .004)], mat, rigido("RightHand"), n=4, arriba=(.7, -.7, 0))


def botones(F, mat, zs, y, x=0.0, r=.010):
    for z, yy in zip(zs, y):
        F.tubo([(V((x, yy + .004, z)), r, r), (V((x, yy - .004, z)), r*.8, r*.8)], mat, G.peso_torso, n=8, arriba=(0, 0, 1))


# ------------------------------------------------------------------ publico

def publico(k):
    F = G.Figura(); br = ABAJO
    tono = [(.60, .37, .25), (.70, .45, .33), (.56, .34, .23), (.66, .42, .30)][k]
    pel = [(.035, .022, .015), (.10, .045, .02), (.42, .41, .40), (.025, .018, .015)][k]
    mujer = k in (1, 3)
    piel = M.piel("Piel", tono, CAB, barba=[.45, 0, .25, 0][k], labio=(.55, .10, .11) if mujer else (.42, .19, .15), ceja=M.mul(pel, .8))
    abr = [(.030, .038, .065), (.30, .045, .055), (.27, .205, .13), (.055, .13, .115)][k]
    pan = [(.055, .055, .065), (.03, .03, .035), (.095, .085, .075), (.045, .065, .13)][k]
    cam = [(.62, .64, .68), (.55, .50, .44), (.50, .56, .64), (.60, .57, .50)][k]
    largo = [.80, .56, .78, .80][k]
    marcas = [solapa(cam)] if k in (0, 2) else [cremallera()]
    if k == 0: marcas.append((lambda m: m.val('MULTIPLY', m.franja("X", -.017, .017, .002), m.val('MULTIPLY', m.franja("Z", 1.10, 1.46), m.franja("Y", -9, -.05))), (.25, .02, .03)))
    ab = M.tejido("Abrigo", abr, .86, .005, marcas if k != 0 else [marcas[0], (lambda m: m.val('MULTIPLY', solapa(0)[0](m), marcas[1][0](m)), marcas[1][1])])
    pt = M.tejido("Pantalon", pan, .85, .004); cu = M.liso("Cuero", (.035, .022, .015), .38); neg = M.liso("Negro", (.015, .015, .018), .25)
    G.torso(F, ab, bajo=largo, ancho=.90 if mujer else 1.0, barriga=[.0, 0, .035, 0][k], vuelo=.055 if k == 1 else .012, faldon=k == 1, hombro=.160 if mujer else .180)
    if mujer: br = {l: tuple((q[0]*.92, q[1], q[2]) if i < 3 else q for i, q in enumerate(v)) for l, v in ABAJO.items()}
    cuello_prenda(F, ab, 1.12, .05); G.cuello(F, piel)
    if k in (1, 2):    # bufanda
        bu = M.tejido("Bufanda", [(0,0,0), (.62, .56, .46), (.16, .05, .055)][k], .92, .008)
        F.tubo([(V((0, .012, 1.440)), .088, .092), (V((0, .004, 1.462)), .102, .108), (V((0, .004, 1.490)), .094, .098), (V((0, .008, 1.508)), .070, .072)], bu, G.peso_torso, n=20, tapas=(False, False), pliegue=lambda a, t: .04*math.sin(a*5+t*4))
        F.tubo([(V((.045, -.110, 1.47)), .034, .014), (V((.050, -.135, 1.36)), .040, .012), (V((.052, -.134, 1.20)), .042, .010), (V((.054, -.126, 1.10)), .042, .008)], bu, G.peso_torso, n=10)
    base(F, br, ab, piel, ancho=.90 if mujer else 1.0)
    for l in ("Left", "Right"):
        G.pierna(F, l, .092, pt, r=.86 if mujer else 1.0, boca=.046 if mujer else .062)
        G.zapato(F, l, .092, cu, neg)
    P = G.cabeza(F, CAB, piel, rigido("Head"), ancho=.95 if mujer else 1.0)
    G.pelo(F, P, M.cabello("Pelo", pel), rigido("Head"), largo=[0, .20, 0, .11][k], entradas=[.10, 0, .30, 0][k])
    telefono(F, br["Right"][2], neg, None)
    return F, br


# ------------------------------------------------------------------ nazareno

def nazareno(lleva="cirio"):
    F = G.Figura()
    tun = M.tejido("Tunica", (.60, .555, .47), .88, .007); mor = M.tejido("Antifaz", (.085, .022, .125), .74, .006,
        [(lambda m: m.mancha((.032, -.135, 1.640), (.0165, .09, .0085), .12), (.004, .003, .004))])
    esp = M.Mat("Esparto")
    tr = esp.ruido(70, 2, (1, 1, 2.2)); esparto = esp.fin(esp.rampa(tr, (.20, .13, .06), (.50, .37, .19)), .95, 0, tr, .006)
    gu = M.tejido("Guante", (.72, .71, .68), .8, .001); cu = M.liso("Cuero", (.02, .017, .015), .4)
    br = {"Right": ((-.185, .010, 1.395), (-.262, -.005, 1.135), (-.215, -.205, 1.075), (.10, -1, .02)), "Left": ((.185, .010, 1.395), (.235, .028, 1.12), (.235, -.055, .885), (0, -.18, -1))}
    # tunica: del cuello al suelo, con pliegues que nacen en el cingulo
    pts = []
    for z, rx, ry in ((.030, .262, .232), (.05, .264, .234), (.25, .238, .208), (.45, .215, .186), (.65, .196, .167), (.82, .184, .153), (.95, .172, .138), (1.03, .158, .120), (1.09, .160, .121), (1.18, .172, .128), (1.30, .180, .128), (1.375, .182, .114), (1.42, .166, .092), (1.45, .110, .070), (1.475, .062, .058)):
        pts.append((V((0, .008, z)), rx, ry))
    def pes(p):
        if p.z > .95: return G.peso_torso(p)
        k = S(.95, .62, p.z) * .85; i = S(-.13, .13, p.x); b = S(.56, .42, p.z)
        return {"Hips": 1 - k + 1e-4, "LeftUpperLeg": k*i*(1-b) + 1e-4, "RightUpperLeg": k*(1-i)*(1-b) + 1e-4, "LeftLowerLeg": k*i*b + 1e-4, "RightLowerLeg": k*(1-i)*b + 1e-4}
    F.tubo(pts, tun, pes, n=44, pliegue=lambda a, t: S(.50, .05, t) * (.085 * math.sin(a * 11 + 1.2 * math.sin(a * 2)) + .04 * math.sin(a * 5 + 1)) + .012 * math.sin(a * 6 + t * 9))
    F.tubo([(V((0, .006, 1.005)), .166, .130), (V((0, .005, 1.012)), .176, .139), (V((0, .004, 1.085)), .174, .137), (V((0, .004, 1.092)), .163, .125)], esparto, G.peso_torso, n=26)
    base(F, br, tun, gu, palmas={"Right": (1, 0, 0), "Left": (-1, 0, 0)}, cerrada={"Right": .95, "Left": .4}, ancho=1.22, boca=.062)
    for l in ("Left", "Right"): G.zapato(F, l, .092, cu, cu)
    # capirote y antifaz, de una pieza: cono, caida sobre los hombros y pico en el pecho
    filas, n = [], 32
    for z, r, ca in ((1.215, .150, 1.0), (1.225, .152, 1.0), (1.32, .146, .75), (1.40, .152, .40), (1.45, .140, .15), (1.50, .116, 0), (1.56, .107, 0), (1.64, .108, 0), (1.72, .105, 0), (1.78, .098, 0), (1.95, .073, 0), (2.12, .048, 0), (2.29, .023, 0), (2.42, .005, 0)):
        an = []
        for j in range(n):
            a = 2*math.pi*j/n; fr = max(0.0, math.cos(a))
            zz = z + ca * (.17 * (1 - fr ** 1.6))             # por los lados y detras cae menos
            rr = r * (1 + ca * .035 * math.sin(a * 7)); lado = 1 + .22 * ca * abs(math.sin(a))
            an.append((math.sin(a) * rr * lado, -math.cos(a) * rr * (1.0 + (.10 if z > 1.5 else .0)) + .004 + max(0, z - 1.7) * .055, zz))
        filas.append(an)
    F.rejilla(filas, mor, lambda p: {"Head": S(1.40, 1.54, p.z) + 1e-4, "Chest": 1 - S(1.40, 1.54, p.z) + 1e-4}, lambda i, j: (j/n*.68, filas[i][0][2] * 1.0), tapas=(False, True), densidad=1.2)
    if lleva == "cirio": cirio(F)
    elif lleva == "cruz": cruz_guia(F)
    else: estandarte(F)
    return F, br


MANO = V((-.213, -.293, 1.075))     # donde cierra el puno derecho del nazareno

def cirio(F):
    d = V((-.10, -.10, 1)).normalized(); a = MANO - d * .30; w = rigido("RightHand"); ce = M.liso("Cera", (.80, .70, .50), .42)
    F.tubo([(a, .021, .021), (a + d*.02, .023, .023), (a + d*1.02, .022, .022), (a + d*1.045, .015, .015)], ce, w, n=12)
    F.tubo([(a + d*1.045, .004, .004), (a + d*1.062, .013, .013), (a + d*1.088, .009, .009), (a + d*1.13, .001, .001)], M.llama(), w, n=8)


def vara(F, alto, mat, base=.30, r=.017, p=MANO, hueso="RightHand"):
    F.tubo([(V((p.x, p.y, base)), r, r), (V((p.x, p.y, alto)), r, r)], mat, rigido(hueso), n=10)
    return V((p.x, p.y, alto))


def nudo(F, c, r, mat, hueso="RightHand"):
    F.tubo([(c + V((0, 0, z * r)), k * r, k * r) for z, k in ((-1.3, .5), (-.8, .75), (-.3, 1), (.3, 1), (.8, .75), (1.3, .5))], mat, rigido(hueso), n=12)


def cruz_guia(F):
    """Cruz de guia de madera oscura con cantoneras y ráfagas de plata."""
    mad, pla, w = M.liso("Carey", (.055, .022, .012), .32), M.plata(), rigido("RightHand"); p = vara(F, 2.62, mad, .55, .030)
    c = V((p.x, p.y, 2.16))
    F.tubo([(c + V((-.42, 0, 0)), .030, .030), (c + V((.42, 0, 0)), .030, .030)], mad, w, n=10, arriba=(0, -1, 0))
    for d in (V((0, 0, .46)), V((-.42, 0, 0)), V((.42, 0, 0))):
        u = d.normalized(); F.tubo([(c + d - u*.05, .032, .032), (c + d, .044, .044), (c + d + u*.03, .038, .038), (c + d + u*.07, .008, .008)], pla, w, n=10, arriba=(0, -1, 0))
    for k in range(12):
        a = math.pi * 2 * (k + .5) / 12; u = V((math.sin(a), 0, math.cos(a))); L = .20 if k % 3 == 1 else .14
        F.tubo([(c + u * .03, .014, .005), (c + u * L, .002, .002)], pla, w, n=5, arriba=(0, 1, 0))
    nudo(F, V((p.x, p.y, 1.36)), .05, pla)


def estandarte(F):
    """Estandarte de terciopelo bordado, colgado de su cruceta con cordones."""
    pla, w = M.plata(), rigido("RightHand"); p = vara(F, 2.70, pla, .35); c = V((p.x, p.y - .03, 2.52))
    F.tubo([(c + V((-.36, 0, 0)), .012, .012), (c + V((.36, 0, 0)), .012, .012)], pla, w, n=8, arriba=(0, -1, 0))
    for s in (-1, 1): nudo(F, c + V((.37 * s, 0, 0)), .022, pla)
    nudo(F, p, .035, pla); F.tubo([(p + V((0, 0, .03)), .010, .010), (p + V((0, 0, .20)), .010, .010)], pla, w, n=6)
    F.tubo([(p + V((-.06, 0, .13)), .010, .010), (p + V((.06, 0, .13)), .010, .010)], pla, w, n=6, arriba=(0, -1, 0))
    tela, oro = M.bordado("Estandarte", (.115, .010, .025), .70), M.oro()
    def q(i, j):      # termina en dos picos y ondea un poco
        x = j / 16 * 2 - 1; t = i / 10; pico = .16 * abs(math.sin(x * math.pi)) * t
        return c + V((x * .335, -.012 - .022 * t * math.sin(x * 6 + t * 3), -.01 - t * .92 - pico))
    F.rejilla([[q(i, j) for j in range(17)] for i in range(11)], tela, w, lambda i, j: (j / 16 * .67, i * .1), cerrado=False)
    F.tubo([(q(10, j), .011, .011) for j in range(17)], oro, w, n=6, arriba=(0, -1, 0))


# ------------------------------------------------------------------ traje (capataz y presidencia) y altar

def traje(presidencia):
    F = G.Figura(); piel = M.piel("Piel", (.58, .36, .25), CAB, barba=.2 if presidencia else .5, ceja=(.09, .08, .07) if presidencia else (.03, .02, .015))
    neg = (.018, .019, .024); s_ = solapa((.66, .66, .66))
    corb = (lambda m: m.val('MULTIPLY', s_[0](m), m.franja("X", -.016, .016, .002)), (.012, .012, .015))
    ab = M.tejido("Americana", neg, .84, .004, [s_, corb]); pt = M.tejido("Pantalon", neg, .85, .004); cu = M.liso("Charol", (.012, .011, .011), .22)
    cam = M.liso("Camisa", (.66, .66, .66), .7); pla = M.plata()
    G.torso(F, ab, bajo=.80, barriga=.03, vuelo=.008); cuello_prenda(F, cam, 1.0, .05); G.cuello(F, piel)
    if presidencia:
        br = {"Right": ((-.185, .010, 1.395), (-.250, .000, 1.135), (-.215, -.225, 1.090), (.10, -1, .02)), "Left": ABAJO["Left"]}
        base(F, br, ab, piel, palmas={"Right": (1, 0, 0), "Left": (-1, 0, 0)}, cerrada={"Right": .95, "Left": .4})
        p = vara(F, 1.62, pla, .10, .013, V((-.200, -.312, 0))); nudo(F, p, .035, pla)
        F.tubo([(p + V((0, .004, .10)), .05, .05), (p + V((0, -.004, .10)), .05, .05)], pla, rigido("RightHand"), n=16, arriba=(0, 0, 1))
    else:
        # el capataz alza la derecha y con la izquierda guia
        br = {"Right": ((-.185, .010, 1.395), (-.265, -.115, 1.180), (-.235, -.330, 1.330), (.05, -.75, .65)), "Left": ((.185, .010, 1.395), (.240, -.010, 1.130), (.225, -.225, 1.040), (0, -1, -.1))}
        base(F, br, ab, piel, palmas={"Right": (0, -.65, .75), "Left": (-.3, 0, -1)}, cerrada=.18)
    for l in ("Left", "Right"): G.pierna(F, l, .092, pt); G.zapato(F, l, .092, cu, cu)
    P = G.cabeza(F, CAB, piel, rigido("Head")); G.pelo(F, P, M.cabello("Pelo", (.30, .29, .28) if presidencia else (.035, .025, .018)), rigido("Head"), entradas=.22 if presidencia else .06)
    F.tubo([(V((0, -.128, 1.360)), .024, .004), (V((0, -.130, 1.295)), .024, .004)], pla, G.peso_torso, n=10, arriba=(0, -1, 0))    # medalla
    return F, br


def altar(nino):
    """Acolito con cirial, o monaguillo con el incensario."""
    F = G.Figura(); piel = M.piel("Piel", (.62, .39, .28), CAB, ceja=(.05, .03, .02)); alba = M.tejido("Alba", (.70, .69, .64), .86, .006)
    cu = M.liso("Cuero", (.02, .017, .015), .4); pla, oro = M.plata(), M.oro()
    br = {"Right": ((-.185, .010, 1.395), (-.262, -.005, 1.135), (-.215, -.205, 1.075), (.10, -1, .02)), "Left": ABAJO["Left"]}
    bajo = [(z, x, y) for z, x, y in ((.055, .225, .200), (.07, .227, .202), (.30, .208, .182), (.60, .186, .160), (.86, .172, .140), (1.03, .158, .118), (1.18, .168, .122), (1.30, .172, .120), (1.375, .172, .110), (1.415, .150, .090), (1.445, .108, .070), (1.475, .060, .056))]
    def pes(p):
        if p.z > .95: return G.peso_torso(p)
        k = S(.95, .62, p.z) * .85; i = S(-.12, .12, p.x); b = S(.56, .42, p.z)
        return {"Hips": 1 - k + 1e-4, "LeftUpperLeg": k*i*(1-b) + 1e-4, "RightUpperLeg": k*(1-i)*(1-b) + 1e-4, "LeftLowerLeg": k*i*b + 1e-4, "RightLowerLeg": k*(1-i)*b + 1e-4}
    pli = lambda a, t: S(.55, .05, t) * (.07 * math.sin(a * 10 + math.sin(a * 2)) + .03 * math.sin(a * 4))
    falda = M.tejido("Sotana", (.30, .012, .020), .84, .006) if nino else alba
    F.tubo([(V((0, .006, z)), x, y) for z, x, y in bajo], falda, pes, n=36, pliegue=pli)
    # encima: roquete blanco hasta media pierna, o dalmatica bordada
    enc = alba if nino else M.bordado("Dalmatica", (.115, .010, .025), .44); fin = .66 if nino else .56
    pts = [(z, x + .016 + (.03 * S(1.1, fin, z)), y + .014 + (.022 * S(1.1, fin, z))) for z, x, y in bajo if z >= fin]
    x0, y0 = pts[0][1], pts[0][2]
    F.tubo([(V((0, .006, fin - .005)), x0 - .02, y0 - .02), (V((0, .006, fin)), x0, y0)] + [(V((0, .006, z)), x, y) for z, x, y in pts], enc, pes, n=36, pliegue=lambda a, t: .6 * pli(a, t * .7))
    base(F, br, enc, piel, palmas={"Right": (1, 0, 0), "Left": (-1, 0, 0)}, cerrada={"Right": .95, "Left": .4}, ancho=1.15, boca=.055); G.cuello(F, piel); cuello_prenda(F, alba, 1.02, .035)
    for l in ("Left", "Right"): G.zapato(F, l, .092, cu, cu)
    P = G.cabeza(F, CAB, piel, rigido("Head"), ancho=1.02 if nino else 1.0); G.pelo(F, P, M.cabello("Pelo", (.075, .045, .022) if nino else (.03, .02, .015)), rigido("Head"))
    w = rigido("RightHand")
    if nino:
        c = V((MANO.x, MANO.y, .60))     # incensario: cazoleta, chimenea calada y cadenas
        F.tubo([(c + V((0, 0, z)), r, r) for z, r in ((-.075, .030), (-.068, .034), (-.050, .015), (-.030, .035), (.0, .055), (.030, .058), (.036, .062), (.044, .058), (.075, .046), (.105, .026), (.120, .030), (.135, .012), (.15, .003))], pla, w, n=16)
        for k in range(3):
            a = 2 * math.pi * k / 3; q = V((math.cos(a) * .058, math.sin(a) * .058, .035))
            F.tubo([(c + q, .0028, .0028), (V((MANO.x, MANO.y, 1.06)) + q * .15, .0028, .0028)], pla, w, n=5)
        nudo(F, V((MANO.x, MANO.y, 1.07)), .016, pla)
    else:
        p = vara(F, 2.05, pla, .22, .016); nudo(F, V((p.x, p.y, 1.50)), .040, pla); nudo(F, V((p.x, p.y, 1.98)), .055, pla)
        F.tubo([(p + V((0, 0, z)), r, r) for z, r in ((.0, .02), (.05, .062), (.065, .066), (.075, .03))], pla, w, n=14)
        F.tubo([(p + V((0, 0, .06)), .024, .024), (p + V((0, 0, .36)), .023, .023), (p + V((0, 0, .375)), .012, .012)], M.liso("Cera", (.80, .70, .50), .42), w, n=12)
        F.tubo([(p + V((0, 0, .372 + z)), r, r) for z, r in ((0, .004), (.018, .013), (.045, .009), (.09, .001))], M.llama(), w, n=8)
    return F, br


# ------------------------------------------------------------------ costalero

def costalero():
    F = G.Figura(); piel = M.piel("Piel", (.55, .33, .22), CAB, barba=.4)
    cam = M.tejido("Camiseta", (.66, .65, .62), .85, .005); pan = M.tejido("Pantalon", (.60, .58, .54), .86, .005); faj = M.tejido("Faja", (.045, .045, .05), .9, .010); cos = M.tejido("Costal", (.62, .55, .42), .95, .007); esp = M.tejido("Esparto", (.42, .32, .18), .95, .004)
    br = {l: ((.185*s, .01, 1.395), (.235*s, -.035, 1.13), (.10*s, -.225, 1.17), (-.6*s, -.5, .3)) for l, s in (("Left", 1), ("Right", -1))}
    G.torso(F, cam, bajo=.88, barriga=.01); G.cuello(F, piel)
    F.tubo([(V((0, .003, .965)), .170, .126), (V((0, .003, .975)), .178, .134), (V((0, .0, 1.145)), .168, .122), (V((0, 0, 1.155)), .156, .110)], faj, G.peso_torso, n=26, pliegue=lambda a, t: .015*math.sin(t*34))
    base(F, br, cam, piel, palmas={"Left": (0, .4, 1), "Right": (0, .4, 1)}, cerrada=.7)
    for l in ("Left", "Right"):
        G.pierna(F, l, .092, pan, boca=.058, hasta=.12); G.zapato(F, l, .092, esp, esp)
        s = 1 if l == "Left" else -1
        F.tubo([(V((.1*s, .012, .15)), .036, .038), (V((.1*s, .012, .075)), .033, .036)], piel, rigido(l + "LowerLeg"), n=10)
    P = G.cabeza(F, CAB, piel, rigido("Head"))
    # costal: envuelve la frente y cae por la nuca, con la morcilla sobre la cerviz
    F.tubo([(V((0, .010, 1.628)), .088, .108), (V((0, .012, 1.65)), .096, .118), (V((0, .016, 1.70)), .092, .112), (V((0, .02, 1.745)), .062, .078), (V((0, .02, 1.762)), .02, .03)], cos, rigido("Head"), n=22, eje=(0, 0, 1), pliegue=lambda a, t: .03*math.sin(a*6+t*8))
    F.tubo([(V((-.115, .088, 1.545)), .026, .026), (V((-.07, .108, 1.55)), .042, .040), (V((.07, .108, 1.55)), .042, .040), (V((.115, .088, 1.545)), .026, .026)], cos, rigido("Neck"), n=12)
    F.tubo([(V((0, .10, 1.70)), .078, .016), (V((0, .125, 1.62)), .092, .018), (V((0, .145, 1.52)), .100, .016), (V((0, .14, 1.42)), .10, .012)], cos, lambda p: {"Head": S(1.45, 1.6, p.z)+1e-4, "Chest": 1-S(1.45, 1.6, p.z)+1e-4}, n=14)
    return F, br


# ------------------------------------------------------------------ musicos

def musico(tambor):
    F = G.Figura(); piel = M.piel("Piel", (.60, .38, .26) if tambor else (.54, .33, .22), CAB, barba=0 if tambor else .3)
    azul, oro = (.022, .030, .085), (.75, .52, .16)
    dor = M.liso("Dorado", oro, .30, 1.0)
    cha = M.tejido("Guerrera", azul, .80, .004, [cremallera(0, .005, (.80, 1.47), oro), cremallera(.062, .0035, (1.0, 1.40), oro), cremallera(-.062, .0035, (1.0, 1.40), oro)])
    man = M.tejido("Manga", azul, .80, .004)
    pan = M.tejido("Pantalon", azul, .82, .004); bla = M.tejido("Blanco", (.72, .72, .70), .7, .002); cu = M.liso("Charol", (.01, .01, .012), .16)
    if tambor: br = {l: ((.185*s, .010, 1.395), (.262*s, -.020, 1.135), (.150*s, -.232, 1.090), (-.25*s, -1, -.12)) for l, s in (("Left", 1), ("Right", -1))}
    else: br = {"Right": ((-.185, .010, 1.395), (-.300, -.105, 1.245), (-.088, -.262, 1.452), (.75, -.55, .30)), "Left": ((.185, .010, 1.395), (.300, -.115, 1.250), (.092, -.290, 1.445), (-.75, -.50, .30))}
    G.torso(F, cha, bajo=.80, vuelo=.01, barriga=0 if tambor else .015); cuello_prenda(F, cha, 1.02, .05); G.cuello(F, piel)
    F.tubo([(V((0, .003, 1.015)), .163, .117), (V((0, .003, 1.02)), .168, .121), (V((0, .002, 1.06)), .165, .118), (V((0, .002, 1.065)), .158, .111)], bla, G.peso_torso, n=26)
    botones(F, dor, (1.12, 1.19, 1.26, 1.33, 1.39), (-.108, -.115, -.121, -.121, -.112))
    for s in (-1, 1):   # hombreras con fleco
        F.tubo([(V((.095*s, .012, 1.448)), .036, .008), (V((.17*s, .010, 1.437)), .046, .011), (V((.222*s, .008, 1.415)), .050, .012), (V((.236*s, .008, 1.385)), .046, .008)], dor, rigido("Chest"), n=10, arriba=(0, 0, 1))
    base(F, br, man, bla, palmas={"Left": (0, 0, -1), "Right": (0, 0, -1)} if tambor else {"Left": (-.2, .6, -.2), "Right": (.2, .6, -.2)}, cerrada=.9 if tambor else .75)
    for l in ("Left", "Right"): G.pierna(F, l, .092, pan); G.zapato(F, l, .092, cu, cu)
    P = G.cabeza(F, CAB, piel, rigido("Head")); G.pelo(F, P, M.cabello("Pelo", (.03, .02, .015)), rigido("Head"))
    w = rigido("Head")  # gorra de plato
    F.tubo([(V((0, .0, 1.688)), .090, .110), (V((0, .0, 1.722)), .092, .112), (V((0, -.006, 1.745)), .122, .142), (V((0, -.004, 1.758)), .124, .144), (V((0, .004, 1.772)), .10, .12), (V((0, .006, 1.776)), .02, .02)], man, w, n=28, eje=(0, 0, 1))
    F.tubo([(V((0, 0, 1.690)), .0925, .1125), (V((0, 0, 1.706)), .0925, .1125)], dor, w, n=28)
    filas = [[(math.sin(a)*(.090+k*.012), -math.cos(a)*(.110+k*.050) , 1.690 - k*.030 - dz) for a in [math.radians(-72 + 144*j/14) for j in range(15)]] for k, dz in ((0, 0), (.5, 0), (1, 0), (1, .004), (.5, .005), (0, .005))]
    F.rejilla(filas, cu, w, lambda i, j: (j/14*.25, i*.03), cerrado=False)
    if tambor:
        c, w = V((.0, -.335, .985)), rigido("Hips"); e = V((.10, -.30, 1)).normalized()
        cas = M.liso("Casco", (.10, .012, .02), .3); par = M.liso("Parche", (.74, .72, .66), .55)
        F.tubo([(c - e*.080, .172, .172), (c + e*.080, .172, .172)], cas, w, n=28, arriba=(1, 0, 0))
        F.tubo([(c + e*.082, .165, .165), (c + e*.086, .160, .160)], par, w, n=28, arriba=(1, 0, 0))
        for k in (-1, 1): F.tubo([(c + e*(k*.080 - .012), .172, .172), (c + e*(k*.080 - .012), .181, .181), (c + e*(k*.080 + .012), .181, .181), (c + e*(k*.080 + .012), .168, .168)], dor, w, n=28, arriba=(1, 0, 0), tapas=(False, False))
        x = V((1, 0, 0)); x = (x - e*x.dot(e)).normalized(); yv = e.cross(x)
        for j in range(8):
            a = 2*math.pi*j/8; r = (x*math.cos(a) + yv*math.sin(a))*.182
            F.tubo([(c + r - e*.085, .004, .004), (c + r + e*.085, .004, .004)], dor, w, n=5, arriba=tuple(r))
        F.tubo([(V((-.12, -.09, 1.40)), .020, .004), (V((-.03, -.135, 1.25)), .020, .004), (V((.09, -.145, 1.10)), .020, .004), (V((.14, -.22, 1.05)), .020, .004)], bla, G.peso_torso, n=6)
        for l, s in (("Left", 1), ("Right", -1)):
            a = V(br[l][2]) + V((-.02*s, -.075, -.022)); b = c + e*.095 + V((.045*s, -.02, .012))
            F.tubo([(a + (a-b)*.35, .007, .007), (a, .007, .007), (b, .0045, .0045), (b, .008, .008), (b + (b-a).normalized()*.018, .004, .004)], M.liso("Baqueta", (.42, .24, .10), .45), rigido(l + "Hand"), n=7)
    else:
        w, o = rigido("Head"), V((0, -.112, 1.566)); lat = M.liso("Laton", (.80, .56, .20), .20, 1.0)
        T = lambda *p: F.tubo([(o + V(q), r, r) for q, r in p], lat, w, n=10, arriba=(0, .01, 1))
        T(((0, .0, 0), .012), ((0, -.02, 0), .007), ((0, -.10, 0), .0075), ((0, -.34, 0), .009), ((0, -.40, 0), .013), ((0, -.45, 0), .023), ((0, -.485, 0), .042), ((0, -.500, 0), .062), ((0, -.497, 0), .056), ((0, -.46, 0), .020))
        T(((0, -.09, -.004), .007), ((0, -.075, -.03), .007), ((0, -.10, -.055), .007), ((0, -.29, -.055), .007), ((0, -.32, -.03), .007), ((0, -.30, -.004), .007))
        for k in range(3): F.tubo([(o + V((0, -.165 - .032*k, .030)), .010, .010), (o + V((0, -.165 - .032*k, -.078)), .010, .010)], lat, w, n=8)
    return F, br


TIPOS = {"Nazareno": nazareno, "Costalero": costalero, "MusicoCorneta": lambda: musico(False), "MusicoTambor": lambda: musico(True),
         "CruzDeGuia": lambda: nazareno("cruz"), "Estandarte": lambda: nazareno("estandarte"), "Capataz": lambda: traje(False), "Presidencia": lambda: traje(True),
         "Acolito": lambda: altar(False), "Monaguillo": lambda: altar(True),
         **{f"Publico{k+1}": (lambda k=k: publico(k)) for k in range(4)}}
ART = os.path.join(PROY, "Assets", "Resources", "Art")

for nombre in [a for a in ARGS if not a.startswith("--")] or list(TIPOS):
    B.limpiar_escena()
    F, br = TIPOS[nombre](); o = F.objeto(nombre); rig = G.esqueleto(br); G.enlazar(o, rig)
    tri = sum(len(p.vertices) - 2 for p in o.data.polygons)
    print(f"[{nombre}] {tri} triangulos")
    if not VER:
        gbake.hornear(o, nombre, os.path.join(ART, "Textures"), size=1024, ao_samples=24)
        gexport.guardar_blend(os.path.join(RAIZ, "blend", f"personaje_{nombre.lower()}.blend"))
        gexport.exportar_fbx(gexport.lod_figura(o, nombre) + [rig], os.path.join(ART, "Models", nombre + ".fbx"), triangular_antes=False)
    if "--zancada" in ARGS:
        from mathutils import Matrix, Quaternion
        bajar = .30 if nombre == "Costalero" else 0
        ang, fl = 18, math.degrees(math.acos(1 - bajar / .845))
        def gira(h, x):    # x en grados; positivo = hacia atras, como en Unity
            pb = rig.pose.bones[h]; eje = pb.bone.matrix_local.to_3x3().inverted() @ V((1, 0, 0))
            pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Quaternion(eje, math.radians(x))
        for l, s, c in (("Left", .8, .6), ("Right", -.8, -.6)):
            rod = max(0, c) * ang * 1.5; m = -s * ang - fl - rod * .45; k = fl * 2 + rod
            gira(l+"UpperLeg", m); gira(l+"LowerLeg", k); gira(l+"Foot", -(m + k))
        h = rig.pose.bones["Hips"]; h.location = h.bone.matrix_local.to_3x3().inverted() @ V((0, 0, -bajar - .02))
    grender.preview([o], os.path.join(RAIZ, "previews", "personajes", nombre + ".png"), angulo=62 if "--zancada" in ARGS else 24, elevacion=5, size=(520, 900), samples=24)
