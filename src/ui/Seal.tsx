export default function Seal({ char, size = 40, dim }: { char: { seal: string }; size?: number; dim?: boolean }) {
  return <span className={`seal${dim ? ' seal--dim' : ''}`} style={{ width: size, height: size, fontSize: size * 0.4 }}>{char.seal}</span>
}
