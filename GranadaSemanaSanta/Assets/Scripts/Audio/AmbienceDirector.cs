using UnityEngine;
using Granada.Core;
using Granada.Paso;

namespace Granada.Audio
{
    /// <summary>
    /// Keeps the night alive around the player: the murmur of the street rises where the
    /// crowd is thick, the cuadrilla's feet are heard on every step, the bells ring before
    /// the salida, and the street answers a levantá.
    /// </summary>
    public class AmbienceDirector : MonoBehaviour
    {
        SoundBank _bank;
        PasoController _paso;
        AudioSource _murmur;
        AudioSource _effects;
        AudioSource _steps;
        AudioSource _bells;

        public float CrowdDensity = 0.4f;   // 0..1, set by the crowd manager

        public static AmbienceDirector Build(SoundBank bank, PasoController paso, Transform parent)
        {
            var go = new GameObject("Ambiente");
            go.transform.SetParent(parent, false);
            var a = go.AddComponent<AmbienceDirector>();
            a._bank = bank;
            a._paso = paso;

            a._murmur = NewSource(go, 0f, 0.0f);
            a._murmur.clip = bank.MurmulloCalle;
            a._murmur.loop = true;
            a._murmur.volume = 0.0f;
            a._murmur.Play();

            a._effects = NewSource(go, 0.7f, 0.9f);
            a._steps = NewSource(go, 0.85f, 0.5f);
            a._bells = NewSource(go, 0.5f, 0.7f);

            paso.OnStep += a.HandleStep;
            paso.OnCarryChanged += a.HandleCarry;
            paso.OnBlockedByWall += a.HandleScrape;
            paso.OnOrder += a.HandleOrder;
            return a;
        }

        static AudioSource NewSource(GameObject go, float spatial, float volume)
        {
            var s = go.AddComponent<AudioSource>();
            s.playOnAwake = false;
            s.spatialBlend = spatial;
            s.volume = volume;
            s.minDistance = 6f;
            s.maxDistance = 90f;
            s.rolloffMode = AudioRolloffMode.Linear;
            return s;
        }

        void HandleStep(int step)
        {
            if (_paso == null || !_paso.IsUp) return;
            _steps.pitch = 0.92f + (step % 3) * 0.05f;
            _steps.PlayOneShot(_bank.Pasos, 0.38f + Mathf.Abs(_paso.Speed) * 0.4f);
        }

        void HandleCarry(bool up)
        {
            if (up)
            {
                _effects.PlayOneShot(_bank.Vitor, 0.85f);
                _effects.PlayOneShot(_bank.Aplauso, 0.5f * CrowdDensity + 0.2f);
            }
        }

        void HandleScrape()
        {
            _effects.PlayOneShot(_bank.Roce, 0.8f);
        }

        void HandleOrder(Order order)
        {
            if (order == Order.Levantar || order == Order.Igualar)
                _effects.PlayOneShot(_bank.Llamador, 0.95f);
        }

        public void RingBells(float volume = 0.8f)
        {
            _bells.PlayOneShot(_bank.Campana, volume);
        }

        public void Cheer(float strength)
        {
            _effects.PlayOneShot(_bank.Vitor, Mathf.Clamp01(strength));
        }

        void Update()
        {
            // the street gets louder where people are packed against the barriers
            float target = Mathf.Clamp01(0.12f + CrowdDensity * 0.75f);
            _murmur.volume = Mathf.MoveTowards(_murmur.volume, target, Time.deltaTime * 0.35f);
        }

        void OnDestroy()
        {
            if (_paso == null) return;
            _paso.OnStep -= HandleStep;
            _paso.OnCarryChanged -= HandleCarry;
            _paso.OnBlockedByWall -= HandleScrape;
            _paso.OnOrder -= HandleOrder;
        }
    }
}
