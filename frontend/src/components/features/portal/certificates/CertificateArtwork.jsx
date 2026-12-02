/**
 * The certificate's printed furniture: the watercolour background and the
 * Cool Nerdz seal.
 *
 * Both are drawn as SVG rather than shipped as an image, for the reason the
 * seed's course photographs are shipped *as* images and these are not: a
 * certificate is printed, so the artwork has to stay sharp at 300dpi on A4
 * and legible at 260px in a card, and one vector file does both where a
 * raster would need two. It also keeps the document to colours this product
 * already owns instead of a flattened export nobody can re-tint.
 *
 * Everything is laid out on the same 1421 x 1107 artboard `.cn-cert` scales
 * (see `globals.css`), so a coordinate here and a coordinate in the
 * stylesheet mean the same place on the page.
 */

/** 20 radial ticks, 18 degrees apart, between the seal's ring and its disc. */
const SEAL_TICKS = Array.from({ length: 20 }, (_, index) => index * 18);

/**
 * The halftone band in the top-left corner: a grid laid along the sheet's own
 * 55-degree diagonal, with the dots shrinking as the band runs up towards the
 * wordmark. Computed once at module scope rather than per render -- it is 60
 * fixed circles, and the certificates tab draws one of these per card.
 */
const HALFTONE_DOTS = (() => {
  const angle = (-55 * Math.PI) / 180;
  const along = [Math.cos(angle), Math.sin(angle)];
  const across = [-Math.sin(angle), Math.cos(angle)];
  const origin = [118, 292];
  const step = 26.5;
  const columns = 12;
  const rows = 5;
  const maxRadius = 7.4;
  const minRadius = 2.2;

  const dots = [];
  for (let column = 0; column < columns; column += 1) {
    for (let row = 0; row < rows; row += 1) {
      dots.push({
        key: `${column}-${row}`,
        cx: origin[0] + column * step * along[0] + row * step * across[0],
        cy: origin[1] + column * step * along[1] + row * step * across[1],
        r:
          maxRadius -
          (column / (columns - 1)) * (maxRadius - minRadius),
      });
    }
  }
  return dots;
})();

/**
 * The brush strokes, as upright bars inside a frame rotated 35 degrees -- the
 * rotation is what puts them on the sheet's 55-degree diagonal.
 *
 * `x` is a position *across* that diagonal and `y` one along it. The page's
 * four corners land at x 446 (top-left), 1610 (top-right), -190 (bottom-left)
 * and 974 (bottom-right), so the three clusters below are the sheet's left
 * edge, its bottom-right corner and its top-right corner, and the gap between
 * them is what keeps the middle of the page clear for the text.
 */
const BRUSH_STROKES = [
  { fill: "#8fbce9", x: 96, y: -60, width: 44, height: 760, opacity: 0.22 },
  { fill: "#8fbce9", x: 150, y: 40, width: 16, height: 700, opacity: 0.16 },
  { fill: "#8fbce9", x: 196, y: -20, width: 52, height: 740, opacity: 0.42 },
  { fill: "#8fbce9", x: 210, y: 0, width: 26, height: 700, opacity: 0.35 },
  { fill: "#8fbce9", x: 430, y: -330, width: 70, height: 740, opacity: 0.3 },
  { fill: "#8fbce9", x: 446, y: -320, width: 44, height: 720, opacity: 0.5 },
  { fill: "#8fbce9", x: 466, y: -310, width: 30, height: 700, opacity: 0.35 },
  { fill: "#8fbce9", x: 506, y: -320, width: 90, height: 700, opacity: 0.16 },
  { fill: "#8fbce9", x: -70, y: 300, width: 56, height: 620, opacity: 0.26 },
  { fill: "#5e9ddf", x: 256, y: -20, width: 14, height: 720, opacity: 0.34 },
  { fill: "#5e9ddf", x: 492, y: -320, width: 12, height: 700, opacity: 0.34 },
  { fill: "#5e9ddf", x: 930, y: 1020, width: 22, height: 560, opacity: 0.45 },
  { fill: "#5e9ddf", x: 966, y: 1000, width: 16, height: 560, opacity: 0.3 },
  { fill: "#85c6a4", x: 60, y: 20, width: 18, height: 680, opacity: 0.26 },
  { fill: "#85c6a4", x: 410, y: -300, width: 10, height: 680, opacity: 0.22 },
  { fill: "#7cb0e6", x: 916, y: 1030, width: 48, height: 560, opacity: 0.62 },
  { fill: "#9fc7ef", x: 600, y: -280, width: 26, height: 520, opacity: 0.16 },
  { fill: "#9fc7ef", x: 880, y: 940, width: 46, height: 620, opacity: 0.22 },
  { fill: "#9fc7ef", x: 1160, y: 380, width: 146, height: 800, opacity: 0.18 },
  { fill: "#9fc7ef", x: 1300, y: 400, width: 40, height: 820, opacity: 0.24 },
  { fill: "#9fc7ef", x: 1400, y: 300, width: 90, height: 760, opacity: 0.26 },
  { fill: "#9fc7ef", x: 1510, y: 280, width: 36, height: 720, opacity: 0.24 },
];

export function CertificateArtwork() {
  return (
    <svg
      className="cn-cert-art"
      viewBox="0 0 1421 1107"
      preserveAspectRatio="none"
      aria-hidden="true"
      focusable="false"
    >
      <defs>
        <linearGradient id="cnCertWash" x1="0" y1="1" x2="0.62" y2="0.1">
          <stop offset="0" stopColor="#bcd8f6" stopOpacity="0.28" />
          <stop offset="0.35" stopColor="#e3eefc" stopOpacity="0.1" />
          <stop offset="0.7" stopColor="#ffffff" stopOpacity="0" />
        </linearGradient>
        <linearGradient id="cnCertStrokeFadeGradient" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#000000" />
          <stop offset="0.12" stopColor="#ffffff" />
          <stop offset="0.72" stopColor="#ffffff" />
          <stop offset="1" stopColor="#000000" />
        </linearGradient>
        {/* One mask for every stroke. In objectBoundingBox units it fades
            each bar at its own two ends whatever its length, which is what
            makes them read as brush strokes that start and stop rather than
            as ruled lines across the whole sheet. */}
        <mask id="cnCertStrokeFade" maskContentUnits="objectBoundingBox">
          <rect width="1" height="1" fill="url(#cnCertStrokeFadeGradient)" />
        </mask>
        <filter id="cnCertSoft" x="-10%" y="-10%" width="120%" height="120%">
          <feGaussianBlur stdDeviation="4" />
        </filter>
        <clipPath id="cnCertSheet">
          <rect width="1421" height="1107" />
        </clipPath>
      </defs>

      <g clipPath="url(#cnCertSheet)">
        <rect width="1421" height="1107" fill="#fbfcfe" />
        <rect width="1421" height="1107" fill="url(#cnCertWash)" />

        <g transform="rotate(-35 710 553)" filter="url(#cnCertSoft)">
          {BRUSH_STROKES.map((stroke) => (
            <rect
              key={`${stroke.x}-${stroke.y}-${stroke.width}`}
              x={stroke.x}
              y={stroke.y}
              width={stroke.width}
              height={stroke.height}
              fill={stroke.fill}
              opacity={stroke.opacity}
              mask="url(#cnCertStrokeFade)"
            />
          ))}
        </g>

        {/* The halftone is already in page coordinates, so it must not be
            rotated a second time. */}
        <g fill="#8fbde9" opacity="0.8">
          {HALFTONE_DOTS.map((dot) => (
            <circle
              key={dot.key}
              cx={dot.cx.toFixed(1)}
              cy={dot.cy.toFixed(1)}
              r={dot.r.toFixed(2)}
            />
          ))}
        </g>

        {/* Graduation cap */}
        <g transform="translate(1027 95)" fill="#bcd7f3" opacity="0.45">
          <path d="M0 55 L203 0 L338 97 L168 145 Z" />
          <path
            d="M75 103 L168 148 L273 122 L273 193 Q222 233 168 224 Q112 214 75 190 Z"
            opacity="0.85"
          />
          <path d="M338 97 Q330 130 322 152 L312 150 Q322 128 330 96 Z" />
          <ellipse cx="317" cy="163" rx="15" ry="13" />
          <path d="M317 176 Q302 215 307 243 Q312 262 324 258 Q336 252 333 230 Q330 200 326 176 Z" />
        </g>

        {/* Open book */}
        <g
          transform="translate(55 300)"
          fill="none"
          stroke="#b3d2f0"
          strokeWidth="7"
          strokeLinecap="round"
          strokeLinejoin="round"
          opacity="0.8"
        >
          <path
            d="M145 44 Q92 6 10 16 L10 128 Q92 118 145 156 Q198 118 280 128 L280 16 Q198 6 145 44 Z"
            strokeWidth="9"
          />
          <path d="M145 44 L145 156" strokeWidth="9" />
          <path d="M30 40 Q78 36 122 60" />
          <path d="M30 62 Q78 58 122 82" />
          <path d="M30 84 Q78 80 122 104" />
          <path d="M30 106 Q78 102 122 126" />
          <path d="M260 40 Q212 36 168 60" />
          <path d="M260 62 Q212 58 168 82" />
          <path d="M260 84 Q212 80 168 104" />
          <path d="M260 106 Q212 102 168 126" />
        </g>

        {/* Flask */}
        <g transform="translate(63 645)" opacity="0.85">
          <path
            d="M47 10 L108 10 L108 60 L148 142 Q156 158 139 158 L16 158 Q-1 158 7 142 L47 60 Z"
            fill="none"
            stroke="#a9cdf0"
            strokeWidth="13"
            strokeLinejoin="round"
          />
          <path
            d="M31 103 Q50 94 68 101 Q88 109 104 100 Q113 95 121 99 L139 136 Q144 146 134 146 L21 146 Q11 146 16 136 Z"
            fill="#a9cdf0"
            opacity="0.85"
          />
          <path
            d="M41 4 L114 4"
            fill="none"
            stroke="#a9cdf0"
            strokeWidth="13"
            strokeLinecap="round"
          />
          <circle cx="96" cy="117" r="5" fill="#eaf4fd" />
          <circle cx="109" cy="131" r="4" fill="#eaf4fd" />
          <circle cx="62" cy="-20" r="9" fill="#a9cdf0" opacity="0.7" />
          <circle cx="90" cy="-36" r="5" fill="#a9cdf0" opacity="0.6" />
          <circle cx="42" cy="-40" r="4" fill="#a9cdf0" opacity="0.5" />
        </g>
      </g>
    </svg>
  );
}

/**
 * The Cool Nerdz seal that sits between the two signature blocks.
 *
 * Its "CN" is drawn as SVG text rather than HTML so it scales with the seal
 * instead of with the page -- the rest of the document is sized in artboard
 * units, and a seal is the one element whose lettering has to stay centred in
 * a disc at every size.
 */
export function CertificateSeal() {
  return (
    <svg className="cn-cert-seal" viewBox="0 0 144 144" aria-hidden="true" focusable="false">
      <circle
        cx="72"
        cy="72"
        r="70.5"
        fill="none"
        stroke="var(--cn-cert-accent)"
        strokeWidth="3"
      />
      <g stroke="var(--cn-cert-accent)" strokeWidth="4.5">
        {SEAL_TICKS.map((degrees) => (
          <line
            key={degrees}
            x1="72"
            y1="8"
            x2="72"
            y2="17"
            transform={`rotate(${degrees} 72 72)`}
          />
        ))}
      </g>
      <circle cx="72" cy="72" r="48" fill="var(--cn-cert-accent)" />
      <text
        x="72"
        y="72"
        textAnchor="middle"
        dominantBaseline="central"
        fill="#ffffff"
        fontSize="34"
        fontWeight="700"
        letterSpacing="0.6"
      >
        CN
      </text>
    </svg>
  );
}
