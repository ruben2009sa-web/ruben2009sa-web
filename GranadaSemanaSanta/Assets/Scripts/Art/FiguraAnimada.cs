using UnityEngine;

namespace Granada.Art
{
    /// <summary>
    /// Mueve los huesos de un personaje. Se hace desde codigo, y no con clips, porque la
    /// zancada tiene que ir clavada a la fase de paso de la cuadrilla: si el capataz manda
    /// parar a media zancada, el pie se queda donde esta.
    ///
    /// Los angulos se dan en los ejes del personaje (no del hueso), asi que no dependen de
    /// como oriente Unity cada hueso al importar.
    /// </summary>
    public class FiguraAnimada : MonoBehaviour
    {
        struct Hueso { public Transform T; public Quaternion Reposo; public Vector3 EjeX, EjeZ; }

        Hueso _cadera, _pecho, _cabeza, _musloI, _musloD, _espI, _espD, _pieI, _pieD, _brI, _brD, _antI, _antD;
        Vector3 _caderaReposo, _arribaLocal;
        float _pierna = 0.80f;
        bool _listo;

        public static FiguraAnimada Poner(GameObject caja)
        {
            if (caja == null) return null;
            var f = caja.AddComponent<FiguraAnimada>();
            f.Buscar();
            return f._listo ? f : null;
        }

        void Buscar()
        {
            _cadera = Coger("Hips"); _pecho = Coger("Chest"); _cabeza = Coger("Head");
            _musloI = Coger("LeftUpperLeg"); _musloD = Coger("RightUpperLeg");
            _espI = Coger("LeftLowerLeg"); _espD = Coger("RightLowerLeg");
            _pieI = Coger("LeftFoot"); _pieD = Coger("RightFoot");
            _brI = Coger("LeftUpperArm"); _brD = Coger("RightUpperArm");
            _antI = Coger("LeftLowerArm"); _antD = Coger("RightLowerArm");
            _listo = _cadera.T != null && _musloI.T != null && _espI.T != null;
            if (!_listo) return;
            _caderaReposo = _cadera.T.localPosition;
            _arribaLocal = _cadera.T.parent.InverseTransformVector(transform.up);
            _pierna = Vector3.Distance(_musloI.T.position, _pieI.T.position);
        }

        Hueso Coger(string nombre)
        {
            var h = new Hueso();
            foreach (var t in GetComponentsInChildren<Transform>(true))
                if (t.name == nombre) { h.T = t; break; }
            if (h.T == null) return h;
            h.Reposo = h.T.localRotation;
            var inv = Quaternion.Inverse(h.T.rotation);
            h.EjeX = inv * transform.right;
            h.EjeZ = inv * transform.forward;
            return h;
        }

        static void Girar(Hueso h, float x, float z = 0f)
        {
            if (h.T == null) return;
            h.T.localRotation = h.Reposo * Quaternion.AngleAxis(x, h.EjeX) * Quaternion.AngleAxis(z, h.EjeZ);
        }

        /// <param name="ciclo">Ciclos de marcha; 1 = dos pasos.</param>
        /// <param name="zancada">Grados que abre el muslo.</param>
        /// <param name="agacharse">Metros que baja la cadera con los pies en el suelo.</param>
        /// <param name="braceo">Grados de balanceo de los brazos.</param>
        public void Andar(float ciclo, float zancada, float agacharse = 0f, float braceo = 0f)
        {
            if (!_listo) return;
            float s = Mathf.Sin(ciclo * Mathf.PI * 2f), c = Mathf.Cos(ciclo * Mathf.PI * 2f);
            float flex = Mathf.Acos(Mathf.Clamp(1f - agacharse / _pierna, 0.2f, 1f)) * Mathf.Rad2Deg;

            // Un giro negativo sobre X lleva la pierna hacia delante. La rodilla solo dobla
            // mientras esa pierna avanza en el aire.
            Pierna(_musloI, _espI, _pieI, s, c, zancada, flex);
            Pierna(_musloD, _espD, _pieD, -s, -c, zancada, flex);
            float hundir = agacharse + (1f - Mathf.Cos(Mathf.Abs(s) * zancada * Mathf.Deg2Rad)) * _pierna;
            _cadera.T.localPosition = _caderaReposo - _arribaLocal * hundir;
            Girar(_pecho, 0f, s * zancada * 0.06f);
            if (braceo > 0f) { Girar(_brI, s * braceo); Girar(_brD, -s * braceo); }
        }

        static void Pierna(Hueso muslo, Hueso esp, Hueso pie, float s, float c, float z, float flex)
        {
            float rod = Mathf.Max(0f, c) * z * 1.5f;
            float m = -s * z - flex - rod * 0.45f, r = flex * 2f + rod;
            Girar(muslo, m); Girar(esp, r); Girar(pie, -(m + r));
        }

        /// <summary>Golpe alterno de baquetas: fase en pulsos de la marcha.</summary>
        public void Tocar(float fase, bool tambor)
        {
            if (!_listo) return;
            if (tambor)
            {
                Girar(_antI, -22f * Mathf.Max(0f, Mathf.Sin(fase * Mathf.PI * 2f)));
                Girar(_antD, -22f * Mathf.Max(0f, -Mathf.Sin(fase * Mathf.PI * 2f)));
            }
            else Girar(_pecho, -2f * Mathf.Sin(fase * Mathf.PI));
        }

        /// <summary>Levanta el movil (0..1) y mueve la cabeza hacia lo que mira.</summary>
        public void Fotografiar(float t, float cabeceo)
        {
            if (!_listo) return;
            Girar(_brD, -62f * t); Girar(_antD, -70f * t);
            Girar(_cabeza, -6f + cabeceo);
        }
    }
}
