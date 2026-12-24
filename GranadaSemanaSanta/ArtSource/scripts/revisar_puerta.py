"""
Comprueba con rayos que la puerta exportada de San Pedro esta libre para el paso: nada
entre la calle y el interior en el ancho y alto que ocupa.
  blender --background --python revisar_puerta.py
"""
import bpy, os, sys, json
from mathutils import Vector as V
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PROY = os.path.dirname(RAIZ)
MOD = os.environ.get("MODELOS") or os.path.join(PROY, "Assets", "Resources", "Art", "Models")
d = json.load(open(os.path.join(PROY, "Assets", "Resources", "Art", "Models", "IglesiaSanPedro.placement.json")))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=os.path.join(MOD, "IglesiaSanPedro.fbx"))
c, n = V((*d["puerta_local_xz"], 0)), V((*d["puerta_normal_xz"], 0)).normalized(); t = V((n.y, -n.x, 0))
mal = total = 0
for o in [q for q in bpy.data.objects if q.type == 'MESH']:
    mi = o.matrix_world.inverted()
    for i in range(-12, 13):
        for k in range(1, 22):
            x, z = i / 12 * (d["puerta_ancho"] / 2 - .10), k / 21 * (d["puerta_alto"] - .05)
            ok, p, _, _ = o.ray_cast(mi @ (c + n * 5 + t * x + V((0, 0, z))), (mi.to_3x3() @ -n).normalized())
            total += 1
            if ok and (o.matrix_world @ p - (c + n * 5 + t * x + V((0, 0, z)))).length < 9.0:
                mal += 1
print(f"[PUERTA] {mal} de {total} rayos tropiezan -> {'LIBRE' if not mal else 'OBSTRUIDA'}")
sys.exit(1 if mal else 0)
