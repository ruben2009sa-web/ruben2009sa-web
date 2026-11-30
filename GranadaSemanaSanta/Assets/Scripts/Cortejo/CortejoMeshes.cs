using UnityEngine;
using Granada.Core;
using Granada.Data;
using Granada.Util;

namespace Granada.Cortejo
{
    /// <summary>
    /// Shared meshes for the cortege. Each kind of member is built once and reused by every
    /// body of that kind, so a hundred and fifty nazarenos cost a handful of meshes.
    /// </summary>
    public class CortejoMeshes
    {
        public Mesh[] NazarenoBodies;
        public Mesh NazarenoFlame;
        public Mesh CruzDeGuia;
        public Mesh Insignia;
        public Mesh Estandarte;
        public Mesh Ciriales, CirialesFlame;
        public Mesh Presidencia;
        public Mesh Acolito, AcolitoFlame;
        public Mesh Monaguillo;
        public Mesh Capataz;

        public static CortejoMeshes Build(MaterialLibrary mats, GameConfig cfg)
        {
            var m = new CortejoMeshes();

            // Four slightly different nazarenos so the tramos are not a row of clones.
            m.NazarenoBodies = new Mesh[4];
            for (int i = 0; i < 4; i++)
            {
                var mb = new MeshBuilder();
                var flame = new MeshBuilder();
                float h = 1.70f + i * 0.035f;
                Color robe = Palette.NazarenoRobe * (0.92f + i * 0.045f);
                FigureMesh.Nazareno(mb, robe, Palette.NazarenoBelt, robe * 0.88f, true, h);
                // the cirio carried in the right hand, at the angle a nazareno holds it
                FigureMesh.Cirio(mb, flame, new Vector3(0.26f, h * 0.52f, 0.06f), 0.92f);
                m.NazarenoBodies[i] = mb.ToMesh("Nazareno" + i);
                if (i == 0) m.NazarenoFlame = flame.ToMesh("LlamaCirio");
            }

            m.CruzDeGuia = BuildCruzDeGuia();
            m.Insignia = BuildInsignia(Palette.PalioVelvet, "Insignia");
            m.Estandarte = BuildEstandarte();

            var cb = new MeshBuilder(); var cf = new MeshBuilder();
            FigureMesh.Nazareno(cb, Palette.NazarenoRobe * 0.95f, Palette.NazarenoBelt,
                                Palette.NazarenoRobe * 0.85f, true, 1.74f);
            // a cirial: tall candle on a staff
            cb.AddCylinder(new Vector3(0.28f, 0f, 0.05f), 0.028f, 1.72f, 6, Palette.Silver);
            cb.AddCylinder(new Vector3(0.28f, 1.72f, 0.05f), 0.07f, 0.1f, 8, Palette.Silver);
            cf.AddCone(new Vector3(0.28f, 1.86f, 0.05f), 0.03f, 0.11f, 5, Palette.Flame);
            m.Ciriales = cb.ToMesh("Cirial");
            m.CirialesFlame = cf.ToMesh("LlamaCirial");

            var ab = new MeshBuilder(); var af = new MeshBuilder();
            // acólito: alb and dalmatic rather than a capirote
            ab.AddCone(new Vector3(0f, 0f, 0f), 0.27f, 1.26f, 9, Palette.Flowers * 0.95f);
            ab.AddBox(new Vector3(0f, 1.18f, 0f), new Vector3(0.40f, 0.34f, 0.24f), Palette.PalioVelvet);
            ab.AddBox(new Vector3(0f, 1.46f, 0f), new Vector3(0.19f, 0.22f, 0.21f), Palette.Skin[1]);
            ab.AddBox(new Vector3(0f, 1.56f, -0.01f), new Vector3(0.20f, 0.09f, 0.22f), Palette.Hair[0]);
            FigureMesh.Cirio(ab, af, new Vector3(0.24f, 0.95f, 0.08f), 0.8f);
            m.Acolito = ab.ToMesh("Acolito");
            m.AcolitoFlame = af.ToMesh("LlamaAcolito");

            var mg = new MeshBuilder();
            mg.AddCone(new Vector3(0f, 0f, 0f), 0.22f, 1.02f, 8, Palette.Flowers * 0.92f);
            mg.AddBox(new Vector3(0f, 0.96f, 0f), new Vector3(0.33f, 0.28f, 0.2f), Palette.PalioVelvet * 1.2f);
            mg.AddBox(new Vector3(0f, 1.20f, 0f), new Vector3(0.17f, 0.19f, 0.18f), Palette.Skin[3]);
            mg.AddBox(new Vector3(0f, 1.29f, -0.01f), new Vector3(0.18f, 0.08f, 0.19f), Palette.Hair[1]);
            // the incense boat and censer
            mg.AddCylinder(new Vector3(0.2f, 0.62f, 0.12f), 0.07f, 0.14f, 8, Palette.Gold);
            m.Monaguillo = mg.ToMesh("Monaguillo");

            var pb = new MeshBuilder();
            // presidencia: dark suit, no hood
            FigureMesh.Torso(pb, Palette.NazarenoRobe * 1.1f, Palette.Skin[1], Palette.Hair[2], 0.44f, 0.62f);
            pb.AddBox(new Vector3(-0.12f, -0.43f, 0f), new Vector3(0.16f, 0.86f, 0.17f), Palette.NazarenoRobe);
            pb.AddBox(new Vector3(0.12f, -0.43f, 0f), new Vector3(0.16f, 0.86f, 0.17f), Palette.NazarenoRobe);
            // lift the whole figure so its feet stand on the ground
            m.Presidencia = Raise(pb, 0.88f, "Presidencia");

            var kb = new MeshBuilder();
            FigureMesh.Torso(kb, Palette.NazarenoRobe * 1.15f, Palette.Skin[2], Palette.Hair[0], 0.46f, 0.64f);
            kb.AddBox(new Vector3(-0.12f, -0.43f, 0f), new Vector3(0.16f, 0.86f, 0.17f), Palette.NazarenoRobe);
            kb.AddBox(new Vector3(0.12f, -0.43f, 0f), new Vector3(0.16f, 0.86f, 0.17f), Palette.NazarenoRobe);
            // the capataz's vara
            kb.AddCylinder(new Vector3(0.3f, -0.86f, 0.05f), 0.022f, 1.55f, 6, Palette.DoorWood);
            m.Capataz = Raise(kb, 0.88f, "Capataz");

            return m;
        }

        static Mesh Raise(MeshBuilder mb, float y, string name)
        {
            Mesh mesh = mb.ToMesh(name);
            var verts = mesh.vertices;
            if (verts != null)
            {
                for (int i = 0; i < verts.Length; i++) verts[i] = verts[i] + new Vector3(0f, y, 0f);
                mesh.vertices = verts;
                mesh.RecalculateBounds();
            }
            return mesh;
        }

        static Mesh BuildCruzDeGuia()
        {
            var mb = new MeshBuilder();
            mb.AddCylinder(new Vector3(0f, 0f, 0f), 0.035f, 2.05f, 6, Palette.DoorWood);
            mb.AddBox(new Vector3(0f, 2.45f, 0f), new Vector3(0.1f, 0.92f, 0.1f), Palette.GoldDark);
            mb.AddBox(new Vector3(0f, 2.62f, 0f), new Vector3(0.62f, 0.1f, 0.1f), Palette.GoldDark);
            // the figure carrying it
            FigureMesh.Nazareno(mb, Palette.NazarenoRobe, Palette.NazarenoBelt,
                                Palette.NazarenoRobe * 0.86f, true, 1.76f);
            return mb.ToMesh("CruzDeGuia");
        }

        static Mesh BuildInsignia(Color cloth, string name)
        {
            var mb = new MeshBuilder();
            FigureMesh.Nazareno(mb, Palette.NazarenoRobe * 0.97f, Palette.NazarenoBelt,
                                Palette.NazarenoRobe * 0.85f, true, 1.75f);
            mb.AddCylinder(new Vector3(0f, 0.9f, 0.1f), 0.03f, 1.5f, 6, Palette.Silver);
            mb.AddBox(new Vector3(0f, 2.48f, 0.1f), new Vector3(0.52f, 0.42f, 0.04f), cloth);
            mb.AddBox(new Vector3(0f, 2.48f, 0.08f), new Vector3(0.36f, 0.28f, 0.03f), Palette.Gold);
            return mb.ToMesh(name);
        }

        static Mesh BuildEstandarte()
        {
            var mb = new MeshBuilder();
            FigureMesh.Nazareno(mb, Palette.NazarenoRobe * 0.97f, Palette.NazarenoBelt,
                                Palette.NazarenoRobe * 0.85f, true, 1.75f);
            mb.AddCylinder(new Vector3(0f, 0.9f, 0.1f), 0.032f, 1.8f, 6, Palette.DoorWood);
            mb.AddBox(new Vector3(0f, 2.68f, 0.1f), new Vector3(0.62f, 0.07f, 0.07f), Palette.Gold);
            // the hanging banner, with a scalloped lower edge
            for (int i = 0; i < 8; i++)
            {
                float x = Mathf.Lerp(-0.28f, 0.28f, i / 7f);
                float drop = 0.9f - Mathf.Abs(Mathf.Sin(i * 0.8f)) * 0.1f;
                mb.AddBox(new Vector3(x, 2.64f - drop * 0.5f, 0.1f),
                          new Vector3(0.085f, drop, 0.02f), Palette.PalioVelvet * 1.05f);
            }
            return mb.ToMesh("Estandarte");
        }

        public void Get(MemberKind kind, Rnd rnd, out Mesh body, out Mesh flame)
        {
            flame = null;
            switch (kind)
            {
                case MemberKind.Nazareno:
                    body = NazarenoBodies[rnd.RangeInt(0, NazarenoBodies.Length)];
                    flame = NazarenoFlame;
                    return;
                case MemberKind.CruzDeGuia: body = CruzDeGuia; return;
                case MemberKind.Insignia: body = Insignia; return;
                case MemberKind.Estandarte: body = Estandarte; return;
                case MemberKind.Ciriales: body = Ciriales; flame = CirialesFlame; return;
                case MemberKind.Acolito: body = Acolito; flame = AcolitoFlame; return;
                case MemberKind.Monaguillo: body = Monaguillo; return;
                case MemberKind.Presidencia: body = Presidencia; return;
                case MemberKind.Capataz: body = Capataz; return;
            }
            body = Presidencia;
        }
    }
}
