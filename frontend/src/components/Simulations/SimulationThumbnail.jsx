/**
 * Bộ 12 hình minh họa Vector SVG sắc nét (không phụ thuộc ảnh ngoài)
 * dùng cho thẻ phòng mô phỏng trong Thư viện SimulationCatalogPage (/simulations).
 */

export default function SimulationThumbnail({ simType, className = 'w-full h-36' }) {
  const strokeMain = 'currentColor';

  const renderArtwork = () => {
    switch (simType) {
      case 'PROJECTILE_MOTION':
        return (
          <g>
            <line x1="20" y1="98" x2="200" y2="98" stroke={strokeMain} strokeOpacity="0.3" strokeWidth="1.5" />
            <line x1="28" y1="22" x2="28" y2="104" stroke={strokeMain} strokeOpacity="0.3" strokeWidth="1.5" />
            <path d="M 28 98 Q 108 12 188 98" fill="none" stroke="#0D7A6F" strokeWidth="2.5" />
            <path d="M 28 98 Q 92 42 156 98" fill="none" stroke="#D97706" strokeWidth="1.6" strokeDasharray="4 4" />
            <circle cx="108" cy="55" r="4.5" fill="#BE123C" />
            <line x1="108" y1="55" x2="108" y2="98" stroke={strokeMain} strokeOpacity="0.25" strokeDasharray="3 3" />
          </g>
        );

      case 'PENDULUM_ENERGY':
        return (
          <g>
            <line x1="48" y1="20" x2="112" y2="20" stroke={strokeMain} strokeOpacity="0.45" strokeWidth="3" />
            <line x1="80" y1="20" x2="80" y2="94" stroke={strokeMain} strokeOpacity="0.2" strokeDasharray="3 3" />
            <path d="M 46 84 A 72 72 0 0 0 114 84" fill="none" stroke={strokeMain} strokeOpacity="0.25" strokeWidth="1.5" />
            <line x1="80" y1="20" x2="114" y2="82" stroke={strokeMain} strokeWidth="2" />
            <circle cx="114" cy="82" r="10" fill="#0D7A6F" />
            <rect x="148" y="44" width="14" height="52" rx="2" fill="#0369A1" opacity="0.85" />
            <rect x="168" y="64" width="14" height="32" rx="2" fill="#D97706" opacity="0.85" />
            <rect x="188" y="34" width="14" height="62" rx="2" fill="#0D7A6F" opacity="0.85" />
          </g>
        );

      case 'CHEM_REACTION':
        return (
          <g>
            <rect x="20" y="20" width="98" height="80" rx="6" fill="none" stroke={strokeMain} strokeOpacity="0.28" strokeWidth="1.5" />
            <circle cx="46" cy="46" r="6" fill="#0D7A6F" />
            <circle cx="88" cy="42" r="6" fill="#D97706" />
            <circle cx="66" cy="64" r="6" fill="#0D7A6F" />
            <circle cx="76" cy="68" r="6" fill="#D97706" />
            <circle cx="71" cy="66" r="14" fill="none" stroke="#15803D" strokeWidth="1.6" strokeDasharray="3 2" />
            <circle cx="44" cy="82" r="5.5" fill="#D97706" />
            <path d="M 132 82 C 148 82, 154 28, 168 28 C 182 28, 188 92, 204 92" fill="none" stroke="#BE123C" strokeWidth="1.6" strokeDasharray="3 3" />
            <path d="M 132 82 C 148 82, 154 52, 168 52 C 182 52, 188 92, 204 92" fill="none" stroke="#15803D" strokeWidth="2.4" />
          </g>
        );

      case 'BINARY_SEARCH':
        return (
          <g>
            {[0, 1, 2, 3, 4, 5, 6].map((i) => {
              const x = 22 + i * 26;
              const isMid = i === 3;
              const out = i < 2;
              return (
                <g key={i}>
                  <rect
                    x={x}
                    y="42"
                    width="22"
                    height="30"
                    rx="4"
                    fill={isMid ? '#D97706' : out ? 'currentColor' : '#0369A1'}
                    fillOpacity={isMid ? 0.92 : out ? 0.1 : 0.22}
                    stroke={isMid ? '#D97706' : '#0369A1'}
                    strokeOpacity={out ? 0.2 : 0.65}
                    strokeWidth="1.3"
                  />
                </g>
              );
            })}
            <text x="111" y="88" textAnchor="middle" fontSize="10" fontFamily="monospace" fill="#D97706" fontWeight="700">
              MID
            </text>
            <text x="85" y="88" textAnchor="middle" fontSize="10" fontFamily="monospace" fill="#0369A1" fontWeight="700">
              L
            </text>
            <text x="189" y="88" textAnchor="middle" fontSize="10" fontFamily="monospace" fill="#BE123C" fontWeight="700">
              R
            </text>
          </g>
        );

      case 'SORTING_ALGO':
        return (
          <g>
            {[28, 54, 40, 74, 62, 34, 82, 48].map((hVal, idx) => (
              <rect
                key={idx}
                x={24 + idx * 22}
                y={102 - hVal}
                width="16"
                height={hVal}
                rx="3"
                fill={idx === 3 || idx === 4 ? '#D97706' : idx >= 6 ? '#0D7A6F' : '#0369A1'}
                fillOpacity={idx >= 6 ? 0.9 : 0.78}
              />
            ))}
          </g>
        );

      case 'PATHFINDING_GRID':
        return (
          <g>
            {[0, 1, 2, 3].map((r) =>
              [0, 1, 2, 3, 4, 5, 6].map((c) => {
                const isWall = (c === 2 && r < 3) || (c === 4 && r > 0);
                const isStart = r === 1 && c === 0;
                const isEnd = r === 2 && c === 6;
                const isPath =
                  (r === 1 && c === 1) ||
                  (r === 2 && c === 1) ||
                  (r === 3 && c >= 1 && c <= 3) ||
                  (r === 0 && c >= 3 && c <= 5) ||
                  (c === 3 && r >= 1 && r <= 2) ||
                  (c === 5 && r >= 1 && r <= 2);
                const fill = isStart
                  ? '#0D7A6F'
                  : isEnd
                  ? '#BE123C'
                  : isWall
                  ? '#475569'
                  : isPath
                  ? '#15803D'
                  : 'currentColor';
                const op = isStart || isEnd || isWall ? 0.9 : isPath ? 0.55 : 0.08;
                return (
                  <rect
                    key={`${r}-${c}`}
                    x={26 + c * 24}
                    y={20 + r * 20}
                    width="21"
                    height="17"
                    rx="2"
                    fill={fill}
                    fillOpacity={op}
                  />
                );
              })
            )}
          </g>
        );

      case 'LOGIC_CIRCUIT':
        return (
          <g>
            <line x1="28" y1="46" x2="78" y2="46" stroke="#0D7A6F" strokeWidth="2.5" />
            <line x1="28" y1="74" x2="78" y2="74" stroke={strokeMain} strokeOpacity="0.35" strokeWidth="2" />
            <path d="M 78 34 L 110 34 A 26 26 0 0 1 110 86 L 78 86 Z" fill="none" stroke={strokeMain} strokeWidth="2.2" />
            <line x1="136" y1="60" x2="178" y2="60" stroke="#15803D" strokeWidth="2.6" />
            <circle cx="186" cy="60" r="10" fill="#15803D" fillOpacity="0.85" />
            <circle cx="28" cy="46" r="5" fill="#0D7A6F" />
            <circle cx="28" cy="74" r="5" fill={strokeMain} fillOpacity="0.35" />
          </g>
        );

      case 'OHM_CIRCUIT':
        return (
          <g>
            <rect x="34" y="28" width="152" height="64" rx="4" fill="none" stroke={strokeMain} strokeOpacity="0.4" strokeWidth="2" />
            <rect x="22" y="46" width="24" height="28" rx="4" fill="#D97706" fillOpacity="0.85" />
            <rect x="82" y="18" width="56" height="20" rx="4" fill="#0369A1" fillOpacity="0.85" />
            <rect x="82" y="82" width="56" height="20" rx="4" fill="#0D7A6F" fillOpacity="0.85" />
            <circle cx="186" cy="60" r="11" fill="#F59E0B" fillOpacity="0.65" stroke="#D97706" strokeWidth="1.8" />
          </g>
        );

      case 'OPTICS_LENS':
        return (
          <g>
            <line x1="18" y1="62" x2="202" y2="62" stroke={strokeMain} strokeOpacity="0.3" strokeWidth="1.5" />
            <path d="M 110 18 Q 124 62 110 106 Q 96 62 110 18 Z" fill="#0369A1" fillOpacity="0.2" stroke="#0369A1" strokeWidth="2" />
            <line x1="46" y1="62" x2="46" y2="34" stroke="#0D7A6F" strokeWidth="2.5" />
            <line x1="46" y1="34" x2="110" y2="34" stroke="#D97706" strokeWidth="1.6" />
            <line x1="110" y1="34" x2="176" y2="90" stroke="#D97706" strokeWidth="1.6" />
            <line x1="46" y1="34" x2="176" y2="90" stroke="#0D7A6F" strokeWidth="1.6" />
            <line x1="176" y1="62" x2="176" y2="90" stroke="#BE123C" strokeWidth="2.5" />
          </g>
        );

      case 'GRAPH_FUNCTION':
        return (
          <g>
            <line x1="20" y1="64" x2="200" y2="64" stroke={strokeMain} strokeOpacity="0.3" strokeWidth="1.4" />
            <line x1="110" y1="14" x2="110" y2="108" stroke={strokeMain} strokeOpacity="0.3" strokeWidth="1.4" />
            <path d="M 52 20 Q 110 128 168 20" fill="none" stroke="#0D7A6F" strokeWidth="2.6" />
            <path d="M 62 24 Q 124 114 186 24" fill="none" stroke="#D97706" strokeWidth="1.5" strokeDasharray="4 4" />
            <circle cx="110" cy="74" r="4.5" fill="#BE123C" />
          </g>
        );

      case 'TRIG_UNIT_CIRCLE':
        return (
          <g>
            <circle cx="58" cy="60" r="32" fill="none" stroke={strokeMain} strokeOpacity="0.35" strokeWidth="1.8" />
            <line x1="58" y1="60" x2="80" y2="37" stroke={strokeMain} strokeWidth="2" />
            <line x1="80" y1="60" x2="80" y2="37" stroke="#0D7A6F" strokeWidth="2.4" />
            <line x1="58" y1="60" x2="80" y2="60" stroke="#0369A1" strokeWidth="2.4" />
            <line x1="80" y1="37" x2="132" y2="37" stroke="#BE123C" strokeDasharray="3 3" strokeWidth="1.2" />
            <path
              d="M 104 60 Q 124 14 146 60 T 194 60"
              fill="none"
              stroke="#0D7A6F"
              strokeWidth="2.5"
            />
            <circle cx="132" cy="37" r="4" fill="#BE123C" />
          </g>
        );

      case 'VECTOR_2D':
      default:
        return (
          <g>
            <line x1="22" y1="92" x2="198" y2="92" stroke={strokeMain} strokeOpacity="0.25" strokeWidth="1.3" />
            <line x1="52" y1="18" x2="52" y2="104" stroke={strokeMain} strokeOpacity="0.25" strokeWidth="1.3" />
            <line x1="52" y1="92" x2="146" y2="70" stroke="#0369A1" strokeWidth="2.6" />
            <line x1="52" y1="92" x2="96" y2="34" stroke="#D97706" strokeWidth="2.6" />
            <line x1="146" y1="70" x2="190" y2="12" stroke={strokeMain} strokeOpacity="0.3" strokeDasharray="3 3" />
            <line x1="96" y1="34" x2="190" y2="12" stroke={strokeMain} strokeOpacity="0.3" strokeDasharray="3 3" />
            <line x1="52" y1="92" x2="188" y2="14" stroke="#0D7A6F" strokeWidth="2.8" />
            <circle cx="146" cy="70" r="4" fill="#0369A1" />
            <circle cx="96" cy="34" r="4" fill="#D97706" />
          </g>
        );
    }
  };

  return (
    <div className={`bg-subtle/80 border-b border-borderline flex items-center justify-center overflow-hidden ${className}`}>
      <svg
        viewBox="0 0 220 120"
        className="w-full h-full text-ink-primary"
        role="img"
        aria-label={`Minh họa phòng mô phỏng ${simType}`}
      >
        {renderArtwork()}
      </svg>
    </div>
  );
}
