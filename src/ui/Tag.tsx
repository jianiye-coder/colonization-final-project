const LABEL = { fact: 'Historical fact', interpretation: 'Interpretation', fiction: 'Fictional reconstruction' } as const

export default function Tag({ kind }: { kind: string }) {
  const k = (kind in LABEL ? kind : 'fiction') as keyof typeof LABEL
  return <span className={`tag tag--${k}`} title={LABEL[k]}>{LABEL[k]}</span>
}
