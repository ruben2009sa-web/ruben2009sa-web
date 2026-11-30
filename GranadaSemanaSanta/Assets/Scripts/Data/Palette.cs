using UnityEngine;

namespace Granada.Data
{
    /// <summary>
    /// Colour palette for a Granada Holy Week night: warm sandstone and whitewash under
    /// sodium street lighting, with the deep blue of the sky bouncing into the shadows.
    /// </summary>
    public static class Palette
    {
        // --- city ---
        public static readonly Color Asphalt      = new Color(0.17f, 0.165f, 0.175f);
        public static readonly Color Cobble       = new Color(0.26f, 0.245f, 0.235f);
        public static readonly Color CobbleDark   = new Color(0.20f, 0.19f, 0.185f);
        public static readonly Color Pavement     = new Color(0.42f, 0.40f, 0.375f);
        public static readonly Color Kerb         = new Color(0.52f, 0.50f, 0.47f);
        public static readonly Color PlazaStone   = new Color(0.47f, 0.44f, 0.40f);
        public static readonly Color Water        = new Color(0.10f, 0.16f, 0.19f);

        // --- facades ---
        public static readonly Color[] Facades =
        {
            new Color(0.80f, 0.74f, 0.64f), // albero
            new Color(0.86f, 0.83f, 0.77f), // whitewash
            new Color(0.72f, 0.62f, 0.52f), // ochre
            new Color(0.78f, 0.69f, 0.58f),
            new Color(0.66f, 0.58f, 0.52f), // stone
            new Color(0.84f, 0.78f, 0.70f),
            new Color(0.70f, 0.66f, 0.62f),
            new Color(0.82f, 0.71f, 0.56f)
        };

        public static readonly Color RoofTile     = new Color(0.44f, 0.26f, 0.18f);
        public static readonly Color RoofTileDark = new Color(0.34f, 0.20f, 0.15f);
        public static readonly Color WindowDark   = new Color(0.08f, 0.08f, 0.10f);
        public static readonly Color WindowLit    = new Color(1.00f, 0.78f, 0.42f);
        public static readonly Color Balcony      = new Color(0.14f, 0.13f, 0.12f);
        public static readonly Color DoorWood     = new Color(0.23f, 0.15f, 0.10f);

        // --- monuments ---
        public static readonly Color CathedralStone = new Color(0.80f, 0.74f, 0.61f);
        public static readonly Color ChurchStone    = new Color(0.74f, 0.67f, 0.55f);
        public static readonly Color ChurchTrim     = new Color(0.86f, 0.82f, 0.72f);

        // --- vegetation / props ---
        public static readonly Color Trunk        = new Color(0.22f, 0.17f, 0.12f);
        public static readonly Color Foliage      = new Color(0.14f, 0.24f, 0.13f);
        public static readonly Color LampPost     = new Color(0.10f, 0.10f, 0.11f);
        public static readonly Color LampGlass    = new Color(1.00f, 0.80f, 0.45f);
        public static readonly Color ChairWood    = new Color(0.35f, 0.24f, 0.15f);
        public static readonly Color Metal        = new Color(0.30f, 0.30f, 0.32f);
        public static readonly Color Barrier      = new Color(0.45f, 0.45f, 0.48f);

        // --- the paso ---
        public static readonly Color Gold         = new Color(0.86f, 0.68f, 0.26f);
        public static readonly Color GoldDark     = new Color(0.56f, 0.42f, 0.14f);
        public static readonly Color Silver       = new Color(0.78f, 0.80f, 0.84f);
        public static readonly Color PalioVelvet  = new Color(0.30f, 0.06f, 0.12f);
        public static readonly Color PalioBlue    = new Color(0.07f, 0.10f, 0.32f);
        public static readonly Color Wax          = new Color(0.97f, 0.94f, 0.85f);
        public static readonly Color Flame        = new Color(1.00f, 0.72f, 0.32f);
        public static readonly Color Flowers      = new Color(0.92f, 0.90f, 0.86f);
        public static readonly Color FlowerStem   = new Color(0.18f, 0.30f, 0.16f);
        public static readonly Color Faldon       = new Color(0.33f, 0.07f, 0.13f);

        // --- people ---
        public static readonly Color NazarenoRobe = new Color(0.14f, 0.13f, 0.16f);
        public static readonly Color NazarenoBelt = new Color(0.72f, 0.64f, 0.44f);
        public static readonly Color CostaleroShirt = new Color(0.80f, 0.78f, 0.72f);
        public static readonly Color CostaleroTrouser = new Color(0.22f, 0.22f, 0.26f);
        public static readonly Color BandJacket   = new Color(0.10f, 0.11f, 0.20f);
        public static readonly Color BandTrim     = new Color(0.78f, 0.66f, 0.26f);
        public static readonly Color Brass        = new Color(0.82f, 0.64f, 0.22f);
        public static readonly Color DrumShell    = new Color(0.86f, 0.86f, 0.88f);

        public static readonly Color[] Skin =
        {
            new Color(0.84f, 0.67f, 0.54f),
            new Color(0.76f, 0.58f, 0.45f),
            new Color(0.66f, 0.48f, 0.36f),
            new Color(0.88f, 0.73f, 0.61f),
            new Color(0.52f, 0.37f, 0.28f)
        };

        public static readonly Color[] Hair =
        {
            new Color(0.09f, 0.07f, 0.06f),
            new Color(0.21f, 0.14f, 0.09f),
            new Color(0.36f, 0.26f, 0.17f),
            new Color(0.55f, 0.55f, 0.56f)
        };

        public static readonly Color[] CrowdClothes =
        {
            new Color(0.16f, 0.17f, 0.22f), new Color(0.28f, 0.14f, 0.16f),
            new Color(0.12f, 0.20f, 0.24f), new Color(0.35f, 0.33f, 0.30f),
            new Color(0.10f, 0.10f, 0.12f), new Color(0.42f, 0.38f, 0.33f),
            new Color(0.20f, 0.25f, 0.20f), new Color(0.30f, 0.28f, 0.36f)
        };

        // --- lighting ---
        public static readonly Color NightSky     = new Color(0.045f, 0.055f, 0.095f);
        public static readonly Color NightAmbient = new Color(0.14f, 0.15f, 0.22f);
        public static readonly Color MoonLight    = new Color(0.52f, 0.58f, 0.78f);
        public static readonly Color StreetLight  = new Color(1.00f, 0.73f, 0.40f);
        public static readonly Color CandleLight  = new Color(1.00f, 0.66f, 0.30f);
        public static readonly Color Fog          = new Color(0.07f, 0.08f, 0.13f);
    }
}
