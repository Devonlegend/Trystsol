export function LogoMark({
  className,
  idPrefix = "trystsol-logo",
}: {
  className?: string;
  idPrefix?: string;
}) {
  const bg = `${idPrefix}-bg`;
  const mark = `${idPrefix}-mark`;
  const glow = `${idPrefix}-glow`;

  return (
    <svg viewBox="0 0 64 64" className={className} fill="none" aria-hidden>
      <defs>
        <linearGradient id={bg} x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse">
          <stop stopColor="#0c1a2b" />
          <stop offset="1" stopColor="#060b13" />
        </linearGradient>
        <linearGradient id={mark} x1="16" y1="12" x2="50" y2="52" gradientUnits="userSpaceOnUse">
          <stop stopColor="#a5f3fc" />
          <stop offset="0.45" stopColor="#22d3ee" />
          <stop offset="1" stopColor="#3b82f6" />
        </linearGradient>
        <radialGradient id={glow} cx="0.5" cy="0.45" r="0.5">
          <stop stopColor="#22d3ee" stopOpacity="0.32" />
          <stop offset="1" stopColor="#22d3ee" stopOpacity="0" />
        </radialGradient>
      </defs>

      <rect
        x="2"
        y="2"
        width="60"
        height="60"
        rx="15"
        fill={`url(#${bg})`}
        stroke={`url(#${mark})`}
        strokeOpacity="0.55"
        strokeWidth="1.5"
      />
      <circle cx="32" cy="30" r="22" fill={`url(#${glow})`} />
      <ellipse
        cx="32"
        cy="32"
        rx="23"
        ry="11"
        transform="rotate(-32 32 32)"
        stroke={`url(#${mark})`}
        strokeOpacity="0.55"
        strokeWidth="1.8"
      />
      <circle cx="51.5" cy="19.8" r="2.2" fill="#67e8f9" />
      <path
        d="M20.5 33 L28.5 41 L44.5 23"
        stroke={`url(#${mark})`}
        strokeWidth="5.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
