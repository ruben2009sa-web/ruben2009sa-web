using UnityEngine;

namespace Granada.Cortejo
{
    /// <summary>El humo que sale del incensario de un monaguillo.</summary>
    public static class Incienso
    {
        static Material _humo;

        public static void Poner(Transform monaguillo, Vector3 incensario, bool calidadAlta)
        {
            if (_humo == null)
            {
                var shader = Shader.Find("Granada/Incienso");
                if (shader == null) return;    // sin humo antes que con cuadros rosas
                _humo = new Material(shader) { name = "Humo" };
            }

            var go = new GameObject("Incienso");
            go.transform.SetParent(monaguillo, false);
            go.transform.localPosition = incensario;
            var ps = go.AddComponent<ParticleSystem>();

            var main = ps.main;
            main.startLifetime = new ParticleSystem.MinMaxCurve(3.0f, 5.0f);
            main.startSpeed = new ParticleSystem.MinMaxCurve(0.10f, 0.28f);
            main.startSize = new ParticleSystem.MinMaxCurve(0.16f, 0.30f);
            main.startRotation = new ParticleSystem.MinMaxCurve(0f, Mathf.PI * 2f);
            main.startColor = new Color(0.80f, 0.76f, 0.70f, 0.20f);
            main.maxParticles = calidadAlta ? 60 : 24;
            // En el mundo: el humo se queda atras cuando el monaguillo avanza.
            main.simulationSpace = ParticleSystemSimulationSpace.World;

            var emision = ps.emission;
            emision.rateOverTime = calidadAlta ? 12f : 5f;

            var forma = ps.shape;
            forma.shapeType = ParticleSystemShapeType.Sphere;
            forma.radius = 0.05f;

            var fuerza = ps.forceOverLifetime;
            fuerza.enabled = true;
            fuerza.space = ParticleSystemSimulationSpace.World;
            fuerza.x = 0.03f;
            fuerza.y = 0.10f;
            fuerza.z = 0.02f;

            var tamano = ps.sizeOverLifetime;
            tamano.enabled = true;
            tamano.size = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.EaseInOut(0f, 0.6f, 1f, 4.5f));

            var color = ps.colorOverLifetime;
            color.enabled = true;
            var g = new Gradient();
            g.SetKeys(new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                      new[] { new GradientAlphaKey(0f, 0f), new GradientAlphaKey(1f, 0.15f), new GradientAlphaKey(0f, 1f) });
            color.color = g;

            var r = go.GetComponent<ParticleSystemRenderer>();
            r.sharedMaterial = _humo;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = false;
        }
    }
}
