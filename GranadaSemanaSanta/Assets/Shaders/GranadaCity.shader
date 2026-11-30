Shader "Granada/CityVertexColor"
{
    Properties
    {
        _Glossiness ("Smoothness", Range(0,1)) = 0.12
        _Metallic   ("Metallic", Range(0,1)) = 0.0
        _Tint       ("Tint", Color) = (1,1,1,1)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" }
        LOD 250

        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows vertex:vert
        #pragma target 3.0

        struct Input { float4 vcol : COLOR; };

        half _Glossiness;
        half _Metallic;
        fixed4 _Tint;

        void vert (inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            o.vcol = v.color;
        }

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            fixed3 c = IN.vcol.rgb * _Tint.rgb;
            o.Albedo = c;
            o.Metallic = _Metallic;
            o.Smoothness = _Glossiness;
            o.Alpha = 1.0;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
