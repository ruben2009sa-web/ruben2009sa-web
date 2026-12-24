"""
Lo que Unity no dibuja. Importa los FBX exportados y pinta de rojo las caras vistas por
detras (Blender las muestra; el shader Standard, no). Tambien mide UV y pesos.
  blender --background --python revisar_caras.py -- Modelo...
"""
import bpy, sys, os, math
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PROY = os.path.dirname(RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "scripts", "lib"))
import grender
MOD = os.environ.get("MODELOS") or os.path.join(PROY, "Assets", "Resources", "Art", "Models")
nombres = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [f[:-4] for f in sorted(os.listdir(MOD)) if f.endswith(".fbx")]
for n in nombres:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(MOD, n + ".fbx"))
    m = bpy.data.materials.new("caras"); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    g, a, b, x, o = (t.nodes.new(k) for k in ("ShaderNodeNewGeometry", "ShaderNodeBsdfDiffuse", "ShaderNodeEmission", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
    b.inputs[0].default_value = (1, 0, 0, 1); b.inputs[1].default_value = 2
    for u, v in ((g.outputs["Backfacing"], x.inputs[0]), (a.outputs[0], x.inputs[1]), (b.outputs[0], x.inputs[2]), (x.outputs[0], o.inputs[0])): t.links.new(u, v)
    obs = [q for q in bpy.data.objects if q.type == 'MESH']
    for q in obs:
        q.data.materials.clear(); q.data.materials.append(m)
        for p in q.data.polygons: p.material_index = 0
        q.hide_render = q.name.endswith("_LOD1")
        sin = sum(1 for v in q.data.vertices if not v.groups) if q.vertex_groups else 0
        uv = q.data.uv_layers[0].data if q.data.uv_layers else []
        fuera = sum(1 for d in uv if not (-.001 <= d.uv.x <= 1.001 and -.001 <= d.uv.y <= 1.001))
        print(f"[CARAS] {q.name}: {sum(len(p.vertices)-2 for p in q.data.polygons)} tri, sin peso {sin}, uv fuera {fuera}, alto {q.dimensions.z:.2f}")
    vis = [q for q in obs if not q.hide_render]
    for k, ang in enumerate((20, 200)):
        grender.preview(vis, os.path.join(os.environ.get("SALIDA", "/tmp"), f"caras_{n}_{k}.png"), angulo=ang, elevacion=8, size=(420, 520), samples=6)
