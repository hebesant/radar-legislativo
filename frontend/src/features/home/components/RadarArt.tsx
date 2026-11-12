/** Ilustração decorativa do hero (radar + gráficos). Puramente visual. */
export function RadarArt({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 420 320" fill="none" aria-hidden="true" focusable="false">
      <defs>
        <linearGradient id="radar-sweep" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#6b84a3" stopOpacity=".05" />
          <stop offset="1" stopColor="#13233d" stopOpacity=".22" />
        </linearGradient>
      </defs>
      <g stroke="#6b84a3" strokeOpacity=".45" strokeWidth="1.5">
        <circle cx="250" cy="160" r="40" />
        <circle cx="250" cy="160" r="80" />
        <circle cx="250" cy="160" r="120" />
        <circle cx="250" cy="160" r="155" strokeOpacity=".25" />
        <path d="M250 5v310M95 160h310" strokeOpacity=".25" />
      </g>
      <path d="M250 160 380 85A155 155 0 0 1 405 160Z" fill="url(#radar-sweep)" />
      <path d="M250 160 380 85" stroke="#13233d" strokeOpacity=".5" strokeWidth="2" />
      <circle cx="250" cy="160" r="5" fill="#13233d" fillOpacity=".6" />
      <g fill="#6b84a3" fillOpacity=".35">
        <rect x="300" y="250" width="16" height="50" rx="2" />
        <rect x="324" y="228" width="16" height="72" rx="2" />
        <rect x="348" y="200" width="16" height="100" rx="2" />
        <rect x="372" y="170" width="16" height="130" rx="2" />
      </g>
      <polyline points="40,260 90,230 130,245 180,195 225,210" stroke="#13233d" strokeOpacity=".4" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" />
      <g fill="#13233d" fillOpacity=".5">
        <circle cx="90" cy="230" r="3.5" /><circle cx="130" cy="245" r="3.5" /><circle cx="180" cy="195" r="3.5" />
      </g>
    </svg>
  )
}
