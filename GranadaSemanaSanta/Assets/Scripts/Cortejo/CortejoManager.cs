using System.Collections.Generic;
using UnityEngine;
using Granada.Core;
using Granada.Data;
using Granada.Paso;
using Granada.Util;
using Granada.Art;

namespace Granada.Cortejo
{
    public enum CortejoMode
    {
        /// <summary>Members stand where the salida sequence has placed them.</summary>
        Formando,
        /// <summary>Members walk the route, holding their station relative to the paso.</summary>
        EnMarcha
    }

    /// <summary>
    /// The cortege: cruz de guía, the tramos of nazarenos with their insignias and
    /// estandartes, the presidencia, the acólitos and monaguillos before the paso, and the
    /// band behind it. It is held together by the route rather than by chasing the paso, so
    /// the columns stay straight and the tramos keep their spacing round a corner.
    /// </summary>
    public class CortejoManager : MonoBehaviour
    {
        readonly List<CortejoMember> _members = new List<CortejoMember>();

        RouteTracker _route;
        PasoController _paso;
        GameConfig _cfg;
        float _pasoDistance;
        float _walkPhase;

        public CortejoMode Mode = CortejoMode.Formando;
        public IList<CortejoMember> Members { get { return _members; } }
        public float PasoRouteDistance { get { return _pasoDistance; } }
        /// <summary>How far in front of the paso the cruz de guía is, in metres.</summary>
        public float Length { get; private set; }

        public static CortejoManager Build(RouteTracker route, PasoController paso,
                                           MaterialLibrary mats, GameConfig cfg, Transform parent)
        {
            var go = new GameObject("Cortejo");
            go.transform.SetParent(parent, false);
            var mgr = go.AddComponent<CortejoManager>();
            mgr._route = route;
            mgr._paso = paso;
            mgr._cfg = cfg;

            var rnd = new Rnd(0x4A2A4E);
            var meshes = CortejoMeshes.Build(mats, cfg);

            float ahead = 7.0f;   // the acólitos walk just in front of the paso

            // --- acólitos with their ciriales, and the monaguillos with incense ---
            ahead = mgr.AddRow(meshes, MemberKind.Acolito, ahead, 2, 1.1f, rnd, go.transform, mats, cfg);
            ahead += 2.2f;
            ahead = mgr.AddRow(meshes, MemberKind.Monaguillo, ahead, 2, 0.9f, rnd, go.transform, mats, cfg);
            ahead += 3.0f;

            // --- presidencia: the brothers who preside over the cortege ---
            ahead = mgr.AddRow(meshes, MemberKind.Presidencia, ahead, 4, 0.85f, rnd, go.transform, mats, cfg);
            ahead += 4.5f;

            // --- the tramos of nazarenos, each closed by an insignia ---
            for (int t = 0; t < cfg.TramoCount; t++)
            {
                ahead = mgr.AddRow(meshes, t % 2 == 0 ? MemberKind.Insignia : MemberKind.Estandarte,
                                   ahead, 1, 0f, rnd, go.transform, mats, cfg);
                ahead += 2.6f;

                int pairs = Mathf.Max(1, cfg.NazarenosPerTramo / 2);
                for (int p = 0; p < pairs; p++)
                {
                    ahead = mgr.AddRow(meshes, MemberKind.Nazareno, ahead, 2, 1.45f, rnd,
                                       go.transform, mats, cfg);
                    ahead += 1.55f;
                }
                ahead += 2.0f;
            }

            // --- cruz de guía opens the whole procession ---
            ahead = mgr.AddRow(meshes, MemberKind.Ciriales, ahead, 2, 1.0f, rnd, go.transform, mats, cfg);
            ahead += 2.4f;
            ahead = mgr.AddRow(meshes, MemberKind.CruzDeGuia, ahead, 1, 0f, rnd, go.transform, mats, cfg);

            mgr.Length = ahead;

            // --- the capataz, walking backwards in front of the paso ---
            mgr.AddRow(meshes, MemberKind.Capataz, 3.1f, 1, 0f, rnd, go.transform, mats, cfg);

            return mgr;
        }

        static string Modelo(MemberKind kind)
        {
            switch (kind)
            {
                case MemberKind.CruzDeGuia: return "CruzDeGuia";
                case MemberKind.Insignia:
                case MemberKind.Estandarte: return "Estandarte";
                case MemberKind.Ciriales:
                case MemberKind.Acolito: return "Acolito";
                case MemberKind.Monaguillo: return "Monaguillo";
                case MemberKind.Presidencia: return "Presidencia";
                case MemberKind.Capataz: return "Capataz";
                default: return "Nazareno";
            }
        }

        float AddRow(CortejoMeshes meshes, MemberKind kind, float ahead, int count, float spread,
                     Rnd rnd, Transform parent, MaterialLibrary mats, GameConfig cfg)
        {
            for (int i = 0; i < count; i++)
            {
                float lateral = count == 1 ? 0f
                    : Mathf.Lerp(-spread, spread, i / (float)(count - 1));

                var go = new GameObject(kind + "_" + _members.Count);
                go.transform.SetParent(parent, false);

                // Todo el cortejo va con modelos de Blender; la malla generada de abajo es
                // solo el respaldo si falta el archivo.
                string nombre = Modelo(kind);
                // Los monaguillos son ninos.
                float talla = kind == MemberKind.Monaguillo ? 0.84f : 1f;
                GameObject modelo = ArtLibrary.Instanciar(nombre, go.transform, Vector3.zero,
                                                          Quaternion.identity, cfg.Shadows);
                if (modelo != null)
                {
                    modelo.transform.localScale = Vector3.one * talla;
                    if (kind == MemberKind.Monaguillo)
                        Incienso.Poner(go.transform, new Vector3(0.213f, 0.70f, 0.293f) * talla,
                                       cfg.Tier != QualityTier.Low);
                    _members.Add(new CortejoMember
                    {
                        Kind = kind,
                        Root = go.transform,
                        Flame = null,
                        Figura = FiguraAnimada.Poner(modelo),
                        Ahead = ahead,
                        Lateral = lateral,
                        PhaseOffset = rnd.Range(0f, 1f),
                        Sway = rnd.Range(0.6f, 1.25f)
                    });
                    continue;
                }

                Mesh body, flame;
                meshes.Get(kind, rnd, out body, out flame);

                go.AddComponent<MeshFilter>().sharedMesh = body;
                var mr = go.AddComponent<MeshRenderer>();
                mr.sharedMaterial = mats.Cloth;
                mr.shadowCastingMode = cfg.Shadows
                    ? UnityEngine.Rendering.ShadowCastingMode.On
                    : UnityEngine.Rendering.ShadowCastingMode.Off;
                mr.receiveShadows = false;

                if (kind == MemberKind.Monaguillo)
                    Incienso.Poner(go.transform, new Vector3(0.2f, 0.78f, 0.12f), cfg.Tier != QualityTier.Low);

                Transform flameT = null;
                if (flame != null)
                {
                    var f = new GameObject("Llama");
                    f.transform.SetParent(go.transform, false);
                    f.AddComponent<MeshFilter>().sharedMesh = flame;
                    var fr = f.AddComponent<MeshRenderer>();
                    fr.sharedMaterial = mats.Emissive;
                    fr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                    fr.receiveShadows = false;
                    flameT = f.transform;
                }

                _members.Add(new CortejoMember
                {
                    Kind = kind,
                    Root = go.transform,
                    Flame = flameT,
                    Ahead = ahead,
                    Lateral = lateral,
                    PhaseOffset = rnd.Range(0f, 1f),
                    Sway = rnd.Range(0.6f, 1.25f)
                });
            }
            return ahead;
        }

        // ------------------------------------------------------------------ runtime

        void Update()
        {
            if (_route == null || _paso == null) return;
            float dt = Time.deltaTime;

            // Follow the paso along the route rather than in a straight line: the search is
            // local, so the cortege cannot jump to another street that happens to be close.
            _pasoDistance = _route.ProjectDistance(_paso.Position, _pasoDistance, 26f);

            bool walking = _paso.IsUp && Mathf.Abs(_paso.Speed) > 0.02f;
            _walkPhase += dt * (walking ? 1.25f : 0.22f);

            for (int i = 0; i < _members.Count; i++)
            {
                var m = _members[i];
                if (Mode == CortejoMode.Formando)
                {
                    // Llegan andando a su sitio y se quedan esperando.
                    Vector3 falta = m.FormationPoint - m.Root.position; falta.y = 0f;
                    bool llegando = falta.magnitude > 0.05f;
                    m.Root.position = Vector3.MoveTowards(m.Root.position, m.FormationPoint, 1.5f * dt);
                    float rumbo = llegando ? Mathf.Atan2(falta.x, falta.z) * Mathf.Rad2Deg : m.FormationHeading;
                    m.Root.rotation = Quaternion.RotateTowards(m.Root.rotation, Quaternion.Euler(0f, rumbo, 0f), 180f * dt);
                    if (m.Figura != null) m.Figura.Andar(Time.time * 0.9f + m.PhaseOffset, llegando ? 18f : 0f);
                    continue;
                }

                float d = _pasoDistance + m.Ahead;
                // Al final del recorrido los tramos van entrando en la iglesia.
                bool enLaCalle = d <= _route.TotalLength;
                if (m.Root.gameObject.activeSelf != enLaCalle) m.Root.gameObject.SetActive(enLaCalle);
                if (!enLaCalle) continue;
                Vector2 p = _route.PositionAt(d);
                Vector2 dir = _route.DirectionAt(d, 8f);
                Vector2 nrm = new Vector2(dir.y, -dir.x);
                Vector2 at = p + nrm * m.Lateral;

                float phase = (_walkPhase + m.PhaseOffset) * Mathf.PI * 2f;
                float bob = walking ? Mathf.Abs(Mathf.Sin(phase)) * 0.035f : 0f;
                float roll = walking ? Mathf.Sin(phase) * 1.8f * m.Sway : Mathf.Sin(phase * 0.3f) * 0.4f;

                if (m.Figura != null)
                {
                    m.Figura.Andar(_walkPhase + m.PhaseOffset, walking ? 13f : 0f);
                    bob = 0f; roll = 0f;
                }
                m.Root.position = new Vector3(at.x, bob, at.y);

                float heading = Mathf.Atan2(dir.x, dir.y) * Mathf.Rad2Deg;
                // the capataz walks backwards, facing his cuadrilla
                if (m.Kind == MemberKind.Capataz) heading += 180f;
                m.Root.rotation = Quaternion.Euler(0f, heading, roll);

                if (m.Flame != null)
                    m.Flame.localScale = Vector3.one * (0.9f + Mathf.Sin(Time.time * 6f + i) * 0.12f);
            }
        }

        /// <summary>
        /// Forma el cortejo en la calle, sobre el propio recorrido y en el orden de salida:
        /// cada uno ocupa ya el sitio desde el que echara a andar.
        /// </summary>
        public void FormUp()
        {
            for (int i = 0; i < _members.Count; i++)
            {
                var m = _members[i];
                float d = Mathf.Min(m.Ahead, _route.TotalLength);
                Vector2 dir = _route.DirectionAt(d, 8f);
                Vector2 lado = new Vector2(dir.y, -dir.x);
                Vector2 at = _route.PositionAt(d) + lado * m.Lateral;
                Vector2 desde = at + dir * 9f + lado * (m.Lateral >= 0f ? 0.8f : -0.8f);
                m.FormationPoint = new Vector3(at.x, 0f, at.y);
                m.FormationHeading = Mathf.Atan2(dir.x, dir.y) * Mathf.Rad2Deg;
                m.Root.position = new Vector3(desde.x, 0f, desde.y);
            }
            Mode = CortejoMode.Formando;
        }

        public void StartMarching() { Mode = CortejoMode.EnMarcha; }

        /// <summary>Hides the part of the cortege still inside the church during the salida.</summary>
        public void SetVisible(MemberKind kind, bool visible)
        {
            for (int i = 0; i < _members.Count; i++)
                if (_members[i].Kind == kind) _members[i].Root.gameObject.SetActive(visible);
        }

        public void SetAllVisible(bool visible)
        {
            for (int i = 0; i < _members.Count; i++) _members[i].Root.gameObject.SetActive(visible);
        }
    }
}
