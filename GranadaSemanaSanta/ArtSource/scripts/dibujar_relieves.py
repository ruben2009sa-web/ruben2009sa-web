#!/usr/bin/env python3
"""Dibuja los relieves repetibles: roleos de bordado y talla barroca. python3 dibujar_relieves.py"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
SAL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "texturas"); N, K = 1024, 2

def lienzo(): im = Image.new("L", (N*K, N*K), 0); return im, ImageDraw.Draw(im)
def P(x, y): return (x*N*K, y*N*K)

def hoja(d, x, y, a, l, w, v=255):
    pts = []
    for s in (1, -1):
        for i in range(13) if s == 1 else range(12, -1, -1):
            t = i/12; an = s*w*math.sin(math.pi*t**.8)*(1 + .18*math.sin(t*22)); c = .35*t*t*l
            u = t*l; q = an + c
            pts.append(P(x + u*math.cos(a) - q*math.sin(a), y + u*math.sin(a) + q*math.cos(a)))
    d.polygon(pts, fill=v)
    d.line([P(x + t*l*math.cos(a) - .35*t*t*l*math.sin(a), y + t*l*math.sin(a) + .35*t*t*l*math.cos(a)) for t in [i/10 for i in range(10)]], fill=110, width=5)

def flor(d, x, y, r, n=8):
    for k in range(n):
        a = 2*math.pi*k/n; cx, cy = x + r*.62*math.cos(a), y + r*.62*math.sin(a); q = r*.36
        d.ellipse([*P(cx-q, cy-q), *P(cx+q, cy+q)], fill=255, outline=90, width=5)
    d.ellipse([*P(x-r*.3, y-r*.3), *P(x+r*.3, y+r*.3)], fill=200, outline=60, width=6)

def roleo(d, x, y, a0, giro, R, g, hojas):
    ant = None
    for i in range(120):
        t = i/119; r = R*(1-t)**.75 + .012; a = a0 + giro*t*2.6*math.pi
        cx, cy = x + r*math.cos(a), y + r*math.sin(a)
        if ant: d.line([P(*ant), P(cx, cy)], fill=235, width=int(N*K*g*(1.15 - .6*t)))
        w = N*K*g*(1.15-.6*t)/2; d.ellipse([cx*N*K-w, cy*N*K-w, cx*N*K+w, cy*N*K+w], fill=235); ant = (cx, cy)
        if i % 13 == 5 and i < 100: hoja(d, cx, cy, a + giro*.55, hojas*(1.05-.5*t), hojas*.20)
    flor(d, x, y, R*.23)

def cuadrante(g, hojas, relleno):
    im, d = lienzo()
    roleo(d, .25, .27, math.pi*.75, 1, .175, g, hojas); roleo(d, .235, .74, -math.pi*.25, -1, .13, g, hojas*.85)
    for x, y, a, l in ((.40, .46, 1.2, .10), (.42, .60, -.9, .10), (.08, .50, .3, .11), (.10, .52, -.4, .09), (.44, .13, 2.3, .09), (.40, .90, .8, .09)): hoja(d, x, y, a, l, l*.24)
    a = np.asarray(im).copy(); a = np.maximum(a, a[:, ::-1])            # simetria a ambos lados del eje
    im = Image.fromarray(a); d = ImageDraw.Draw(im)
    flor(d, .5, .5, .085, 10); flor(d, .5, .02, .055); flor(d, .5, .98, .055)
    for k in range(7):  hoja(d, .5, .36, -math.pi/2 + (k-3)*.36, .13 - .012*abs(k-3), .018)
    if relleno:
        r = np.random.default_rng(3)
        for x, y in r.random((260, 2)):
            if im.getpixel((int(x*N*K), int(y*N*K))) == 0: d.ellipse([*P(x-.004, y-.004), *P(x+.004, y+.004)], fill=170)
    return im

def guarda(im, nombre, abomba):
    b = im.resize((N, N), Image.LANCZOS); a = np.asarray(b, float)/255
    s = np.asarray(im.filter(ImageFilter.GaussianBlur(abomba*K)).resize((N, N), Image.LANCZOS), float)/255
    Image.fromarray((np.clip(a*(.35 + .65*s**.8), 0, 1)*255).astype("uint8")).save(os.path.join(SAL, nombre))
guarda(cuadrante(.013, .085, True), "bordado.png", 5); guarda(cuadrante(.026, .125, False), "talla.png", 11)
