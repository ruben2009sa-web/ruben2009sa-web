Shader "Granada/EmissiveVertexColor"
{
    Properties
    {
        _Tint  ("Tint", Color) = (1,1,1,1)
        _Boost ("Boost", Range(0.2, 4)) = 1.4
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry+10" }
        LOD 100
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            struct appdata { float4 vertex : POSITION; fixed4 color : COLOR; };
            struct v2f { float4 pos : SV_POSITION; fixed4 col : COLOR; };

            fixed4 _Tint;
            half _Boost;

            v2f vert (appdata v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.col = v.color;
                return o;
            }

            fixed4 frag (v2f i) : SV_Target
            {
                fixed4 c = i.col * _Tint;
                c.rgb *= _Boost;
                return c;
            }
            ENDCG
        }
    }
    FallBack "Unlit/Color"
}
