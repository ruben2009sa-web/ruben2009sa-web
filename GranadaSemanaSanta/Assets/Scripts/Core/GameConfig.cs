using UnityEngine;

namespace Granada.Core
{
    public enum QualityTier { Low, Medium, High }

    public enum GameMode
    {
        /// <summary>Full estación de penitencia: salida, ida, Carrera Oficial, regreso, entrada.</summary>
        Procesion,
        /// <summary>Free roam through Granada with the paso, no schedule.</summary>
        Libre,
        /// <summary>Watch the procession run itself from any camera.</summary>
        Espectador,
        /// <summary>Plan the cortege, the band and the timetable, then run it.</summary>
        Gestion
    }

    /// <summary>
    /// Device-facing tuning. Values are chosen so that a mid-range Android phone keeps a
    /// stable frame time: the counts below are what the city generator and crowd manager
    /// are allowed to spend.
    /// </summary>
    public class GameConfig
    {
        public QualityTier Tier = QualityTier.Medium;
        public GameMode Mode = GameMode.Procesion;
        public Granada.Paso.PasoKind Paso = Granada.Paso.PasoKind.Palio;

        // --- world ---
        public float BuildRadius = 420f;         // metres of city generated around the route
        public bool GenerateBuildings = true;
        public bool GenerateProps = true;

        // --- cortege ---
        public int NazarenosPerTramo = 14;
        public int TramoCount = 6;
        public int BandSize = 26;
        public int CostaleroCount = 36;

        // --- crowd ---
        public int MaxSpectators = 900;
        public float CrowdSpacing = 1.1f;

        // --- lighting ---
        public int MaxRealtimeLights = 10;
        public bool Shadows = true;
        public float LampLightRadius = 70f;      // lamps closer than this to the camera light up

        public static GameConfig For(QualityTier tier)
        {
            var c = new GameConfig { Tier = tier };
            switch (tier)
            {
                case QualityTier.Low:
                    c.BuildRadius = 240f;
                    c.NazarenosPerTramo = 8;
                    c.TramoCount = 4;
                    c.BandSize = 14;
                    c.CostaleroCount = 24;
                    c.MaxSpectators = 260;
                    c.CrowdSpacing = 1.9f;
                    c.MaxRealtimeLights = 3;
                    c.Shadows = false;
                    c.LampLightRadius = 34f;
                    break;
                case QualityTier.Medium:
                    c.BuildRadius = 360f;
                    c.NazarenosPerTramo = 12;
                    c.TramoCount = 5;
                    c.BandSize = 20;
                    c.CostaleroCount = 32;
                    c.MaxSpectators = 520;
                    c.CrowdSpacing = 1.4f;
                    c.MaxRealtimeLights = 6;
                    c.Shadows = true;
                    c.LampLightRadius = 52f;
                    break;
                case QualityTier.High:
                    c.BuildRadius = 520f;
                    c.NazarenosPerTramo = 16;
                    c.TramoCount = 7;
                    c.BandSize = 30;
                    c.CostaleroCount = 40;
                    c.MaxSpectators = 1100;
                    c.CrowdSpacing = 1.0f;
                    c.MaxRealtimeLights = 12;
                    c.Shadows = true;
                    c.LampLightRadius = 80f;
                    break;
            }
            return c;
        }

        /// <summary>Picks a tier from what the device reports, then lets the player override.</summary>
        public static QualityTier DetectTier()
        {
            int mem = SystemInfo.systemMemorySize;       // MB
            int gfx = SystemInfo.graphicsMemorySize;     // MB
            int cores = SystemInfo.processorCount;

            if (mem >= 5500 && gfx >= 1500 && cores >= 8) return QualityTier.High;
            if (mem >= 3000 && cores >= 6) return QualityTier.Medium;
            return QualityTier.Low;
        }
    }
}
