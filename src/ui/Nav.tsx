const LINKS = [['/walk', 'The Street'], ['/record', 'The Record'], ['/select', 'Identities'], ['/compare', 'Compare'], ['/essay', 'Essay'], ['/sources', 'Sources'], ['/about', 'About']]

export default function Nav({ route }: { route: string }) {
  return (
    <nav className="nav">
      <a className="nav__mark" href="#/">Whose Shanghai? <span>Nanking Road, 1925</span></a>
      <div className="nav__links">
        {LINKS.map(([href, label]) => <a key={href} href={`#${href}`} className={route === href ? 'is-active' : ''}>{label}</a>)}
      </div>
    </nav>
  )
}
