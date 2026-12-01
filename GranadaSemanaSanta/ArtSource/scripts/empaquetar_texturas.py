#!/usr/bin/env python3
"""
Empaqueta metalicidad y rugosidad en un unico mapa, como lo espera el shader
Standard de Unity: canal R = metalicidad, canal A = suavizado (1 - rugosidad).

    python3 ArtSource/scripts/empaquetar_texturas.py

Asi cada modelo necesita cuatro texturas en vez de cinco, y una menos que
muestrear en el movil.
"""
import os, sys
from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROY = os.path.dirname(RAIZ)
TEX = os.path.join(PROY, "Assets", "Resources", "Art", "Textures")
if len(sys.argv) > 1:
    TEX = sys.argv[1]

hechos = 0
for archivo in sorted(os.listdir(TEX)):
    if not archivo.endswith("_Metallic.png"):
        continue
    base = archivo[:-len("_Metallic.png")]
    met_p = os.path.join(TEX, archivo)
    rug_p = os.path.join(TEX, base + "_Roughness.png")
    if not os.path.exists(rug_p):
        print("  sin rugosidad:", base)
        continue

    met = Image.open(met_p).convert("L")
    rug = Image.open(rug_p).convert("L")
    if rug.size != met.size:
        rug = rug.resize(met.size, Image.BILINEAR)
    suav = Image.eval(rug, lambda v: 255 - v)      # suavizado = 1 - rugosidad
    vacio = Image.new("L", met.size, 0)
    salida = Image.merge("RGBA", (met, vacio, vacio, suav))
    destino = os.path.join(TEX, base + "_MetallicSmoothness.png")
    salida.save(destino)
    print(f"  {base}: {met.size[0]}x{met.size[1]} -> {os.path.basename(destino)}")
    hechos += 1

print(f"[OK] {hechos} mapas empaquetados")
