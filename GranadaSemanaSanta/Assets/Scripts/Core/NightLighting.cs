using System.Collections.Generic;
using UnityEngine;
using Granada.Data;

namespace Granada.Core
{
    /// <summary>
    /// A Holy Week night in Granada: no sun, a thin moon, a deep blue bounce off the sky,
    /// and warm sodium pools from the street lamps. Only the lamps near the camera are
    /// real lights — the rest are emissive geometry — which is what keeps a scene with
    /// two hundred lamps inside a phone's light budget.
    /// </summary>
    public class NightLighting : MonoBehaviour
    {
        class Lamp
        {
            public Vector3 Position;
            public Light Light;
        }

        readonly List<Vector3> _positions = new List<Vector3>();
        readonly List<Lamp> _pool = new List<Lamp>();
        Transform _camera;
        GameConfig _cfg;
        float _refresh;
        int[] _best;
        float[] _bestDist;

        public static NightLighting Build(IList<Vector3> lampPositions, Transform camera,
                                          GameConfig cfg, Transform parent)
        {
            // --- ambient and fog ---
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = Palette.NightAmbient;
            RenderSettings.ambientEquatorColor = Palette.NightAmbient * 0.75f;
            RenderSettings.ambientGroundColor = new Color(0.06f, 0.06f, 0.08f);
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogColor = Palette.Fog;
            RenderSettings.fogStartDistance = cfg.Tier == QualityTier.Low ? 45f : 70f;
            RenderSettings.fogEndDistance = cfg.Tier == QualityTier.Low ? 190f : 330f;

            // --- the moon ---
            var moonGo = new GameObject("Luna");
            moonGo.transform.SetParent(parent, false);
            moonGo.transform.rotation = Quaternion.Euler(38f, 142f, 0f);
            var moon = moonGo.AddComponent<Light>();
            moon.type = LightType.Directional;
            moon.color = Palette.MoonLight;
            moon.intensity = 0.26f;
            moon.shadows = cfg.Shadows ? LightShadows.Soft : LightShadows.None;
            moon.shadowStrength = 0.55f;

            var go = new GameObject("IluminacionNocturna");
            go.transform.SetParent(parent, false);
            var nl = go.AddComponent<NightLighting>();
            nl._camera = camera;
            nl._cfg = cfg;
            nl._positions.AddRange(lampPositions);

            // A fixed pool of real lights, moved to whichever lamps are closest.
            int poolSize = Mathf.Max(2, cfg.MaxRealtimeLights - 2);
            for (int i = 0; i < poolSize; i++)
            {
                var lightGo = new GameObject("LuzFarola_" + i);
                lightGo.transform.SetParent(go.transform, false);
                var l = lightGo.AddComponent<Light>();
                l.type = LightType.Point;
                l.color = Palette.StreetLight;
                l.intensity = 2.4f;
                l.range = 17f;
                l.shadows = LightShadows.None;
                l.enabled = false;
                nl._pool.Add(new Lamp { Light = l });
            }
            nl._best = new int[Mathf.Max(1, poolSize)];
            nl._bestDist = new float[Mathf.Max(1, poolSize)];

            QualitySettings.pixelLightCount = cfg.MaxRealtimeLights;
            QualitySettings.shadowDistance = cfg.Tier == QualityTier.High ? 60f : 32f;
            return nl;
        }

        void Update()
        {
            _refresh -= Time.deltaTime;
            if (_refresh > 0f || _camera == null) return;
            _refresh = 0.4f;

            Vector3 eye = _camera.position;
            float radius = _cfg.LampLightRadius;
            float r2 = radius * radius;

            // Keep the N nearest lamps lit. An insertion into a small fixed array beats
            // sorting every lamp in the city on each refresh.
            int poolCount = _pool.Count;
            for (int i = 0; i < poolCount; i++)
            {
                _best[i] = -1;
                _bestDist[i] = float.MaxValue;
            }

            for (int i = 0; i < _positions.Count; i++)
            {
                float d2 = (_positions[i] - eye).sqrMagnitude;
                if (d2 > r2 || d2 >= _bestDist[poolCount - 1]) continue;

                int slot = poolCount - 1;
                while (slot > 0 && _bestDist[slot - 1] > d2)
                {
                    _bestDist[slot] = _bestDist[slot - 1];
                    _best[slot] = _best[slot - 1];
                    slot--;
                }
                _bestDist[slot] = d2;
                _best[slot] = i;
            }

            for (int i = 0; i < poolCount; i++)
            {
                var lamp = _pool[i];
                if (_best[i] < 0) { lamp.Light.enabled = false; continue; }
                lamp.Position = _positions[_best[i]];
                lamp.Light.transform.position = lamp.Position;
                lamp.Light.enabled = true;
            }
        }
    }
}
