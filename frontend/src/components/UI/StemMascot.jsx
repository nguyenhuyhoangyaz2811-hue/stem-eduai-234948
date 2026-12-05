import React from 'react';

const SIZE_MAP = {
  sm: 48,
  md: 76,
  lg: 108,
};

/**
 * Linh vật đồng hành STEM-EduAI V7.1 — Chú Robot Phòng Lab "Bíp".
 * Vẽ thuần bằng SVG vector (không emoji), tự ẩn sạch khi in ấn A4 (.mascot-no-print).
 * 5 biểu cảm: wave | cheer | thinking | encourage | focus
 */
export default function StemMascot({
  size = 'md',
  mood = 'wave',
  message = '',
  className = '',
}) {
  const px = SIZE_MAP[size] || SIZE_MAP.md;

  const antennaColor =
    mood === 'cheer'
      ? '#10B981'
      : mood === 'encourage'
        ? '#F97316'
        : mood === 'thinking'
          ? '#F59E0B'
          : '#38BDF8';

  const eyeGlow =
    mood === 'cheer'
      ? '#34D399'
      : mood === 'encourage'
        ? '#FBBF24'
        : mood === 'thinking'
          ? '#FCD34D'
          : '#60A5FA';

  const svgNode = (
    <svg
      width={px}
      height={px}
      viewBox="0 0 96 96"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      aria-label={`Linh vật Bíp trạng thái ${mood}`}
      className={`shrink-0 select-none ${message ? '' : className}`}
    >
      {/* Bóng nền tiếp đất nhẹ */}
      <ellipse cx="48" cy="89" rx="22" ry="4" fill="#1E293B" fillOpacity="0.14" />

      {/* Ăng-ten & tia sáng nhỏ */}
      <line x1="48" y1="22" x2="48" y2="12" stroke="#1E293B" strokeWidth="3" strokeLinecap="round" />
      <circle cx="48" cy="10" r="5" fill={antennaColor} stroke="#1E293B" strokeWidth="2.4" />
      <circle cx="46.5" cy="8.5" r="1.5" fill="#FFFFFF" />

      {mood === 'cheer' && (
        <g stroke="#F59E0B" strokeWidth="2.2" strokeLinecap="round">
          <line x1="34" y1="9" x2="30" y2="5" />
          <line x1="62" y1="9" x2="66" y2="5" />
          <line x1="25" y1="20" x2="20" y2="18" />
          <line x1="71" y1="20" x2="76" y2="18" />
        </g>
      )}

      {mood === 'thinking' && (
        <g>
          <circle cx="66" cy="14" r="2.2" fill="#F59E0B" />
          <circle cx="72" cy="9" r="3" fill="#F59E0B" />
        </g>
      )}

      {/* Tay trái */}
      {mood === 'cheer' ? (
        <path
          d="M24 64 C14 58, 12 46, 17 38"
          stroke="#1E293B"
          strokeWidth="6"
          strokeLinecap="round"
        />
      ) : (
        <path
          d="M24 64 C16 66, 14 73, 18 77"
          stroke="#1E293B"
          strokeWidth="6"
          strokeLinecap="round"
        />
      )}
      {mood === 'cheer' ? (
        <path
          d="M24 64 C14 58, 12 46, 17 38"
          stroke="#93C5FD"
          strokeWidth="2.8"
          strokeLinecap="round"
        />
      ) : (
        <path
          d="M24 64 C16 66, 14 73, 18 77"
          stroke="#93C5FD"
          strokeWidth="2.8"
          strokeLinecap="round"
        />
      )}

      {/* Tay phải */}
      {mood === 'wave' || mood === 'cheer' ? (
        <>
          <path
            d="M72 64 C82 56, 84 44, 79 35"
            stroke="#1E293B"
            strokeWidth="6"
            strokeLinecap="round"
          />
          <path
            d="M72 64 C82 56, 84 44, 79 35"
            stroke="#93C5FD"
            strokeWidth="2.8"
            strokeLinecap="round"
          />
          {mood === 'wave' && (
            <g stroke="#F97316" strokeWidth="2.2" strokeLinecap="round">
              <path d="M84 29 C87 31, 88 34, 87 37" />
              <path d="M88 26 C92 29, 93 34, 92 38" />
            </g>
          )}
        </>
      ) : mood === 'thinking' ? (
        <>
          <path
            d="M72 64 C78 60, 74 53, 66 53"
            stroke="#1E293B"
            strokeWidth="6"
            strokeLinecap="round"
          />
          <path
            d="M72 64 C78 60, 74 53, 66 53"
            stroke="#93C5FD"
            strokeWidth="2.8"
            strokeLinecap="round"
          />
        </>
      ) : (
        <>
          <path
            d="M72 64 C80 66, 82 73, 78 77"
            stroke="#1E293B"
            strokeWidth="6"
            strokeLinecap="round"
          />
          <path
            d="M72 64 C80 66, 82 73, 78 77"
            stroke="#93C5FD"
            strokeWidth="2.8"
            strokeLinecap="round"
          />
        </>
      )}

      {/* Thân robot tròn thân thiện */}
      <rect
        x="26"
        y="58"
        width="44"
        height="25"
        rx="12"
        fill="#FFFFFF"
        stroke="#1E293B"
        strokeWidth="2.6"
      />
      {/* Áo blouse phòng Lab & huy hiệu ngực */}
      <path d="M40 59 L48 69 L56 59" fill="#DBEAFE" stroke="#1E293B" strokeWidth="2" strokeLinejoin="round" />
      <rect x="40" y="72" width="16" height="6" rx="3" fill={mood === 'cheer' ? '#10B981' : '#2563EB'} />
      <circle cx="44" cy="75" r="1.4" fill="#FFFFFF" />
      <circle cx="48" cy="75" r="1.4" fill="#FDE047" />
      <circle cx="52" cy="75" r="1.4" fill="#FFFFFF" />

      {/* Tai cảm biến 2 bên */}
      <rect x="16" y="34" width="7" height="14" rx="3.5" fill="#F97316" stroke="#1E293B" strokeWidth="2.4" />
      <rect x="73" y="34" width="7" height="14" rx="3.5" fill="#F97316" stroke="#1E293B" strokeWidth="2.4" />

      {/* Đầu robot bo tròn */}
      <rect
        x="21"
        y="21"
        width="54"
        height="40"
        rx="16"
        fill="#EFF6FF"
        stroke="#1E293B"
        strokeWidth="2.6"
      />
      {/* Dải sáng bóng nhẹ ở đỉnh đầu */}
      <path d="M32 25 H52" stroke="#FFFFFF" strokeWidth="3" strokeLinecap="round" />

      {/* Màn hình khuôn mặt màu Midnight ấm */}
      <rect
        x="27"
        y="29"
        width="42"
        height="26"
        rx="10"
        fill="#1A2030"
        stroke="#1E293B"
        strokeWidth="2"
      />

      {/* Má hồng thân thiện */}
      <ellipse cx="33" cy="46" rx="3.2" ry="1.8" fill="#FB7185" fillOpacity="0.65" />
      <ellipse cx="63" cy="46" rx="3.2" ry="1.8" fill="#FB7185" fillOpacity="0.65" />

      {/* Biểu cảm mắt & miệng theo từng mood */}
      {mood === 'wave' && (
        <g>
          <path d="M35 40 Q39 35 43 40" stroke={eyeGlow} strokeWidth="2.8" strokeLinecap="round" />
          <path d="M53 40 Q57 35 61 40" stroke={eyeGlow} strokeWidth="2.8" strokeLinecap="round" />
          <path d="M43 47 Q48 51.5 53 47" stroke="#FFFFFF" strokeWidth="2.4" strokeLinecap="round" />
        </g>
      )}

      {mood === 'cheer' && (
        <g>
          <path d="M35 40 L39 36 L43 40" stroke={eyeGlow} strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" />
          <path d="M53 40 L57 36 L61 40" stroke={eyeGlow} strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" />
          <path d="M42 45.5 Q48 53 54 45.5 Z" fill="#FFFFFF" />
        </g>
      )}

      {mood === 'thinking' && (
        <g>
          <circle cx="39" cy="39.5" r="3.4" fill={eyeGlow} />
          <circle cx="40.2" cy="38.2" r="1.1" fill="#FFFFFF" />
          <line x1="53" y1="39.5" x2="61" y2="39.5" stroke={eyeGlow} strokeWidth="2.8" strokeLinecap="round" />
          <path d="M44 48 Q48 46.5 52 48.5" stroke="#FFFFFF" strokeWidth="2.2" strokeLinecap="round" />
        </g>
      )}

      {mood === 'encourage' && (
        <g>
          <circle cx="39" cy="40" r="3.3" fill={eyeGlow} />
          <circle cx="40" cy="38.8" r="1.2" fill="#FFFFFF" />
          <circle cx="57" cy="40" r="3.3" fill={eyeGlow} />
          <circle cx="58" cy="38.8" r="1.2" fill="#FFFFFF" />
          <path d="M43 47.5 Q48 50.5 53 47.5" stroke="#FFFFFF" strokeWidth="2.3" strokeLinecap="round" />
        </g>
      )}

      {mood === 'focus' && (
        <g>
          <rect x="33" y="36" width="12" height="7" rx="3.5" fill="#2563EB" stroke="#93C5FD" strokeWidth="1.5" />
          <rect x="51" y="36" width="12" height="7" rx="3.5" fill="#2563EB" stroke="#93C5FD" strokeWidth="1.5" />
          <line x1="45" y1="39.5" x2="51" y2="39.5" stroke="#93C5FD" strokeWidth="1.8" />
          <circle cx="39" cy="39.5" r="1.6" fill="#FFFFFF" />
          <circle cx="57" cy="39.5" r="1.6" fill="#FFFFFF" />
          <path d="M44 48 H52" stroke="#FFFFFF" strokeWidth="2.2" strokeLinecap="round" />
        </g>
      )}

      {/* Cặp kính bảo hộ phòng thí nghiệm gác gọn trên trán (trừ focus đang đeo kính) */}
      {mood !== 'focus' && (
        <g>
          <rect x="30" y="19" width="15" height="9" rx="4.5" fill="#38BDF8" fillOpacity="0.88" stroke="#1E293B" strokeWidth="2.2" />
          <rect x="51" y="19" width="15" height="9" rx="4.5" fill="#38BDF8" fillOpacity="0.88" stroke="#1E293B" strokeWidth="2.2" />
          <line x1="45" y1="23.5" x2="51" y2="23.5" stroke="#1E293B" strokeWidth="2.4" />
          <line x1="33.5" y1="22" x2="36.5" y2="22" stroke="#FFFFFF" strokeWidth="1.6" strokeLinecap="round" />
          <line x1="54.5" y1="22" x2="57.5" y2="22" stroke="#FFFFFF" strokeWidth="1.6" strokeLinecap="round" />
        </g>
      )}
    </svg>
  );

  if (!message) {
    return <span className={`inline-flex mascot-no-print ${className}`}>{svgNode}</span>;
  }

  return (
    <div className={`mascot-no-print inline-flex items-center gap-3 ${className}`}>
      {svgNode}
      <div className="relative px-3.5 py-2 rounded-[14px] bg-surface border-2 border-borderline border-b-[3px] border-b-borderstrong text-[13px] font-medium text-ink leading-snug max-w-sm">
        <span
          aria-hidden="true"
          className="absolute -left-2 top-1/2 -translate-y-1/2 w-3 h-3 rotate-45 bg-surface border-l-2 border-b-2 border-borderline"
        />
        <span className="relative z-10">{message}</span>
      </div>
    </div>
  );
}
