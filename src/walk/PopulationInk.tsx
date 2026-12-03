import { useMemo } from 'react'
import { BlendFunction, Effect, EffectAttribute } from 'postprocessing'
import { Uniform, Vector3 } from 'three'

/**
 * Art-direction trial (?people=ink): a thin ink line round every silhouette in the street, from the depth
 * buffer, so the drawn people (cel-shaded, outlined: Population.tsx) and the street read as one picture
 * instead of drawings pasted on a photograph. Depth edges are relative (a jump of a few % in view depth),
 * so near and far edges get the same weight; the far distance fades out so the haze stays soft.
 */
const frag = /* glsl */ `
uniform vec3 uInk;
uniform float uStrength;
uniform float uThreshold;

float viewZ(const in vec2 uv) {
  return -getViewZ(readDepth(uv));
}

void mainImage(const in vec4 inputColor, const in vec2 uv, const in float depth, out vec4 outputColor) {
  vec2 px = 1.0 / resolution;
  float c = viewZ(uv);
  float l = viewZ(uv - vec2(px.x, 0.0)), r = viewZ(uv + vec2(px.x, 0.0));
  float d = viewZ(uv - vec2(0.0, px.y)), u = viewZ(uv + vec2(0.0, px.y));
  // relative depth discontinuity (silhouettes) in any direction
  float e = max(max(abs(l - c), abs(r - c)), max(abs(d - c), abs(u - c))) / max(c, 0.1);
  float edge = smoothstep(uThreshold, uThreshold * 2.5, e);
  edge *= 1.0 - smoothstep(35.0, 90.0, c);   // the far street dissolves into haze, undrawn
  outputColor = vec4(mix(inputColor.rgb, uInk, edge * uStrength), inputColor.a);
}
`

class InkEdgesEffect extends Effect {
  constructor() {
    super('InkEdges', frag, {
      blendFunction: BlendFunction.NORMAL,
      attributes: EffectAttribute.DEPTH,
      uniforms: new Map<string, Uniform>([
        ['uInk', new Uniform(new Vector3(0.11, 0.085, 0.07))],
        ['uStrength', new Uniform(0.85)],
        ['uThreshold', new Uniform(0.035)],
      ]),
    })
  }
}

export function InkEdges() {
  const effect = useMemo(() => new InkEdgesEffect(), [])
  return <primitive object={effect} dispose={null} />
}
