Shader "Granada/CityVertexColorMobile"
{
    Properties { _Tint ("Tint", Color) = (1,1,1,1) }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" }
        LOD 150

        CGPROGRAM
        #pragma surface surf Lambert vertex:vert noforwardadd exclude_path:deferred
        #pragma target 2.5

        struct Input { float4 vcol : COLOR; };
        fixed4 _Tint;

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
