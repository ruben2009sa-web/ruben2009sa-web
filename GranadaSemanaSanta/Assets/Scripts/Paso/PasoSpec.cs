using UnityEngine;

namespace Granada.Paso
{
    public enum PasoKind { Palio, Misterio }

    /// <summary>
    /// Dimensions of the paso, in metres. These are what make the salida hard: the palio
    /// stands 4.52 m tall once the costaleros are up, and the church portal is 4.35 m, so
    /// it only comes out arriado — exactly the moment every hermandad holds its breath for.
    /// </summary>
    public class PasoSpec
    {
        public PasoKind Kind = PasoKind.Palio;

        public float Length = 3.70f;      // front to back of the parihuela
        public float Width = 2.45f;       // trabajadera to trabajadera
        public float ZancadaLength = 0.42f;  // how far one costalero step advances the paso

        /// <summary>Height of the underside of the parihuela when carried.</summary>
        public float CarryHeight = 1.48f;
        /// <summary>How much lower it sits when arriado (lowered to clear a lintel).</summary>
        public float ArriarDrop = 0.38f;
        /// <summary>Height of the underside when resting on its patas.</summary>
        public float GroundHeight = 1.06f;

        public float CanastillaHeight = 0.86f;
        public float VaralHeight = 2.20f;    // from the top of the canastilla to the palio roof
        /// <summary>De la canastilla al punto mas alto: techo de palio o remate de la cruz.</summary>
        public float RemateHeight { get { return Kind == PasoKind.Palio ? VaralHeight : 2.10f; } }

        public float TotalHeightCarried
        {
            get
            {
                float top = CarryHeight + CanastillaHeight;
                return top + RemateHeight;
            }
        }

        /// <summary>Mass in kilos, costaleros included — it is what makes it move slowly.</summary>
        public float Mass = 1850f;

        public int Trabajaderas = 6;
        public int CostalerosPerTrabajadera = 6;

        public static PasoSpec Palio()
        {
            return new PasoSpec { Kind = PasoKind.Palio };
        }

        public static PasoSpec Misterio()
        {
            return new PasoSpec
            {
                Kind = PasoKind.Misterio,
                Length = 4.20f,
                Width = 2.60f,
                CanastillaHeight = 0.95f,
                Mass = 2100f
            };
        }
    }
}
