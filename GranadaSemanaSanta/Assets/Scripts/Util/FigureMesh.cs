using UnityEngine;
using Granada.Data;

namespace Granada.Util
{
    /// <summary>
    /// Builds the people. Every figure in the game is assembled from these parts, which
    /// keeps a nazareno, a costalero, a bandsman and a spectator on the same budget and
    /// lets them all share one material.
    /// </summary>
    public static class FigureMesh
    {
        public const float AdultHeight = 1.73f;

        /// <summary>A leg from the hip down, built along -Y from the origin.</summary>
        public static void Leg(MeshBuilder mb, Color trouser, Color shoe, float length = 0.86f)
        {
            float thigh = length * 0.52f;
            float shin = length * 0.48f;
            mb.AddBox(new Vector3(0f, -thigh * 0.5f, 0f), new Vector3(0.14f, thigh, 0.15f), trouser);
            mb.AddBox(new Vector3(0f, -thigh - shin * 0.5f, 0f), new Vector3(0.12f, shin, 0.13f), trouser * 0.94f);
            mb.AddBox(new Vector3(0f, -length - 0.03f, 0.03f), new Vector3(0.12f, 0.07f, 0.26f), shoe);
        }

        /// <summary>An arm from the shoulder down, built along -Y from the origin.</summary>
        public static void Arm(MeshBuilder mb, Color sleeve, Color skin, float length = 0.68f)
        {
            float upper = length * 0.52f;
            float fore = length * 0.48f;
            mb.AddBox(new Vector3(0f, -upper * 0.5f, 0f), new Vector3(0.11f, upper, 0.12f), sleeve);
            mb.AddBox(new Vector3(0f, -upper - fore * 0.5f, 0f), new Vector3(0.095f, fore, 0.10f), sleeve * 0.95f);
            mb.AddBox(new Vector3(0f, -length - 0.05f, 0f), new Vector3(0.09f, 0.11f, 0.09f), skin);
        }

        /// <summary>Torso and head, standing on the origin at hip height.</summary>
        public static void Torso(MeshBuilder mb, Color shirt, Color skin, Color hair,
                                 float shoulders = 0.42f, float height = 0.60f)
        {
            mb.AddBox(new Vector3(0f, height * 0.5f, 0f), new Vector3(shoulders, height, 0.24f), shirt);
            mb.AddBox(new Vector3(0f, height + 0.07f, 0f), new Vector3(0.12f, 0.14f, 0.12f), skin);
            mb.AddBox(new Vector3(0f, height + 0.24f, 0f), new Vector3(0.19f, 0.22f, 0.21f), skin);
            mb.AddBox(new Vector3(0f, height + 0.33f, -0.015f), new Vector3(0.20f, 0.10f, 0.22f), hair);
        }

        /// <summary>
        /// A nazareno: the túnica falls as one cone to the ground, the capirote rises 70 cm
        /// above the head, and the whole figure reads as a silhouette by candlelight.
        /// </summary>
        public static void Nazareno(MeshBuilder mb, Color robe, Color belt, Color hood,
                                    bool capirote, float height = 1.78f)
        {
            float robeH = height * 0.80f;
            // túnica: slightly flared, with a hint of fold
            mb.AddCone(new Vector3(0f, 0f, 0f), 0.30f, robeH, 9, robe);
            mb.AddCylinder(new Vector3(0f, 0f, 0f), 0.285f, robeH * 0.55f, 9, robe * 0.97f);
            // cíngulo / esparto belt
            mb.AddCylinder(new Vector3(0f, robeH * 0.52f, 0f), 0.225f, 0.07f, 9, belt);

            // shoulders and the hood
            mb.AddBox(new Vector3(0f, robeH * 0.88f, 0f), new Vector3(0.40f, 0.26f, 0.24f), robe);

            if (capirote)
            {
                // the cone of the capirote, with the antifaz falling over the shoulders
                mb.AddCone(new Vector3(0f, robeH * 0.99f, 0f), 0.145f, 0.72f, 8, hood);
                mb.AddBox(new Vector3(0f, robeH * 1.02f, 0.01f), new Vector3(0.27f, 0.34f, 0.26f), hood);
                mb.AddBox(new Vector3(0f, robeH * 0.92f, -0.04f), new Vector3(0.34f, 0.30f, 0.16f), hood * 0.94f);
            }
            else
            {
                // capa caída: hood down on the back, face visible
                mb.AddBox(new Vector3(0f, robeH * 1.03f, 0f), new Vector3(0.20f, 0.23f, 0.21f), Palette.Skin[1]);
                mb.AddBox(new Vector3(0f, robeH * 0.95f, -0.12f), new Vector3(0.30f, 0.26f, 0.12f), hood);
            }
        }

        /// <summary>A lit candle, built upwards from the origin.</summary>
        public static void Cirio(MeshBuilder body, MeshBuilder flame, Vector3 at, float length = 0.95f)
        {
            body.AddCylinder(at, 0.022f, length, 6, Palette.Wax);
            body.AddCylinder(at + Vector3.down * 0.06f, 0.05f, 0.07f, 8, Palette.Gold);  // bobeche
            flame.AddCone(at + Vector3.up * length, 0.02f, 0.075f, 5, Palette.Flame);
        }

        /// <summary>A plain standing spectator, cheap enough to bake hundreds into one mesh.</summary>
        public static void Spectator(MeshBuilder mb, Vector3 at, float facing, Color clothes,
                                     Color skin, Color hair, float scale, bool arms)
        {
            Quaternion rot = Quaternion.Euler(0f, facing, 0f);
            float legs = 0.84f * scale;
            float torso = 0.58f * scale;

            mb.AddBox(at + Vector3.up * (legs * 0.5f), new Vector3(0.26f, legs, 0.20f) * scale,
                      rot, clothes * 0.75f);
            mb.AddBox(at + Vector3.up * (legs + torso * 0.5f), new Vector3(0.40f, torso, 0.23f) * scale,
                      rot, clothes);
            mb.AddBox(at + Vector3.up * (legs + torso + 0.06f * scale),
                      new Vector3(0.11f, 0.12f, 0.11f) * scale, rot, skin);
            mb.AddBox(at + Vector3.up * (legs + torso + 0.21f * scale),
                      new Vector3(0.18f, 0.21f, 0.20f) * scale, rot, skin);
            mb.AddBox(at + Vector3.up * (legs + torso + 0.30f * scale),
                      new Vector3(0.19f, 0.09f, 0.21f) * scale, rot, hair);

            if (arms)
            {
                for (int s = -1; s <= 1; s += 2)
                    mb.AddBox(at + Vector3.up * (legs + torso * 0.55f) + rot * new Vector3(s * 0.24f * scale, 0f, 0f),
                              new Vector3(0.10f, torso * 0.95f, 0.11f) * scale, rot, clothes * 0.92f);
            }
        }
    }
}
