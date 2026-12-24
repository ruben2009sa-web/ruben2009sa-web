using System.Collections.Generic;
using UnityEngine;
using Granada.Core;
using Granada.Data;
using Granada.Paso;
using Granada.Util;
using Granada.Art;

namespace Granada.Cortejo
{
    public enum Instrument { CajaTambor, BomboGrande, Corneta, Trompeta, Trombon, Tuba, Platillos }

    public enum BandState
    {
        Llegando,     // the musicians are still walking up to the church
        Colocandose,  // falling in behind the paso
        Esperando,    // in place, instruments down
        Tocando,      // playing
        Callada       // marching in silence
    }

    /// <summary>
    /// The band. In Granada a palio is normally accompanied by a banda de música walking
    /// behind it; the musicians fall in once the paso is out, keep their ranks on the march,
    /// and play or stay silent on the capataz's word.
    /// </summary>
    public class BandManager : MonoBehaviour
    {
        class Musician
        {
            public Transform Root;
            public Transform LeftArm;
            public Transform RightArm;
            public Instrument Instrument;
            public int Rank;
            public int File;
            public float Phase;
            public Vector3 ArriveFrom;
            public FiguraAnimada Figura;
            public bool Tambor;
        }

        readonly List<Musician> _band = new List<Musician>();
        RouteTracker _route;
        PasoController _paso;
        CortejoManager _cortejo;

        public BandState State = BandState.Llegando;
        /// <summary>Beats per minute the band is playing at; drives the playing animation.</summary>
        public float Bpm = 68f;
        public float BeatPhase { get; private set; }
        public int BeatCount { get; private set; }
        public float DistanceBehindPaso = 9.5f;

        public int Size { get { return _band.Count; } }

        public static BandManager Build(RouteTracker route, PasoController paso,
                                        CortejoManager cortejo, MaterialLibrary mats,
                                        GameConfig cfg, Transform parent, Vector3 arriveFrom)
        {
            var go = new GameObject("Banda_de_Musica");
            go.transform.SetParent(parent, false);
            var band = go.AddComponent<BandManager>();
            band._route = route;
            band._paso = paso;
            band._cortejo = cortejo;

            var rnd = new Rnd(0xBA17DA);
            var meshes = BandMeshes.Build();

            // Ranks of four, the way a band marches. Percussion at the back, brass in front.
            int files = 4;
            int ranks = Mathf.Max(1, cfg.BandSize / files);

            for (int r = 0; r < ranks; r++)
            {
                for (int f = 0; f < files; f++)
                {
                    Instrument inst = PickInstrument(r, ranks, f, rnd);

                    var m = new GameObject("Musico_" + r + "_" + f);
                    m.transform.SetParent(go.transform, false);

                    // Dos modelos: viento-metal y percusion, cada uno con su instrumento.
                    bool tambor = inst == Instrument.CajaTambor || inst == Instrument.BomboGrande ||
                                  inst == Instrument.Platillos;
                    GameObject modelo = ArtLibrary.Instanciar(tambor ? "MusicoTambor" : "MusicoCorneta",
                                                              m.transform, Vector3.zero,
                                                              Quaternion.identity, cfg.Shadows);
                    bool conModelo = modelo != null;
                    if (conModelo)
                    {
                        band._band.Add(new Musician
                        {
                            Root = m.transform,
                            Figura = FiguraAnimada.Poner(modelo),
                            Tambor = tambor,
                            LeftArm = m.transform,
                            RightArm = m.transform,
                            Instrument = inst,
                            Rank = r,
                            File = f,
                            Phase = rnd.Range(0f, 0.08f),
                            ArriveFrom = arriveFrom + new Vector3(rnd.Range(-5f, 5f), 0f,
                                                                  rnd.Range(-5f, 5f))
                        });
                        continue;
                    }

                    AddRenderer(m, meshes.Body, mats.Cloth, cfg);

                    var left = new GameObject("BrazoIzq");
                    left.transform.SetParent(m.transform, false);
                    left.transform.localPosition = new Vector3(-0.22f, 1.38f, 0f);
                    AddRenderer(left, meshes.Arm, mats.Cloth, cfg);

                    var right = new GameObject("BrazoDer");
                    right.transform.SetParent(m.transform, false);
                    right.transform.localPosition = new Vector3(0.22f, 1.38f, 0f);
                    AddRenderer(right, meshes.ArmFor(inst), mats.Metal, cfg);

                    band._band.Add(new Musician
                    {
                        Root = m.transform,
                        LeftArm = left.transform,
                        RightArm = right.transform,
                        Instrument = inst,
                        Rank = r,
                        File = f,
                        Phase = rnd.Range(0f, 0.08f),
                        ArriveFrom = arriveFrom + new Vector3(rnd.Range(-5f, 5f), 0f, rnd.Range(-5f, 5f))
                    });
                }
            }
            // Aparecen lejos, calle arriba, y llegan andando.
            for (int i = 0; i < band._band.Count; i++) band._band[i].Root.position = band._band[i].ArriveFrom;
            return band;
        }

        static void AddRenderer(GameObject go, Mesh mesh, Material mat, GameConfig cfg)
        {
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterial = mat;
            mr.shadowCastingMode = cfg.Shadows
                ? UnityEngine.Rendering.ShadowCastingMode.On
                : UnityEngine.Rendering.ShadowCastingMode.Off;
            mr.receiveShadows = false;
        }

        static Instrument PickInstrument(int rank, int ranks, int file, Rnd rnd)
        {
            float t = ranks <= 1 ? 0f : rank / (float)(ranks - 1);
            if (t > 0.78f) return file == 0 ? Instrument.BomboGrande
                                            : (file == 3 ? Instrument.Platillos : Instrument.CajaTambor);
            if (t > 0.52f) return Instrument.CajaTambor;
            if (t > 0.30f) return rnd.Chance(0.5f) ? Instrument.Trombon : Instrument.Tuba;
            return rnd.Chance(0.5f) ? Instrument.Corneta : Instrument.Trompeta;
        }

        // ------------------------------------------------------------------ runtime

        public void StartPlaying() { State = BandState.Tocando; }
        public void StopPlaying() { State = BandState.Callada; }
        public void FallIn() { State = BandState.Colocandose; }

        void Update()
        {
            float dt = Time.deltaTime;
            if (State == BandState.Tocando)
            {
                BeatPhase += dt * (Bpm / 60f);
                while (BeatPhase >= 1f) { BeatPhase -= 1f; BeatCount++; }
            }

            bool marching = _paso != null && _paso.IsUp && Mathf.Abs(_paso.Speed) > 0.02f;
            float walkPhase = _paso != null ? (_paso.StepCount + _paso.StepPhase) * 0.5f : Time.time * 0.6f;

            for (int i = 0; i < _band.Count; i++)
            {
                var m = _band[i];
                Vector3 target;
                float heading;

                if (State == BandState.Llegando)
                {
                    target = m.ArriveFrom;
                    heading = m.Root.eulerAngles.y;
                }
                else
                {
                    float behind = DistanceBehindPaso + m.Rank * 1.25f;
                    float d = Mathf.Min(_cortejo.PasoRouteDistance - behind, _route.TotalLength);
                    Vector2 p = _route.PositionExtended(d);
                    Vector2 dir = _route.DirectionAt(Mathf.Max(d, 12f), 8f);
                    Vector2 nrm = new Vector2(dir.y, -dir.x);
                    float lateral = (m.File - 1.5f) * 1.05f;
                    Vector2 at = p + nrm * lateral;
                    target = new Vector3(at.x, 0f, at.y);
                    heading = Mathf.Atan2(dir.x, dir.y) * Mathf.Rad2Deg;
                }

                Vector3 antes = m.Root.position; antes.y = 0f;
                // Musicians walk to their place rather than snapping to it.
                m.Root.position = Vector3.MoveTowards(m.Root.position, target,
                    (State == BandState.Colocandose ? 1.8f : 3f) * dt);
                if (State != BandState.Llegando)
                    m.Root.rotation = Quaternion.Euler(0f, heading, 0f);

                if (State == BandState.Colocandose &&
                    Vector3.Distance(m.Root.position, target) < 0.25f && i == _band.Count - 1)
                    State = BandState.Esperando;

                // --- animation ---
                Vector3 ahora = m.Root.position; ahora.y = 0f;
                if (m.Figura != null)
                {
                    bool anda = (ahora - antes).magnitude > 0.1f * dt;
                    m.Figura.Andar((marching ? walkPhase : Time.time * 0.9f) + m.Phase, anda ? 16f : 0f);
                    if (State == BandState.Tocando) m.Figura.Tocar(BeatCount + BeatPhase, m.Tambor);
                    m.Root.position = ahora;
                    continue;
                }
                float bob = marching ? Mathf.Abs(Mathf.Sin((walkPhase + m.Phase) * Mathf.PI * 2f)) * 0.03f : 0f;
                m.Root.position = new Vector3(ahora.x, bob, ahora.z);

                AnimateInstrument(m, dt);
            }
        }

        void AnimateInstrument(Musician m, float dt)
        {
            bool playing = State == BandState.Tocando;
            float beat = (BeatPhase + m.Phase) * Mathf.PI * 2f;

            switch (m.Instrument)
            {
                case Instrument.CajaTambor:
                case Instrument.BomboGrande:
                    // the stick comes down on the beat
                    float hit = playing ? Mathf.Max(0f, Mathf.Sin(beat * 2f)) : 0f;
                    m.RightArm.localRotation = Quaternion.Euler(-28f - hit * 42f, 0f, 0f);
                    m.LeftArm.localRotation = Quaternion.Euler(-22f - (1f - hit) * 30f * (playing ? 1f : 0f), 0f, 0f);
                    break;

                case Instrument.Platillos:
                    float clash = playing ? Mathf.Max(0f, Mathf.Sin(beat)) : 0f;
                    m.RightArm.localRotation = Quaternion.Euler(-55f, 0f, -18f - clash * 22f);
                    m.LeftArm.localRotation = Quaternion.Euler(-55f, 0f, 18f + clash * 22f);
                    break;

                default:
                    // brass stays up at the lips while playing, down by the side when not
                    float up = playing ? 1f : 0f;
                    float tremble = playing ? Mathf.Sin(beat * 4f) * 2.5f : 0f;
                    m.RightArm.localRotation = Quaternion.Euler(-70f * up - 6f + tremble, 0f, -12f * up);
                    m.LeftArm.localRotation = Quaternion.Euler(-62f * up - 6f, 0f, 12f * up);
                    break;
            }
        }
    }

    /// <summary>Shared meshes for the band.</summary>
    public class BandMeshes
    {
        public Mesh Body;
        public Mesh Arm;
        public Mesh ArmDrumstick;
        public Mesh ArmBrass;
        public Mesh ArmCymbals;

        public static BandMeshes Build()
        {
            var m = new BandMeshes();

            var body = new MeshBuilder();
            // uniform: dark jacket with gold trim, trousers, peaked cap
            body.AddBox(new Vector3(-0.12f, 0.42f, 0f), new Vector3(0.16f, 0.84f, 0.17f), Palette.BandJacket * 0.8f);
            body.AddBox(new Vector3(0.12f, 0.42f, 0f), new Vector3(0.16f, 0.84f, 0.17f), Palette.BandJacket * 0.8f);
            body.AddBox(new Vector3(-0.12f, -0.01f, 0.03f), new Vector3(0.13f, 0.07f, 0.26f), Palette.NazarenoRobe);
            body.AddBox(new Vector3(0.12f, -0.01f, 0.03f), new Vector3(0.13f, 0.07f, 0.26f), Palette.NazarenoRobe);
            body.AddBox(new Vector3(0f, 1.14f, 0f), new Vector3(0.44f, 0.62f, 0.24f), Palette.BandJacket);
            body.AddBox(new Vector3(0f, 1.14f, -0.12f), new Vector3(0.1f, 0.6f, 0.02f), Palette.BandTrim);
            body.AddBox(new Vector3(0f, 1.50f, 0f), new Vector3(0.12f, 0.12f, 0.12f), Palette.Skin[1]);
            body.AddBox(new Vector3(0f, 1.63f, 0f), new Vector3(0.19f, 0.21f, 0.20f), Palette.Skin[1]);
            body.AddBox(new Vector3(0f, 1.76f, 0f), new Vector3(0.22f, 0.09f, 0.23f), Palette.BandJacket);
            body.AddBox(new Vector3(0f, 1.73f, -0.13f), new Vector3(0.20f, 0.03f, 0.08f), Palette.BandTrim);
            m.Body = body.ToMesh("Musico");

            var arm = new MeshBuilder();
            FigureMesh.Arm(arm, Palette.BandJacket, Palette.Skin[1], 0.64f);
            m.Arm = arm.ToMesh("BrazoMusico");

            var stick = new MeshBuilder();
            FigureMesh.Arm(stick, Palette.BandJacket, Palette.Skin[1], 0.64f);
            stick.AddCylinder(new Vector3(0f, -0.72f, 0f), 0.012f, 0.34f, 4, Palette.Wax);
            // the drum hanging in front
            stick.AddCylinder(new Vector3(-0.18f, -0.60f, 0.26f), 0.19f, 0.2f, 10, Palette.DrumShell);
            m.ArmDrumstick = stick.ToMesh("BrazoBaqueta");

            var brass = new MeshBuilder();
            FigureMesh.Arm(brass, Palette.BandJacket, Palette.Skin[1], 0.62f);
            brass.AddCylinder(new Vector3(0f, -0.68f, 0.12f), 0.035f, 0.46f, 6, Palette.Brass);
            brass.AddCone(new Vector3(0f, -0.68f, 0.44f), 0.13f, 0.18f, 8, Palette.Brass);
            m.ArmBrass = brass.ToMesh("BrazoMetal");

            var cym = new MeshBuilder();
            FigureMesh.Arm(cym, Palette.BandJacket, Palette.Skin[1], 0.62f);
            cym.AddCylinder(new Vector3(0f, -0.74f, 0.05f), 0.19f, 0.02f, 10, Palette.Brass);
            m.ArmCymbals = cym.ToMesh("BrazoPlatillo");

            return m;
        }

        public Mesh ArmFor(Instrument i)
        {
            switch (i)
            {
                case Instrument.CajaTambor:
                case Instrument.BomboGrande: return ArmDrumstick;
                case Instrument.Platillos: return ArmCymbals;
            }
            return ArmBrass;
        }
    }
}
