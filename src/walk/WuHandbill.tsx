import { useMemo } from 'react'
import { CanvasTexture, SRGBColorSpace } from 'three'
import { HANDBILL, WU } from './lyle'

/** "He nods at a printed sheet pasted on his shutter": the students' handbill (the same text as the one Mr. Chen
 * brings you at noon) on the shutter boards beside Mr. Wu's door, facing the street. Story.tsx turns him toward it. */
export const WU_HANDBILL = { x: WU.x + 1.15, y: 1.45, z: 8.57 }

export default function WuHandbill() {
  const map = useMemo(() => {
    const c = document.createElement('canvas')
    c.width = 360; c.height = 520
    const g = c.getContext('2d')!
    g.fillStyle = '#efe6cf'; g.fillRect(0, 0, 360, 520)
    g.fillStyle = 'rgba(120, 90, 50, 0.10)'; g.fillRect(0, 0, 360, 520)
    g.strokeStyle = '#7a2a20'; g.lineWidth = 6; g.strokeRect(14, 14, 332, 492)
    // vertical columns, right to left, as printed
    const cols = [...HANDBILL.cols, HANDBILL.printer]
    const colW = 300 / cols.length
    g.textAlign = 'center'; g.textBaseline = 'top'
    cols.forEach((col, i) => {
      const chars = [...col.replace(/　/g, ' ')]
      const first = i === 0
      // every column inside the border (top 30, bottom 492): the longest ran past the sheet's foot at 18 px
      const fit = Math.floor(462 / chars.length) - 2
      const size = Math.min(first ? 34 : i === cols.length - 1 ? 16 : 26, fit, Math.floor(colW * 0.86))
      g.font = `${first ? 'bold ' : ''}${size}px "Songti TC", "Songti SC", "STSong", serif`
      g.fillStyle = first ? '#7a2a20' : '#1d1813'
      const x = 330 - colW * (i + 0.5)
      chars.forEach((ch, k) => { if (ch !== ' ') g.fillText(ch, x, 30 + k * (size + 2)) })
    })
    const t = new CanvasTexture(c)
    t.colorSpace = SRGBColorSpace
    return t
  }, [])
  return (
    <mesh position={[WU_HANDBILL.x, WU_HANDBILL.y, WU_HANDBILL.z]} rotation-y={Math.PI} userData={{ part: 'signs' }}>
      <planeGeometry args={[0.42, 0.6]} />
      <meshStandardMaterial map={map} roughness={0.95} />
    </mesh>
  )
}
