Shader "Guard/UDIM"
{
    Properties
    {
        _BaseColor ("Base Color", 2D) = "white" {}
        _Normal ("Normal", 2D) = "bump" {}
        _Roughness ("Roughness", 2D) = "white" {}
        _Metal ("Metal", 2D) = "black" {}
        _AO ("Ambient Occlusion", 2D) = "white" {}
        _Emissive ("Emission", 2D) = "black" {}
        _Opacity ("Opacity", 2D) = "white" {}
        _Cutoff ("Alpha threshold", Range(0,1)) = 0.4
    }
    SubShader
    {
        Tags { "Queue"="AlphaTest" "RenderType"="TransparentCutout" }
        Cull Off
        CGPROGRAM
        #pragma target 3.0
        #pragma surface surf Standard fullforwardshadows addshadow alphatest:_Cutoff
        sampler2D _BaseColor, _Normal, _Roughness, _AO, _Metal, _Emissive, _Opacity;
        struct Input { float2 uv_BaseColor; };
        void surf(Input i, inout SurfaceOutputStandard o)
        {
            // Отдельный материал на тайл. Repeat сохраняет производные UV при выборке.
            float2 uv = i.uv_BaseColor;
            o.Albedo = tex2D(_BaseColor, uv).rgb;
            o.Normal = UnpackNormal(tex2D(_Normal, uv));
            o.Metallic = tex2D(_Metal, uv).r;
            o.Smoothness = 1 - tex2D(_Roughness, uv).r;
            o.Occlusion = tex2D(_AO, uv).r;
            o.Emission = tex2D(_Emissive, uv).rgb * 1.65;
            o.Alpha = tex2D(_Opacity, uv).r;
        }
        ENDCG
    }
    Fallback "Transparent/Cutout/Diffuse"
}
