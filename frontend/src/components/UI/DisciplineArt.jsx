/**
 * 8 hình minh họa hình học Vector SVG thủ công (Editorial Geometric Illustrations)
 * cho 8 môn học chuyên sâu V4.0. Không dùng emoji hay ảnh ngoài.
 */

export default function DisciplineArt({ code, color = '#1D4ED8', size = 36 }) {
  const renderShape = () => {
    switch (code) {
      case 'PHYSICS':
        return (
          <g>
            <path d="M 6 30 Q 18 6 30 30" fill="none" stroke={color} strokeWidth="2.4" strokeLinecap="round" />
            <line x1="5" y1="30" x2="31" y2="30" stroke={color} strokeOpacity="0.55" strokeWidth="1.8" strokeLinecap="round" />
            <circle cx="18" cy="18" r="3.6" fill={color} />
          </g>
        );
      case 'CHEMISTRY':
        return (
          <g>
            <path d="M 14 7 L 14 14 L 7 28 C 6.4 29.3 7.3 31 8.8 31 L 27.2 31 C 28.7 31 29.6 29.3 29 28 L 22 14 L 22 7 Z" fill={color} fillOpacity="0.22" stroke={color} strokeWidth="2.2" strokeLinejoin="round" />
            <line x1="12" y1="7" x2="24" y2="7" stroke={color} strokeWidth="2.2" strokeLinecap="round" />
            <circle cx="15" cy="24" r="2.2" fill={color} />
            <circle cx="21" cy="26" r="1.8" fill={color} />
          </g>
        );
      case 'BIOLOGY':
        return (
          <g>
            <path d="M 10 7 C 24 12, 12 24, 26 29" fill="none" stroke={color} strokeWidth="2.3" strokeLinecap="round" />
            <path d="M 26 7 C 12 12, 24 24, 10 29" fill="none" stroke={color} strokeOpacity="0.68" strokeWidth="2.3" strokeLinecap="round" />
            <line x1="13" y1="12" x2="23" y2="12" stroke={color} strokeWidth="1.8" strokeLinecap="round" />
            <line x1="12" y1="18" x2="24" y2="18" stroke={color} strokeWidth="1.8" strokeLinecap="round" />
            <line x1="13" y1="24" x2="23" y2="24" stroke={color} strokeWidth="1.8" strokeLinecap="round" />
          </g>
        );
      case 'ASTRONOMY':
        return (
          <g>
            <ellipse cx="18" cy="18" rx="13" ry="7.5" transform="rotate(-24 18 18)" fill="none" stroke={color} strokeWidth="2.1" />
            <circle cx="21" cy="17" r="4.4" fill="#FB923C" />
            <circle cx="9.5" cy="14.5" r="2.8" fill={color} />
          </g>
        );
      case 'COMPUTER_SCIENCE':
        return (
          <g>
            <rect x="6" y="21" width="5" height="9" rx="1.5" fill={color} fillOpacity="0.58" />
            <rect x="13" y="14" width="5" height="16" rx="1.5" fill={color} fillOpacity="0.82" />
            <rect x="20" y="8" width="5" height="22" rx="1.5" fill={color} />
            <circle cx="29" cy="12" r="2.8" fill="#FB923C" />
          </g>
        );
      case 'ELECTRICAL_ENG':
        return (
          <g>
            <rect x="7" y="10" width="22" height="16" rx="3" fill={color} fillOpacity="0.2" stroke={color} strokeWidth="2.1" />
            <path d="M 11 18 L 15 18 L 17 13 L 20 23 L 22 18 L 25 18" fill="none" stroke={color} strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
          </g>
        );
      case 'MECHANICS_ROBOTICS':
        return (
          <g>
            <line x1="9" y1="28" x2="18" y2="17" stroke={color} strokeWidth="3.2" strokeLinecap="round" />
            <line x1="18" y1="17" x2="28" y2="11" stroke={color} strokeOpacity="0.75" strokeWidth="2.8" strokeLinecap="round" />
            <circle cx="9" cy="28" r="3" fill="var(--bg-surface)" stroke={color} strokeWidth="2.2" />
            <circle cx="18" cy="17" r="2.8" fill="var(--bg-surface)" stroke={color} strokeWidth="2.2" />
            <circle cx="28" cy="11" r="2.8" fill={color} />
          </g>
        );
      case 'APPLIED_MATH':
      default:
        return (
          <g>
            <line x1="6" y1="26" x2="30" y2="26" stroke={color} strokeOpacity="0.55" strokeWidth="1.8" strokeLinecap="round" />
            <line x1="10" y1="7" x2="10" y2="30" stroke={color} strokeOpacity="0.55" strokeWidth="1.8" strokeLinecap="round" />
            <path d="M 10 26 C 14 8, 22 30, 29 10" fill="none" stroke={color} strokeWidth="2.4" strokeLinecap="round" />
            <circle cx="29" cy="10" r="2.8" fill={color} />
          </g>
        );
    }
  };

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 36 36"
      fill="none"
      aria-hidden="true"
      className="shrink-0"
    >
      {renderShape()}
    </svg>
  );
}
