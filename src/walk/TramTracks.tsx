import { BoxGeometry, MeshStandardMaterial } from 'three'
import { merge, type Part } from '../game/geo'
import { TRAM } from '../lib/nav'

/**
 * The two metre-gauge tram tracks down the middle of Nanking Road, laid over the whole street (the Blender
 * section's own rail heads sit almost flush with the road and barely read). Each track is a band of darker
 * granite setts with two grooved rails set in it: a black web and groove, and a polished steel head that
 * catches the light, so the line reads from the pavement and down the length of the road.
 */
const LEN = 140
const TRACKS = [-TRAM.z, TRAM.z]
const GAUGE = 0.5 // half the distance between the rails, as in blender/street_louza.py

const STONE: Part[] = TRACKS.flatMap((z): Part[] => [
  { g: new BoxGeometry(LEN, 0.012, 1.7), color: '#6a645b', p: [0, 0.006, z] }, // sett bed, a shade darker than the road
  ...[-1, 1].map((s): Part => ({ g: new BoxGeometry(LEN, 0.014, 0.08), color: '#57524b', p: [0, 0.008, z + s * 0.86] })), // kerb setts at its edges
  ...[-GAUGE, GAUGE].flatMap((r): Part[] => [
    { g: new BoxGeometry(LEN, 0.022, 0.13), color: '#26231f', p: [0, 0.011, z + r] }, // rail web and its packing
    { g: new BoxGeometry(LEN, 0.024, 0.035), color: '#141210', p: [0, 0.012, z + r - Math.sign(r) * 0.045] }, // the groove, inside the head
  ]),
])
const STEEL: Part[] = TRACKS.flatMap((z) => [-GAUGE, GAUGE].map((r): Part => ({ g: new BoxGeometry(LEN, 0.026, 0.05), color: '#d8d3ca', p: [0, 0.013, z + r + Math.sign(r) * 0.01] })))

const stoneGeo = merge(STONE)
const steelGeo = merge(STEEL)
const stoneMat = new MeshStandardMaterial({ vertexColors: true, roughness: 0.92 })
const steelMat = new MeshStandardMaterial({ vertexColors: true, metalness: 0.85, roughness: 0.28 })

export default function TramTracks() {
  return (
    <group>
      <mesh geometry={stoneGeo} material={stoneMat} receiveShadow />
      <mesh geometry={steelGeo} material={steelMat} receiveShadow />
    </group>
  )
}
