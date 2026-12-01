using System.Collections.Generic;
using UnityEngine;
using Granada.Core;
using Granada.Data;
using Granada.Util;
using Granada.Art;

namespace Granada.Paso
{
    /// <summary>
    /// The cuadrilla under the paso. They are arranged on trabajaderas exactly as a real
    /// cuadrilla is, they move as one because they all read the same step phase from the
    /// controller, and from the street you only ever see what the faldones leave showing:
    /// the feet and the bottom of their legs.
    /// </summary>
    public class CostaleroGroup : MonoBehaviour
    {
        class Costalero
        {
            public Transform Left;
            public Transform Right;
            public Transform Body;
            public float Offset;       // small per-man timing offset; nobody is a metronome
            public float Side;         // -1 left file, +1 right file
            public int Trabajadera;
            public bool EsModelo;      // true si es el modelo de Blender, no las piernas generadas
        }

        readonly List<Costalero> _men = new List<Costalero>();
        PasoController _paso;
        PasoSpec _spec;
        float _gaitPhase;
        float _igualaTimer;

        public int Count { get { return _men.Count; } }

        public static CostaleroGroup Build(PasoController paso, PasoSpec spec, MaterialLibrary mats,
                                           GameConfig cfg, Transform parent)
        {
            var go = new GameObject("Cuadrilla_de_Costaleros");
            go.transform.SetParent(parent, false);
            var group = go.AddComponent<CostaleroGroup>();
            group._paso = paso;
            group._spec = spec;

            var rnd = new Rnd(0xC057A);

            // Shared leg meshes: one for every man, so the whole cuadrilla is a handful of
            // small draw calls rather than seventy.
            var legMb = new MeshBuilder();
            FigureMesh.Leg(legMb, Palette.CostaleroTrouser, Palette.CostaleroTrouser * 0.5f, 0.84f);
            Mesh legMesh = legMb.ToMesh("PiernaCostalero");

            var bodyMb = new MeshBuilder();
            // Only the part that could ever peek out below the faldón is worth building.
            bodyMb.AddBox(new Vector3(0f, 0.12f, 0f), new Vector3(0.40f, 0.24f, 0.26f),
                          Palette.CostaleroShirt);
            Mesh bodyMesh = bodyMb.ToMesh("TorsoCostalero");

            int rows = spec.Trabajaderas;
            int perRow = Mathf.Max(2, cfg.CostaleroCount / rows);

            for (int t = 0; t < rows; t++)
            {
                float z = Mathf.Lerp(-spec.Length * 0.42f, spec.Length * 0.42f,
                                     rows == 1 ? 0.5f : t / (float)(rows - 1));
                for (int i = 0; i < perRow; i++)
                {
                    float x = Mathf.Lerp(-spec.Width * 0.36f, spec.Width * 0.36f,
                                         perRow == 1 ? 0.5f : i / (float)(perRow - 1));

                    var man = new GameObject("Costalero_" + t + "_" + i);
                    man.transform.SetParent(go.transform, false);
                    man.transform.localPosition = new Vector3(x, 0f, z);

                    // En calidad baja se mantienen las piernas generadas: bajo el
                    // paso solo se ven los pies, y treinta y seis modelos completos
                    // ahi debajo no compensan en un movil modesto.
                    Transform body, left, right;
                    GameObject modelo = cfg.Tier == QualityTier.Low ? null
                        : ArtLibrary.Instanciar("Costalero", man.transform, Vector3.zero,
                                                Quaternion.identity, false);
                    if (modelo != null)
                    {
                        body = modelo.transform;
                        left = modelo.transform;
                        right = modelo.transform;
                    }
                    else
                    {
                        body = NewPart("Cuerpo", man.transform, bodyMesh, mats.Cloth, cfg);
                        body.localPosition = new Vector3(0f, 0.86f, 0f);
                        left = NewPart("PiernaIzq", man.transform, legMesh, mats.Cloth, cfg);
                        left.localPosition = new Vector3(-0.11f, 0.86f, 0f);
                        right = NewPart("PiernaDer", man.transform, legMesh, mats.Cloth, cfg);
                        right.localPosition = new Vector3(0.11f, 0.86f, 0f);
                    }

                    group._men.Add(new Costalero
                    {
                        Left = left,
                        Right = right,
                        Body = body,
                        EsModelo = modelo != null,
                        Offset = rnd.Range(-0.035f, 0.035f),
                        Side = x < 0f ? -1f : 1f,
                        Trabajadera = t
                    });
                }
            }

            paso.OnOrder += group.HandleOrder;
            return group;
        }

        static Transform NewPart(string name, Transform parent, Mesh mesh, Material mat, GameConfig cfg)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterial = mat;
            mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            mr.receiveShadows = false;
            return go.transform;
        }

        void HandleOrder(Order order)
        {
            if (order == Order.Igualar) _igualaTimer = 1.6f;
        }

        void Update()
        {
            if (_paso == null) return;
            float dt = Time.deltaTime;

            // One gait cycle is two steps: left foot, right foot.
            float cycle = (_paso.StepCount + _paso.StepPhase) * 0.5f;
            _gaitPhase = cycle;

            float cadence = _paso.IsUp ? 1f : 0f;
            float swing = Mathf.Clamp01(Mathf.Abs(_paso.Speed) / 0.5f) * 32f;  // degrees
            if (_paso.OnKnees) swing *= 0.45f;

            if (_igualaTimer > 0f) _igualaTimer -= dt;

            float carryDrop = _paso.OnKnees ? _spec.ArriarDrop : 0f;

            for (int i = 0; i < _men.Count; i++)
            {
                var man = _men[i];
                float phase = (cycle + man.Offset) * Mathf.PI * 2f;

                float a = Mathf.Sin(phase) * swing;
                if (!man.EsModelo)
                {
                    man.Left.localRotation = Quaternion.Euler(a, 0f, 0f);
                    man.Right.localRotation = Quaternion.Euler(-a, 0f, 0f);
                }

                // Under the paso a costalero rises and falls with every step, and leans
                // into the turn his trabajadera is being asked to push.
                float bob = -Mathf.Abs(Mathf.Sin(phase)) * 0.022f * cadence;
                float lean = _paso.TurnInput * man.Side * 0.04f;
                if (_igualaTimer > 0f)
                    bob += Mathf.Sin(Time.time * 9f + i) * 0.012f;   // shuffling into place

                if (man.EsModelo)
                {
                    // el modelo ya apoya en el suelo: solo se mece y se agacha
                    man.Body.localPosition = new Vector3(lean, -carryDrop + bob, 0f);
                }
                else
                {
                    float y = 0.86f - carryDrop + bob;
                    man.Body.localPosition = new Vector3(lean, y, 0f);
                    man.Left.localPosition = new Vector3(-0.11f + lean, y, 0f);
                    man.Right.localPosition = new Vector3(0.11f + lean, y, 0f);
                }

                // On their knees the men are visibly lower and their legs barely swing.
                man.Body.localRotation = Quaternion.Euler(_paso.OnKnees ? 12f : 4f, 0f, 0f);
            }
        }

        void OnDestroy()
        {
            if (_paso != null) _paso.OnOrder -= HandleOrder;
        }
    }
}
