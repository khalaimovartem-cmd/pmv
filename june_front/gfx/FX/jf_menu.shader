# The background of the main menu. Written for June Front, structure follows buttonstate.shader.
#
# The same shader draws two kinds of texture:
#  - a film: a sheet of 8 x 12 frames, read left to right and top to bottom. The last cell is plain
#    magenta. This is how the shader knows that the texture is a film.
#  - a photograph: any other texture. It is shown whole, with a very slow zoom.
# The numbers here match SHEET and FPS in tools/june_media.py.

Includes = {
	"buttonstate.fxh"
}

PixelShader =
{
	Samplers =
	{
		MapTexture =
		{
			Index = 0
			MagFilter = "Linear"
			MinFilter = "Linear"
			MipFilter = "None"
			AddressU = "Clamp"
			AddressV = "Clamp"
		}
	}
}


VertexStruct VS_OUTPUT
{
	float4  vPosition : PDX_POSITION;
	float2  vTexCoord : TEXCOORD0;
};


VertexShader =
{
	MainCode VertexShader
	[[
		VS_OUTPUT main(const VS_INPUT v )
		{
		    VS_OUTPUT Out;
		    Out.vPosition  = mul( WorldViewProjectionMatrix, float4( v.vPosition.xyz, 1 ) );
		    Out.vTexCoord = v.vTexCoord;
			Out.vTexCoord += Offset;
		    return Out;
		}
	]]
}

PixelShader =
{
	MainCode PixelShaderUp
	[[
		float4 main( VS_OUTPUT v ) : PDX_COLOR
		{
			float2 vUV = saturate( v.vTexCoord );

			float3 vMarker = tex2D( MapTexture, float2( 0.9375, 0.958333 ) ).rgb;
			float vFilm = step( 0.5, min( vMarker.r, vMarker.b ) - vMarker.g );

			// 95 frames, 12 a second
			float vFrame = floor( frac( Time * 12.0 / 95.0 ) * 95.0 );
			float vRow = floor( vFrame / 8.0 );
			float2 vCell = float2( vFrame - vRow * 8.0, vRow );
			// A frame holds the middle 3/4 of the height. A taller screen sees its mirrored edge above and below.
			float vHigh = ( vUV.y - 0.5 ) / 0.75 + 0.5;
			vHigh = 1.0 - abs( 1.0 - abs( vHigh ) );
			// Half a pixel inside the cell, so that the next frame does not show at the edge
			float2 vInside = clamp( float2( vUV.x, vHigh ), float2( 0.0007, 0.0012 ), float2( 0.9993, 0.9988 ) );
			float2 vFilmUV = ( vCell + vInside ) * float2( 0.125, 0.0833333 );

			float2 vPhotoUV = ( vUV - float2( 0.5, 0.5 ) ) * ( 0.97 + 0.03 * cos( Time * 0.12 ) ) + float2( 0.5, 0.5 );

			float4 OutColor = tex2D( MapTexture, lerp( vPhotoUV, vFilmUV, vFilm ) );

			// Film grain
			float vTick = floor( frac( Time / 60.0 ) * 720.0 );
			float vGrain = frac( sin( dot( floor( vUV * float2( 960.0, 720.0 ) ), float2( 12.9898, 78.233 ) ) + vTick * 0.317 ) * 43758.5453 );
			OutColor.rgb += ( vGrain - 0.5 ) * 0.045;

			OutColor.a = 1.0;
			OutColor *= Color;
			return OutColor;
		}
	]]
}


BlendState BlendState
{
	BlendEnable = yes
	SourceBlend = "src_alpha"
	DestBlend = "inv_src_alpha"
}


Effect Up
{
	VertexShader = "VertexShader"
	PixelShader = "PixelShaderUp"
}

Effect Down
{
	VertexShader = "VertexShader"
	PixelShader = "PixelShaderUp"
}

Effect Disable
{
	VertexShader = "VertexShader"
	PixelShader = "PixelShaderUp"
}

Effect Over
{
	VertexShader = "VertexShader"
	PixelShader = "PixelShaderUp"
}
