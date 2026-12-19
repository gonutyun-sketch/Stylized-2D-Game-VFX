// Recolours the 2D Lightning Strike mask sheet. R = energy (1 core ... 0.12 residue), A = coverage.
// The ramp keeps the core white-hot for any outer colour. Additive.
Shader "Dotmoss/2D/Lightning Recolor"
{
    Properties
    {
        [MainTexture] _MainTex ("Mask", 2D) = "black" {}
        _CoreColor ("Core", Color) = (0.918, 0.984, 1, 1)
        _InnerColor ("Inner", Color) = (0.275, 0.902, 1, 1)
        _OuterColor ("Outer", Color) = (0.133, 0.4, 1, 1)
        _ResidueColor ("Residue", Color) = (0.30, 0.20, 0.75, 1)
        _GlowAmount ("Glow", Range(0, 2)) = 1
        _Intensity ("Intensity", Range(0, 3)) = 1
    }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "Queue" = "Transparent" "RenderType" = "Transparent" "IgnoreProjector" = "True" "PreviewType" = "Plane" "CanUseSpriteAtlas" = "True" }
        Blend SrcAlpha One
        ZWrite Off
        Cull Off
        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            struct A { float4 pos : POSITION; float4 color : COLOR; float2 uv : TEXCOORD0; };
            struct V { float4 pos : SV_POSITION; half4 color : COLOR; float2 uv : TEXCOORD0; };
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
            CBUFFER_START(UnityPerMaterial)
                float4 _MainTex_ST; half4 _CoreColor; half4 _InnerColor; half4 _OuterColor; half4 _ResidueColor; half _GlowAmount; half _Intensity;
            CBUFFER_END
            V vert (A i) { V o; o.pos = TransformObjectToHClip(i.pos.xyz); o.uv = i.uv; o.color = i.color; return o; }
            half4 frag (V i) : SV_Target
            {
                half4 m = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv);
                half e = m.r;
                half3 c = lerp(_ResidueColor.rgb, _OuterColor.rgb, saturate((e - 0.12) / 0.30));
                c = lerp(c, _InnerColor.rgb, saturate((e - 0.42) / 0.30));
                c = lerp(c, _CoreColor.rgb, saturate((e - 0.72) / 0.28));
                half glowPart = saturate((0.40 - e) / 0.25);              // soft halo pixels carry low energy
                half a = m.a * lerp(1, _GlowAmount, glowPart);
                return half4(c * i.color.rgb * _Intensity, saturate(a * i.color.a));
            }
            ENDHLSL
        }
    }
}
