using System.Collections.Generic;
using UnityEngine;
using Granada.Core;
using Granada.Data;
using Granada.Paso;
using Granada.Util;
using Granada.Art;

namespace Granada.Crowd
{
    /// <summary>
    /// The people watching. Most of the crowd is baked into a handful of static meshes —
    /// hundreds of bodies for almost no cost — while a small pool of animated spectators
    /// near the paso react to it: they turn to watch it go by, lift phones over their heads
    /// and set off camera flashes as it passes.
    /// </summary>
    public class CrowdManager : MonoBehaviour
    {
        class LiveSpectator
        {
            public Transform Root;
            public FiguraAnimada Figura;
            public float Foto;
            public Transform Arm;
            public Transform Flash;
            public Vector3 Home;
            public float FacingHome;
            public float NextPhoto;
            public float FlashTimer;
            public float Phase;
        }

        readonly List<LiveSpectator> _live = new List<LiveSpectator>();
        readonly List<Vector3> _crowdPoints = new List<Vector3>();

        RouteTracker _route;
        PasoController _paso;
        MapData _map;
        float _pasoDistance;

        /// <summary>0..1, how packed the street is where the paso is right now.</summary>
        public float DensityAtPaso { get; private set; }

        public static CrowdManager Build(MapData map, RouteTracker route, PasoController paso,
                                         MaterialLibrary mats, GameConfig cfg, Transform parent)
        {
            var go = new GameObject("Publico");
            go.transform.SetParent(parent, false);
            var crowd = go.AddComponent<CrowdManager>();
            crowd._route = route;
            crowd._paso = paso;
            crowd._map = map;

            var rnd = new Rnd(0xC0FADE);
            crowd.BakeStaticCrowd(map, route, mats, cfg, go.transform, rnd);
            crowd.SpawnLiveSpectators(mats, cfg, go.transform, rnd);
            return crowd;
        }

        // ------------------------------------------------------------------ static crowd

        void BakeStaticCrowd(MapData map, RouteTracker route, MaterialLibrary mats,
                             GameConfig cfg, Transform parent, Rnd rnd)
        {
            var chunker = new MeshChunker("Publico", parent, mats.Crowd, 42000, false, false);
            int budget = cfg.MaxSpectators;
            int placed = 0;

            for (float d = 4f; d < route.TotalLength && placed < budget; d += cfg.CrowdSpacing)
            {
                ProcessionPhase phase = map.PhaseAt(route.IndexAt(d));
                // How deep the crowd stands depends on where you are: the Carrera Oficial
                // is fenced and seated, the narrow lanes hold one or two rows.
                int rows;
                float firstRow;
                switch (phase)
                {
                    case ProcessionPhase.CarreraOficial: rows = 4; firstRow = 5.6f; break;
                    case ProcessionPhase.Catedral:
                    case ProcessionPhase.Salida:
                    case ProcessionPhase.Entrada: rows = 3; firstRow = 4.2f; break;
                    default: rows = 2; firstRow = 3.4f; break;
                }

                Vector2 p = route.PositionAt(d);
                Vector2 dir = route.DirectionAt(d);
                Vector2 n = new Vector2(dir.y, -dir.x);

                for (int side = -1; side <= 1 && placed < budget; side += 2)
                {
                    for (int r = 0; r < rows && placed < budget; r++)
                    {
                        if (rnd.Chance(0.25f)) continue;    // gaps: nobody stands shoulder to shoulder everywhere
                        Vector2 at = p + n * (side * (firstRow + r * 0.72f))
                                       + dir * rnd.Range(-0.35f, 0.35f);

                        float facing = Mathf.Atan2(-n.x * side, -n.y * side) * Mathf.Rad2Deg
                                       + rnd.Range(-22f, 22f);

                        FigureMesh.Spectator(chunker.Builder, new Vector3(at.x, 0f, at.y), facing,
                                             Palette.CrowdClothes[rnd.RangeInt(0, Palette.CrowdClothes.Length)],
                                             Palette.Skin[rnd.RangeInt(0, Palette.Skin.Length)],
                                             Palette.Hair[rnd.RangeInt(0, Palette.Hair.Length)],
                                             rnd.Range(0.88f, 1.06f), rnd.Chance(0.5f));
                        _crowdPoints.Add(new Vector3(at.x, 0f, at.y));
                        placed++;
                    }
                }
                chunker.MaybeFlush();
            }
            chunker.Flush();
        }

        // ------------------------------------------------------------------ live spectators

        void SpawnLiveSpectators(MaterialLibrary mats, GameConfig cfg, Transform parent, Rnd rnd)
        {
            int count = cfg.Tier == QualityTier.Low ? 10 : (cfg.Tier == QualityTier.Medium ? 20 : 34);

            var bodyMb = new MeshBuilder();
            FigureMesh.Spectator(bodyMb, Vector3.zero, 0f, Palette.CrowdClothes[0],
                                 Palette.Skin[0], Palette.Hair[0], 1f, false);
            Mesh body = bodyMb.ToMesh("EspectadorVivo");

            var armMb = new MeshBuilder();
            armMb.AddBox(new Vector3(0f, -0.26f, 0f), new Vector3(0.1f, 0.52f, 0.11f), Palette.CrowdClothes[2]);
            armMb.AddBox(new Vector3(0f, -0.56f, 0.02f), new Vector3(0.09f, 0.16f, 0.03f), Palette.Metal); // phone
            Mesh arm = armMb.ToMesh("BrazoMovil");

            var flashMb = new MeshBuilder();
            flashMb.AddBox(new Vector3(0f, 0f, 0f), new Vector3(0.14f, 0.2f, 0.02f), Color.white);
            Mesh flash = flashMb.ToMesh("Flash");

            for (int i = 0; i < count; i++)
            {
                var go = new GameObject("Espectador_" + i);
                go.transform.SetParent(parent, false);
                GameObject modelo = ArtLibrary.Instanciar("Publico" + (1 + i % 4), go.transform,
                                                          Vector3.zero, Quaternion.identity, false);
                if (modelo == null) AddRenderer(go, body, mats.Crowd);

                var armGo = new GameObject("Brazo");
                armGo.transform.SetParent(go.transform, false);
                armGo.transform.localPosition = new Vector3(0.2f, 1.42f, 0f);
                if (modelo == null) AddRenderer(armGo, arm, mats.Crowd);

                var flashGo = new GameObject("Destello");
                flashGo.transform.SetParent(armGo.transform, false);
                flashGo.transform.localPosition = new Vector3(0f, -0.58f, 0.04f);
                AddRenderer(flashGo, flash, mats.Emissive);
                flashGo.SetActive(false);

                _live.Add(new LiveSpectator
                {
                    Root = go.transform,
                    Figura = FiguraAnimada.Poner(modelo),
                    Arm = armGo.transform,
                    Flash = flashGo.transform,
                    NextPhoto = rnd.Range(1f, 9f),
                    Phase = rnd.Range(0f, 6.28f)
                });
            }
        }

        static void AddRenderer(GameObject go, Mesh mesh, Material mat)
        {
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterial = mat;
            mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            mr.receiveShadows = false;
        }

        // ------------------------------------------------------------------ runtime

        void Update()
        {
            if (_paso == null || _route == null) return;
            float dt = Time.deltaTime;
            _pasoDistance = _route.ProjectDistance(_paso.Position, _pasoDistance, 26f);

            ProcessionPhase phase = _map.PhaseAt(_route.IndexAt(_pasoDistance));
            DensityAtPaso = phase == ProcessionPhase.CarreraOficial ? 1f
                          : (phase == ProcessionPhase.Catedral ? 0.85f
                          : (phase == ProcessionPhase.Salida || phase == ProcessionPhase.Entrada ? 0.75f : 0.45f));

            // Keep the animated spectators in a band just ahead of and behind the paso, so
            // the ones you can actually see up close are the ones that react.
            Vector3 pasoPos = _paso.WorldPosition;
            for (int i = 0; i < _live.Count; i++)
            {
                var s = _live[i];
                float along = _pasoDistance + ((i % 2 == 0) ? 1f : -1f) * (4f + (i / 2) * 2.4f);
                along = Mathf.Clamp(along, 0f, _route.TotalLength);
                Vector2 p = _route.PositionAt(along);
                Vector2 dir = _route.DirectionAt(along);
                Vector2 n = new Vector2(dir.y, -dir.x);
                float side = (i % 4 < 2) ? 1f : -1f;
                float depth = phase == ProcessionPhase.CarreraOficial ? 4.9f : 3.3f;
                Vector2 at = p + n * (side * depth);

                s.Root.position = new Vector3(at.x, Mathf.Sin(Time.time * 1.3f + s.Phase) * 0.008f, at.y);

                // turn to follow the paso as it goes past
                Vector3 toPaso = pasoPos - s.Root.position;
                toPaso.y = 0f;
                if (toPaso.sqrMagnitude > 0.01f)
                {
                    float want = Mathf.Atan2(toPaso.x, toPaso.z) * Mathf.Rad2Deg;
                    float cur = s.Root.eulerAngles.y;
                    s.Root.rotation = Quaternion.Euler(0f, Mathf.LerpAngle(cur, want, dt * 2.2f), 0f);
                }

                // photographs: the arm goes up, the flash fires
                float distance = toPaso.magnitude;
                s.NextPhoto -= dt;
                if (s.NextPhoto <= 0f && distance < 16f)
                {
                    s.FlashTimer = 0.12f;
                    s.NextPhoto = 2.5f + (i % 7);
                }

                // Con modelo, solo algunos levantan el movil, y a su tiempo.
                bool raising = distance < 20f;
                if (s.Figura != null)
                {
                    s.Foto = Mathf.MoveTowards(s.Foto, raising && i % 3 == 0 ? 1f : 0f, dt * 0.9f);
                    s.Figura.Fotografiar(s.Foto, Mathf.Sin(Time.time * 0.6f + s.Phase) * 3f);
                }
                float armAngle = Mathf.LerpAngle(s.Arm.localEulerAngles.x, raising ? -150f : -8f, dt * 3.5f);
                s.Arm.localRotation = Quaternion.Euler(armAngle, 0f, 0f);

                if (s.FlashTimer > 0f)
                {
                    s.FlashTimer -= dt;
                    if (!s.Flash.gameObject.activeSelf) s.Flash.gameObject.SetActive(true);
                }
                else if (s.Flash.gameObject.activeSelf)
                {
                    s.Flash.gameObject.SetActive(false);
                }
            }
        }
    }
}
