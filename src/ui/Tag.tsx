const LABEL = { fact: 'Historical fact', interpretation: 'Interpretation', fiction: 'Fictional' } as const

export default function Tag({ kind }: { kind: string }) {
  const k = (kind in LABEL ? kind : 'fiction') as keyof typeof LABEL
  if (k === 'fact') return null // no "Historical fact" labels anywhere (Jenny)
  return <span className={`tag tag--${k}`} title={LABEL[k]}>{LABEL[k]}</span>
}
