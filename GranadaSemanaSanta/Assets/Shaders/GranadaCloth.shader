Shader "Granada/ClothVertexColor"
{
    Properties
    {
        _Tint ("Tint", Color) = (1,1,1,1)
        _Wrap ("Light Wrap", Range(0,1)) = 0.45
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" }
        LOD 200
        Cull Off

        CGPROGRAM
        #pragma surface surf WrapLambert vertex:vert noforwardadd
        #pragma target 2.5

        struct Input { float4 vcol : COLOR; };
        fixed4 _Tint;
        half _Wrap;

        half4 LightingWrapLambert (SurfaceOutput s, half3 lightDir, half atten)
        {
            half ndl = dot (s.Normal, lightDir);
            half diff = saturate((ndl + _Wrap) / (1.0 + _Wrap));
            half4 c;
            c.rgb = s.Albedo * _LightColor0.rgb * (diff * atten);
            c.a = s.Alpha;
            return c;
        }

        void vert (inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            o.vcol = v.color;
        }

        void surf (Input IN, inout SurfaceOutput o)
        {
            o.Albedo = IN.vcol.rgb * _Tint.rgb;
            o.Alpha = 1.0;
        }
        ENDCG
    }
    FallBack "Mobile/Diffuse"
}
