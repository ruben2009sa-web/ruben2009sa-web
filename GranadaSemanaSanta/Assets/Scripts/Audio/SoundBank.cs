using UnityEngine;

namespace Granada.Audio
{
    /// <summary>
    /// All of the game's sound effects are synthesised at load time rather than shipped as
    /// audio files: the knocker of the llamador, the bells of San Pedro, the murmur of the
    /// street, the shuffle of a cuadrilla's feet and the shout that greets a levantá.
    /// </summary>
    public class SoundBank
    {
        public AudioClip Llamador;
        public AudioClip Campana;
        public AudioClip MurmulloCalle;
        public AudioClip Pasos;
        public AudioClip Vitor;        // "¡Guapa!" — a shout, as a burst of voices
        public AudioClip Roce;         // the paso scraping a wall
        public AudioClip Aplauso;

        const int Rate = 44100;
        static uint _rng = 0x2468ACE0;

        static float Noise()
        {
            _rng ^= _rng << 13; _rng ^= _rng >> 17; _rng ^= _rng << 5;
            return ((_rng & 0xFFFF) / 32768f) - 1f;
        }

        public static SoundBank Build()
        {
            var b = new SoundBank();
            b.Llamador = MakeLlamador();
            b.Campana = MakeCampana();
            b.MurmulloCalle = MakeMurmullo();
            b.Pasos = MakePasos();
            b.Vitor = MakeVoces(1.15f, 0.55f);
            b.Aplauso = MakeAplauso();
            b.Roce = MakeRoce();
            return b;
        }

        static AudioClip FromSamples(string name, float[] data)
        {
            var clip = AudioClip.Create(name, data.Length, 1, Rate, false);
            if (clip != null) clip.SetData(data, 0);
            return clip;
        }

        /// <summary>Three knocks of the llamador: hard, woody, and dead.</summary>
        static AudioClip MakeLlamador()
        {
            int n = Rate * 2;
            var d = new float[n];
            int[] hits = { 0, (int)(Rate * 0.42f), (int)(Rate * 0.84f) };
            for (int h = 0; h < hits.Length; h++)
            {
                for (int i = 0; i < Rate / 3 && hits[h] + i < n; i++)
                {
                    float t = i / (float)Rate;
                    float env = Mathf.Exp(-t * 26f);
                    float s = Mathf.Sin(t * 2f * Mathf.PI * 210f) * 0.5f
                            + Mathf.Sin(t * 2f * Mathf.PI * 470f) * 0.3f
                            + Noise() * Mathf.Exp(-t * 150f) * 0.5f;
                    d[hits[h] + i] += s * env * 0.7f;
                }
            }
            return FromSamples("Llamador", d);
        }

        /// <summary>A bronze bell: inharmonic partials, long decay.</summary>
        static AudioClip MakeCampana()
        {
            int n = Rate * 4;
            var d = new float[n];
            float[] partials = { 1f, 2.02f, 2.73f, 4.07f, 5.41f, 6.8f };
            float[] levels = { 1f, 0.6f, 0.45f, 0.3f, 0.2f, 0.12f };
            float f0 = 392f;
            for (int i = 0; i < n; i++)
            {
                float t = i / (float)Rate;
                float s = 0f;
                for (int p = 0; p < partials.Length; p++)
                    s += Mathf.Sin(t * 2f * Mathf.PI * f0 * partials[p]) * levels[p]
                         * Mathf.Exp(-t * (1.1f + p * 0.75f));
                d[i] = s * 0.26f;
            }
            return FromSamples("Campana", d);
        }

        /// <summary>A seamless loop of distant voices, the sound a packed street makes.</summary>
        static AudioClip MakeMurmullo()
        {
            int n = Rate * 6;
            var d = new float[n];
            float lp1 = 0f, lp2 = 0f;
            for (int i = 0; i < n; i++)
            {
                float s = Noise();
                lp1 += (s - lp1) * 0.035f;       // heavy low pass: voices through a crowd
                lp2 += (lp1 - lp2) * 0.09f;
                float t = i / (float)Rate;
                // slow swells, as conversation rises and falls
                float swell = 0.65f + 0.35f * Mathf.Sin(t * 0.7f) * Mathf.Sin(t * 0.23f + 1.3f);
                d[i] = lp2 * 5.5f * swell;
            }
            // cross-fade the ends so the loop does not click
            int fade = Rate / 2;
            for (int i = 0; i < fade; i++)
            {
                float k = i / (float)fade;
                d[i] = Mathf.Lerp(d[n - fade + i], d[i], k);
            }
            return FromSamples("MurmulloCalle", d);
        }

        /// <summary>The shuffle of many feet on stone — one step.</summary>
        static AudioClip MakePasos()
        {
            int n = Rate / 3;
            var d = new float[n];
            float lp = 0f;
            for (int i = 0; i < n; i++)
            {
                float t = i / (float)Rate;
                float s = Noise();
                lp += (s - lp) * 0.25f;
                d[i] = lp * Mathf.Exp(-t * 19f) * 0.75f;
            }
            return FromSamples("Pasos", d);
        }

        /// <summary>A burst of voices: the street answering a levantá.</summary>
        static AudioClip MakeVoces(float length, float level)
        {
            int n = (int)(Rate * length);
            var d = new float[n];
            float lp = 0f;
            for (int i = 0; i < n; i++)
            {
                float t = i / (float)Rate;
                float env = Mathf.Min(1f, t * 9f) * Mathf.Exp(-t * 2.3f);
                float s = Noise();
                lp += (s - lp) * 0.12f;
                // a formant-ish wobble so it reads as voices and not as wind
                float vowel = Mathf.Sin(t * 2f * Mathf.PI * (430f + Mathf.Sin(t * 7f) * 60f));
                d[i] = (lp * 3.2f + vowel * 0.18f) * env * level;
            }
            return FromSamples("Vitor", d);
        }

        static AudioClip MakeAplauso()
        {
            int n = (int)(Rate * 2.4f);
            var d = new float[n];
            for (int i = 0; i < n; i++)
            {
                float t = i / (float)Rate;
                float env = Mathf.Min(1f, t * 12f) * Mathf.Exp(-t * 1.5f);
                // dense random claps
                float clap = Mathf.Abs(Noise()) > 0.986f ? 1f : 0f;
                d[i] = (Noise() * 0.35f + clap * Noise()) * env * 0.5f;
            }
            return FromSamples("Aplauso", d);
        }

        static AudioClip MakeRoce()
        {
            int n = (int)(Rate * 0.8f);
            var d = new float[n];
            float lp = 0f;
            for (int i = 0; i < n; i++)
            {
                float t = i / (float)Rate;
                float s = Noise();
                lp += (s - lp) * 0.6f;
                d[i] = lp * Mathf.Exp(-t * 4.5f) * 0.55f;
            }
            return FromSamples("Roce", d);
        }
    }
}
