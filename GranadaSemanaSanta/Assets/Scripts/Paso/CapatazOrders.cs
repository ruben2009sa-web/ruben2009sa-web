namespace Granada.Paso
{
    /// <summary>The orders a capataz gives from the front of the paso.</summary>
    public enum Order
    {
        Parar,
        Adelante,
        Atras,
        Izquierda,
        Derecha,
        Levantar,
        Arriar,
        AndarDespacio,
        AndarNormal,
        AndarDeFrente,
        GirarProgresivo,
        Revirar,
        Racheo,
        Igualar,
        DeRodillas   // costaleros drop to their knees to take the paso under a lintel
    }

    /// <summary>How the paso is being carried right now.</summary>
    public enum CarryState
    {
        /// <summary>Resting on its patas — on the ground, nobody carrying.</summary>
        EnTierra,
        /// <summary>Rising or settling between the two.</summary>
        Levantando,
        Arriando,
        /// <summary>Up on the costaleros' necks, ready to walk.</summary>
        Levantado
    }

    /// <summary>Walking cadence. "De frente" is the straight, long, even step.</summary>
    public enum Gait
    {
        Parado,
        Despacio,
        Normal,
        DeFrente,
        Racheo       // short, quick steps, used to square up and to turn tight corners
    }

    /// <summary>What the paso is doing about its heading.</summary>
    public enum TurnMode
    {
        Recto,
        Progresivo,  // the whole paso arcs round while walking
        Revirar      // pivots on the spot, front and rear trabajaderas pushing opposite ways
    }

    public static class OrderNames
    {
        public static string Spanish(Order o)
        {
            switch (o)
            {
                case Order.Parar: return "¡Alto!";
                case Order.Adelante: return "¡Adelante!";
                case Order.Atras: return "¡Atrás!";
                case Order.Izquierda: return "¡A la izquierda!";
                case Order.Derecha: return "¡A la derecha!";
                case Order.Levantar: return "¡Al cielo con ella!";
                case Order.Arriar: return "¡A esta es! ¡Abajo!";
                case Order.AndarDespacio: return "¡Despacito!";
                case Order.AndarNormal: return "¡Andando!";
                case Order.AndarDeFrente: return "¡De frente, valientes!";
                case Order.GirarProgresivo: return "¡Poquito a poquito!";
                case Order.Revirar: return "¡A revirar!";
                case Order.Racheo: return "¡Racheando!";
                case Order.Igualar: return "¡Igualá!";
                case Order.DeRodillas: return "¡De rodillas, que viene el dintel!";
            }
            return "";
        }

        public static string Short(Order o)
        {
            switch (o)
            {
                case Order.Parar: return "PARAR";
                case Order.Adelante: return "ADELANTE";
                case Order.Atras: return "ATRÁS";
                case Order.Izquierda: return "IZQUIERDA";
                case Order.Derecha: return "DERECHA";
                case Order.Levantar: return "LEVANTAR";
                case Order.Arriar: return "ARRIAR";
                case Order.AndarDespacio: return "DESPACIO";
                case Order.AndarNormal: return "NORMAL";
                case Order.AndarDeFrente: return "DE FRENTE";
                case Order.GirarProgresivo: return "PROGRESIVO";
                case Order.Revirar: return "REVIRAR";
                case Order.Racheo: return "RACHEO";
                case Order.Igualar: return "IGUALÁ";
                case Order.DeRodillas: return "DE RODILLAS";
            }
            return "";
        }
    }
}
