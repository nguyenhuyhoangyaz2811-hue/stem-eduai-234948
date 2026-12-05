import React, { useEffect, useRef, useState } from 'react';

const SIZE_MAP = {
  sm: 48,
  md: 76,
  lg: 108,
};

const MOOD_LABEL_VI = {
  wave: 'vẫy tay chào',
  cheer: 'ăn mừng phấn khởi',
  thinking: 'đang suy nghĩ gợi ý',
  encourage: 'động viên thân thiện',
  focus: 'tập trung phòng thí nghiệm',
};

/**
 * Linh vật đồng hành STEM-EduAI V7.2 — Chú Gấu Trúc Phòng Lab "Pando".
 * Vẽ thuần bằng SVG vector sắc nét kèm chuyển động CSS Keyframes mượt mà,
 * tôn trọng prefers-reduced-motion và tự ẩn sạch khi in ấn A4 (.mascot-no-print).
 * 5 biểu cảm: wave | cheer | thinking | encourage | focus
 */
export default function StemMascot({
  size = 'md',
  mood = 'wave',
  message = '',
  className = '',
}) {
  const px = SIZE_MAP[size] || SIZE_MAP.md;
  const [hopped, setHopped] = useState(false);
  const hopTimerRef = useRef(null);

  useEffect(() => {
    return () => {
      if (hopTimerRef.current) {
        window.clearTimeout(hopTimerRef.current);
      }
    };
  }, []);

  const triggerJoyHop = () => {
    setHopped(false);
    if (hopTimerRef.current) {
      window.clearTimeout(hopTimerRef.current);
    }
    window.requestAnimationFrame(() => {
      setHopped(true);
      hopTimerRef.current = window.setTimeout(() => setHopped(false), 480);
    });
  };

  const isCheer = mood === 'cheer';
  const isWave = mood === 'wave';
  const isThinking = mood === 'thinking';
  const isEncourage = mood === 'encourage';
  const isFocus = mood === 'focus';

  const headMotionCls = isThinking
    ? 'panda-head-tilt'
    : isEncourage
      ? 'panda-head-nod'
      : '';

  const earMotionClsL = isFocus ? 'panda-ear-focus-l' : 'panda-ear-wiggle-l';
  const earMotionClsR = isFocus ? 'panda-ear-focus-r' : 'panda-ear-wiggle-r';

  const cheekOpacity = isEncourage || isCheer ? 0.72 : 0.54;
  const moodDesc = MOOD_LABEL_VI[mood] || mood;

  const svgNode = (
    <span
      onClick={triggerJoyHop}
      className={`panda-interactive inline-flex items-center justify-center cursor-pointer transition-transform duration-200 ease-out hover:-translate-y-1 hover:-rotate-2 active:scale-95 ${
        hopped ? 'panda-hop' : ''
      } ${message ? '' : className}`}
    >
      <svg
        width={px}
        height={px}
        viewBox="0 0 100 100"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        role="img"
        aria-label={`Linh vật Gấu trúc Pando đang ${moodDesc}`}
        className="shrink-0 select-none overflow-visible"
      >
        {/* Bóng tiếp đất mềm phía dưới Pando */}
        <ellipse
          cx="50"
          cy="92"
          rx="22"
          ry="3.8"
          fill="#0F172A"
          fillOpacity="0.16"
          className={isCheer ? 'panda-shadow-cheer' : 'panda-shadow-idle'}
        />

        {/* Hiệu ứng xung quanh theo mood (Ngôi sao + lá trúc khi cheer; chấm suy nghĩ khi thinking) */}
        {isCheer && (
          <g className="panda-sparkle">
            {/* Ngôi sao vàng trái trên */}
            <path
              d="M15 16 L16.8 11.5 L18.6 16 L23 17.8 L18.6 19.6 L16.8 24 L15 19.6 L10.5 17.8 Z"
              fill="#F59E0B"
            />
            {/* Ngôi sao vàng phải trên */}
            <path
              d="M82 13 L83.5 9.5 L85 13 L88.5 14.5 L85 16 L83.5 19.5 L82 16 L78.5 14.5 Z"
              fill="#F59E0B"
            />
            {/* 2 lá trúc xanh nhỏ tươi vui */}
            <path
              d="M86 30 C92 25, 96 27, 94 33 C90 34, 86 33, 86 30 Z"
              fill="#10B981"
              stroke="#047857"
              strokeWidth="1.2"
            />
            <path
              d="M12 31 C6 27, 3 30, 6 35 C9 35.5, 12 34, 12 31 Z"
              fill="#10B981"
              stroke="#047857"
              strokeWidth="1.2"
            />
          </g>
        )}

        {isThinking && (
          <g className="panda-thought">
            <circle cx="80" cy="22" r="2.2" fill="#F59E0B" />
            <circle cx="86" cy="15.5" r="3.1" fill="#F59E0B" />
            <circle cx="92.5" cy="9.5" r="4" fill="#FBBF24" stroke="#B45309" strokeWidth="1.3" />
          </g>
        )}

        {/* Toàn bộ cơ thể Gấu trúc Pando (nhịp thở nhẹ idle + nhảy nhún khi cheer) */}
        <g className={`panda-body ${isCheer ? 'panda-mood-cheer' : ''}`}>
          {/* Hai bàn chân gấu trúc tròn màu than chì */}
          <ellipse cx="37.5" cy="86" rx="8.5" ry="4.6" fill="#1E293B" />
          <ellipse cx="37.5" cy="86.3" rx="3.4" ry="1.8" fill="#475569" />
          <ellipse cx="62.5" cy="86" rx="8.5" ry="4.6" fill="#1E293B" />
          <ellipse cx="62.5" cy="86.3" rx="3.4" ry="1.8" fill="#475569" />

          {/* Tay trái gấu trúc */}
          {isCheer ? (
            <g className="panda-paw-cheer-l">
              <path
                d="M28 67 C16 61, 13 48, 18 39"
                stroke="#1E293B"
                strokeWidth="10.5"
                strokeLinecap="round"
              />
              <circle cx="18" cy="39" r="2.4" fill="#475569" />
            </g>
          ) : isEncourage ? (
            <g>
              <path
                d="M28 67 C19 64, 16 57, 20 51"
                stroke="#1E293B"
                strokeWidth="10"
                strokeLinecap="round"
              />
              <circle cx="20" cy="51.5" r="2.2" fill="#475569" />
            </g>
          ) : (
            <path
              d="M29 67 C20 70, 19 77, 24 80"
              stroke="#1E293B"
              strokeWidth="10"
              strokeLinecap="round"
            />
          )}

          {/* Tay phải gấu trúc (vẫy chào ở wave, giơ cao ở cheer, đặt lên cằm ở thinking) */}
          {isWave ? (
            <g className="panda-paw-wave">
              <path
                d="M71 66 C82 59, 86 47, 81 37"
                stroke="#1E293B"
                strokeWidth="10.5"
                strokeLinecap="round"
              />
              <circle cx="81" cy="37.5" r="2.4" fill="#475569" />
              {/* Vạch chuyển động vẫy tay màu cam san hô */}
              <g stroke="#F97316" strokeWidth="2.2" strokeLinecap="round">
                <path d="M89 30 C92 33, 93 37, 91.5 40.5" />
                <path d="M93.5 27 C97 31, 98 37, 96.5 41.5" />
              </g>
            </g>
          ) : isCheer ? (
            <g className="panda-paw-cheer-r">
              <path
                d="M72 67 C84 61, 87 48, 82 39"
                stroke="#1E293B"
                strokeWidth="10.5"
                strokeLinecap="round"
              />
              <circle cx="82" cy="39" r="2.4" fill="#475569" />
            </g>
          ) : isThinking ? (
            <g>
              <path
                d="M70 68 C78 63, 73 54, 62 56"
                stroke="#1E293B"
                strokeWidth="9.5"
                strokeLinecap="round"
              />
              <circle cx="62" cy="56" r="2" fill="#475569" />
            </g>
          ) : (
            <path
              d="M71 67 C80 70, 81 77, 76 80"
              stroke="#1E293B"
              strokeWidth="10"
              strokeLinecap="round"
            />
          )}

          {/* Thân gấu trúc trắng kem bầu bĩnh, viền rõ cho cả Nền Sáng & Nền Tối */}
          <rect
            x="27"
            y="59"
            width="46"
            height="28"
            rx="14"
            fill="#FFFDF8"
            stroke="#1E293B"
            strokeWidth="2.6"
          />
          {/* Bóng bụng ấm nhẹ tạo khối mềm mại */}
          <ellipse cx="50" cy="77.5" rx="14.5" ry="6.2" fill="#F1ECE1" />

          {/* Dải vai đen đặc trưng của gấu trúc */}
          <path
            d="M29 66 C36 62, 64 62, 71 66 L70 71 C62 67.5, 38 67.5, 30 71 Z"
            fill="#1E293B"
          />

          {/* Khăn quàng học sinh STEM màu Xanh Cobalt + viền Cam San hô */}
          <path
            d="M36 62.5 Q50 68.5 64 62.5 L57.5 72.5 Q50 76.5 42.5 72.5 Z"
            fill="#2563EB"
            stroke="#1E293B"
            strokeWidth="2"
            strokeLinejoin="round"
          />
          <path
            d="M42 69.5 Q50 73.2 58 69.5"
            stroke="#F97316"
            strokeWidth="2.2"
            strokeLinecap="round"
          />
          {/* Huy hiệu STEM nhỏ tròn sáng giữa khăn quàng */}
          <circle cx="50" cy="67" r="3" fill="#FBBF24" stroke="#1E293B" strokeWidth="1.5" />

          {/* ĐẦU GẤU TRÚC (nghiêng đầu khi thinking, gật đầu khi encourage) */}
          <g className={headMotionCls}>
            {/* 2 tai tròn đen đặc trưng vẫy nhẹ tự nhiên */}
            <g className={earMotionClsL}>
              <circle cx="27" cy="24" r="10.2" fill="#1E293B" />
              <circle cx="27.8" cy="24.6" r="4.6" fill="#334155" />
            </g>
            <g className={earMotionClsR}>
              <circle cx="73" cy="24" r="10.2" fill="#1E293B" />
              <circle cx="72.2" cy="24.6" r="4.6" fill="#334155" />
            </g>

            {/* Khuôn đầu trắng kem tròn đầy, viền đậm tinh tế */}
            <ellipse
              cx="50"
              cy="43.5"
              rx="27.5"
              ry="23"
              fill="#FFFDF8"
              stroke="#1E293B"
              strokeWidth="2.6"
            />
            {/* Ánh sáng nhẹ đỉnh trán */}
            <path
              d="M38 25.2 Q50 22.4 62 25.2"
              stroke="#FFFFFF"
              strokeWidth="2.6"
              strokeLinecap="round"
            />

            {/* Quầng mắt bầu dục đen đặc trưng của Gấu trúc */}
            <ellipse
              cx="37.5"
              cy="43.5"
              rx="8.2"
              ry="9.5"
              transform="rotate(-14 37.5 43.5)"
              fill="#1E293B"
            />
            <ellipse
              cx="62.5"
              cy="43.5"
              rx="8.2"
              ry="9.5"
              transform="rotate(14 62.5 43.5)"
              fill="#1E293B"
            />

            {/* Đôi mắt biểu cảm + chớp mắt tự nhiên */}
            {isCheer ? (
              <g stroke="#FFFFFF" strokeWidth="2.6" strokeLinecap="round" fill="none">
                <path d="M33.8 44 Q38 39 42.2 44" />
                <path d="M57.8 44 Q62 39 66.2 44" />
              </g>
            ) : isThinking ? (
              <g className="panda-eyes-blink">
                <circle cx="39.5" cy="41.5" r="3.6" fill="#FFFFFF" />
                <circle cx="40.3" cy="40.9" r="1.9" fill="#0F172A" />
                <circle cx="41.1" cy="40" r="0.9" fill="#FFFFFF" />

                <circle cx="63.8" cy="41.5" r="3.6" fill="#FFFFFF" />
                <circle cx="64.6" cy="40.9" r="1.9" fill="#0F172A" />
                <circle cx="65.4" cy="40" r="0.9" fill="#FFFFFF" />
              </g>
            ) : (
              <g className="panda-eyes-blink">
                {/* Mắt trái lấp lánh */}
                <circle cx="38.2" cy="43" r="3.9" fill="#FFFFFF" />
                <circle cx="38.6" cy="43.2" r="2.2" fill="#0F172A" />
                <circle cx="39.8" cy="41.7" r="1.15" fill="#FFFFFF" />
                <circle cx="37.3" cy="44.5" r="0.65" fill="#FFFFFF" />

                {/* Mắt phải lấp lánh */}
                <circle cx="61.8" cy="43" r="3.9" fill="#FFFFFF" />
                <circle cx="61.4" cy="43.2" r="2.2" fill="#0F172A" />
                <circle cx="62.6" cy="41.7" r="1.15" fill="#FFFFFF" />
                <circle cx="60.1" cy="44.5" r="0.65" fill="#FFFFFF" />
              </g>
            )}

            {/* Má hồng phớt ấm áp */}
            <ellipse
              cx="29"
              cy="51.5"
              rx="4.3"
              ry="2.4"
              fill="#FB7185"
              fillOpacity={cheekOpacity}
            />
            <ellipse
              cx="71"
              cy="51.5"
              rx="4.3"
              ry="2.4"
              fill="#FB7185"
              fillOpacity={cheekOpacity}
            />

            {/* Mũi tam giác bo tròn nhỏ xinh */}
            <path
              d="M46.6 48.2 Q50 46.8 53.4 48.2 Q52.6 51.6 50 52.4 Q47.4 51.6 46.6 48.2 Z"
              fill="#1E293B"
            />
            <circle cx="49.2" cy="48.8" r="0.9" fill="#FFFFFF" fillOpacity="0.8" />

            {/* Miệng cười / biểu cảm theo mood */}
            {isCheer ? (
              <path
                d="M44.5 54 Q50 61.5 55.5 54 Z"
                fill="#FB7185"
                stroke="#1E293B"
                strokeWidth="2"
                strokeLinejoin="round"
              />
            ) : isThinking ? (
              <path
                d="M46.8 56.2 Q50.2 54.6 53.6 56.4"
                stroke="#1E293B"
                strokeWidth="2.1"
                strokeLinecap="round"
              />
            ) : isFocus ? (
              <path
                d="M46.5 55.2 Q50 57 53.5 55.2"
                stroke="#1E293B"
                strokeWidth="2.1"
                strokeLinecap="round"
              />
            ) : (
              <path
                d="M44.5 54.6 Q47.2 58 50 55 Q52.8 58 55.5 54.6"
                stroke="#1E293B"
                strokeWidth="2.1"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            )}

            {/* Kính phòng thí nghiệm viền Xanh Cobalt / trong suốt */}
            {isFocus ? (
              /* Đeo kính ngay trên mắt khi đang tập trung phòng Lab / lập trình */
              <g>
                <rect
                  x="27.5"
                  y="36"
                  width="19.5"
                  height="14"
                  rx="6.5"
                  fill="#38BDF8"
                  fillOpacity="0.22"
                  stroke="#2563EB"
                  strokeWidth="2.3"
                />
                <rect
                  x="53"
                  y="36"
                  width="19.5"
                  height="14"
                  rx="6.5"
                  fill="#38BDF8"
                  fillOpacity="0.22"
                  stroke="#2563EB"
                  strokeWidth="2.3"
                />
                <path d="M47 42.5 Q50 40.5 53 42.5" stroke="#2563EB" strokeWidth="2.3" strokeLinecap="round" />
                <line x1="23" y1="42" x2="27.5" y2="42" stroke="#1E293B" strokeWidth="2.2" strokeLinecap="round" />
                <line x1="72.5" y1="42" x2="77" y2="42" stroke="#1E293B" strokeWidth="2.2" strokeLinecap="round" />
                {/* Ánh kính sáng chéo tinh tế */}
                <line x1="31.5" y1="39.5" x2="35" y2="39.5" stroke="#FFFFFF" strokeWidth="1.7" strokeLinecap="round" />
                <line x1="57" y1="39.5" x2="60.5" y2="39.5" stroke="#FFFFFF" strokeWidth="1.7" strokeLinecap="round" />
              </g>
            ) : (
              /* Kính bảo hộ gác gọn trên trán ở các biểu cảm khác */
              <g>
                <path d="M24 27.5 Q50 21 76 27.5" stroke="#1E293B" strokeWidth="2.4" strokeLinecap="round" />
                <rect
                  x="31"
                  y="20"
                  width="16"
                  height="9.5"
                  rx="4.75"
                  fill="#38BDF8"
                  fillOpacity="0.52"
                  stroke="#2563EB"
                  strokeWidth="2.2"
                />
                <rect
                  x="53"
                  y="20"
                  width="16"
                  height="9.5"
                  rx="4.75"
                  fill="#38BDF8"
                  fillOpacity="0.52"
                  stroke="#2563EB"
                  strokeWidth="2.2"
                />
                <line x1="47" y1="24.8" x2="53" y2="24.8" stroke="#2563EB" strokeWidth="2.3" />
                <line x1="34.5" y1="23.2" x2="38.5" y2="23.2" stroke="#FFFFFF" strokeWidth="1.6" strokeLinecap="round" />
                <line x1="56.5" y1="23.2" x2="60.5" y2="23.2" stroke="#FFFFFF" strokeWidth="1.6" strokeLinecap="round" />
              </g>
            )}
          </g>
        </g>
      </svg>
    </span>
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
