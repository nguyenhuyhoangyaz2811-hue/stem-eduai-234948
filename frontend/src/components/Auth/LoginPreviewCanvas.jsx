import React, { useEffect, useRef, useState } from 'react';
import { useTheme } from '../../context/ThemeContext';

const PREVIEW_MODES = [
  { id: 'kepler', label: 'Quỹ đạo Kepler' },
  { id: 'projectile', label: 'Ném xiên 2D' },
  { id: 'robot', label: 'Cánh tay Robot' },
  { id: 'wave', label: 'Sóng Lượng giác' },
];

export default function LoginPreviewCanvas() {
  const { isDark } = useTheme();
  const canvasRef = useRef(null);
  const [mode, setMode] = useState('kepler');
  const modeRef = useRef(mode);
  const darkRef = useRef(isDark);

  modeRef.current = mode;
  darkRef.current = isDark;

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return undefined;
    const ctx = canvas.getContext('2d');
    if (!ctx) return undefined;

    const W = 540;
    const H = 220;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = W * dpr;
    canvas.height = H * dpr;

    let rafId = 0;
    let t = 0;
    let last = performance.now();

    const drawFrame = (now) => {
      const dt = Math.min(0.05, (now - last) / 1000);
      last = now;
      t += dt;

      const dark = darkRef.current;
      const curMode = modeRef.current;

      const bg = dark ? '#181B22' : '#FFFFFF';
      const grid = dark ? '#252A36' : '#ECEAE3';
      const axis = dark ? '#71717A' : '#A1A1AA';
      const primary = dark ? '#60A5FA' : '#1D4ED8';
      const accent = dark ? '#FB923C' : '#EA580C';
      const success = dark ? '#34D399' : '#059669';
      const text = dark ? '#F4F4F5' : '#18181B';
      const muted = dark ? '#A1A1AA' : '#71717A';

      ctx.save();
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, W, H);

      // Lưới kỹ thuật mảnh
      ctx.strokeStyle = grid;
      ctx.lineWidth = 1;
      for (let x = 28; x < W; x += 36) {
        ctx.beginPath();
        ctx.moveTo(x, 12);
        ctx.lineTo(x, H - 12);
        ctx.stroke();
      }
      for (let y = 20; y < H; y += 36) {
        ctx.beginPath();
        ctx.moveTo(12, y);
        ctx.lineTo(W - 12, y);
        ctx.stroke();
      }

      if (curMode === 'kepler') {
        const cx = W * 0.48;
        const cy = H * 0.54;
        const rx = 165;
        const ry = 76;
        const e = 0.52;
        const sunX = cx + rx * e;

        ctx.strokeStyle = axis;
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
        ctx.stroke();

        // Giải góc lệch tâm đơn giản cho tốc độ cận nhật nhanh hơn
        const M = (t * 0.9) % (Math.PI * 2);
        let E = M;
        for (let i = 0; i < 4; i += 1) {
          E -= (E - e * Math.sin(E) - M) / (1 - e * Math.cos(E));
        }
        const px = cx + rx * Math.cos(E);
        const py = cy - ry * Math.sin(E);

        ctx.setLineDash([4, 4]);
        ctx.strokeStyle = accent;
        ctx.beginPath();
        ctx.moveTo(sunX, cy);
        ctx.lineTo(px, py);
        ctx.stroke();
        ctx.setLineDash([]);

        ctx.fillStyle = '#F59E0B';
        ctx.beginPath();
        ctx.arc(sunX, cy, 12, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = primary;
        ctx.beginPath();
        ctx.arc(px, py, 7, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = text;
        ctx.font = 'bold 11.5px "Be Vietnam Pro", sans-serif';
        ctx.fillText('Thiên văn học · Quỹ đạo Elip & Định luật II Kepler', 18, 24);
        ctx.fillStyle = muted;
        ctx.font = '11px "JetBrains Mono", monospace';
        ctx.fillText('T² = a³ · Cận nhật chuyển động nhanh nhất', 18, H - 14);
      } else if (curMode === 'projectile') {
        const baseY = H - 30;
        const startX = 42;
        const span = W - 96;

        ctx.strokeStyle = axis;
        ctx.lineWidth = 1.4;
        ctx.beginPath();
        ctx.moveTo(startX, 26);
        ctx.lineTo(startX, baseY);
        ctx.lineTo(W - 28, baseY);
        ctx.stroke();

        ctx.strokeStyle = primary;
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        for (let i = 0; i <= 60; i += 1) {
          const u = i / 60;
          const x = startX + u * span;
          const y = baseY - 4 * u * (1 - u) * 130;
          if (i === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();

        const uCur = (t * 0.42) % 1;
        const bx = startX + uCur * span;
        const by = baseY - 4 * uCur * (1 - uCur) * 130;
        ctx.fillStyle = accent;
        ctx.beginPath();
        ctx.arc(bx, by, 6.5, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = text;
        ctx.font = 'bold 11.5px "Be Vietnam Pro", sans-serif';
        ctx.fillText('Vật lý · Chuyển động Ném xiên 2D (α = 45°)', 56, 24);
      } else if (curMode === 'robot') {
        const ox = W * 0.46;
        const oy = H - 42;
        const l1 = 84;
        const l2 = 68;
        const th1 = 0.55 + Math.sin(t * 1.1) * 0.45;
        const th2 = 0.75 + Math.cos(t * 1.4) * 0.55;
        const x1 = ox + l1 * Math.cos(th1);
        const y1 = oy - l1 * Math.sin(th1);
        const x2 = x1 + l2 * Math.cos(th1 + th2);
        const y2 = y1 - l2 * Math.sin(th1 + th2);

        ctx.setLineDash([4, 4]);
        ctx.strokeStyle = primary;
        ctx.globalAlpha = 0.35;
        ctx.beginPath();
        ctx.arc(ox, oy, l1 + l2, Math.PI, 0);
        ctx.stroke();
        ctx.globalAlpha = 1;
        ctx.setLineDash([]);

        ctx.lineCap = 'round';
        ctx.strokeStyle = primary;
        ctx.lineWidth = 8;
        ctx.beginPath();
        ctx.moveTo(ox, oy);
        ctx.lineTo(x1, y1);
        ctx.stroke();

        ctx.strokeStyle = accent;
        ctx.lineWidth = 6.5;
        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
        ctx.stroke();

        [
          [ox, oy],
          [x1, y1],
          [x2, y2],
        ].forEach(([px, py], i) => {
          ctx.fillStyle = i === 2 ? success : bg;
          ctx.strokeStyle = text;
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.arc(px, py, i === 2 ? 5.5 : 6, 0, Math.PI * 2);
          ctx.fill();
          ctx.stroke();
        });

        ctx.fillStyle = text;
        ctx.font = 'bold 11.5px "Be Vietnam Pro", sans-serif';
        ctx.fillText('Cơ khí & Robotics · Cánh tay Robot 2 Bậc tự do (IK)', 18, 24);
      } else {
        const cx = 110;
        const cy = H * 0.56;
        const r = 58;
        const ang = (t * 1.35) % (Math.PI * 2);

        ctx.strokeStyle = axis;
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.arc(cx, cy, r, 0, Math.PI * 2);
        ctx.stroke();

        const px = cx + Math.cos(ang) * r;
        const py = cy - Math.sin(ang) * r;
        ctx.strokeStyle = primary;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.lineTo(px, py);
        ctx.stroke();

        const wx = 215;
        const ww = W - wx - 24;
        ctx.strokeStyle = success;
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        for (let i = 0; i <= 90; i += 1) {
          const u = i / 90;
          const x = wx + u * ww;
          const y = cy - Math.sin(u * Math.PI * 2) * r;
          if (i === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();

        const waveX = wx + (ang / (Math.PI * 2)) * ww;
        ctx.setLineDash([3, 3]);
        ctx.strokeStyle = accent;
        ctx.beginPath();
        ctx.moveTo(px, py);
        ctx.lineTo(waveX, py);
        ctx.stroke();
        ctx.setLineDash([]);

        ctx.fillStyle = accent;
        ctx.beginPath();
        ctx.arc(px, py, 5, 0, Math.PI * 2);
        ctx.arc(waveX, py, 5, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = text;
        ctx.font = 'bold 11.5px "Be Vietnam Pro", sans-serif';
        ctx.fillText('Toán học · Vòng tròn Lượng giác & Sóng Hình Sin', 18, 24);
      }

      ctx.restore();
      rafId = window.requestAnimationFrame(drawFrame);
    };

    rafId = window.requestAnimationFrame(drawFrame);
    return () => window.cancelAnimationFrame(rafId);
  }, []);

  return (
    <div className="bg-surface border border-borderline rounded-[10px] overflow-hidden shadow-sm">
      <div className="px-3.5 py-2 border-b border-bordersubtle flex flex-wrap items-center justify-between gap-2 bg-subtle/40">
        <span className="text-[11px] font-mono font-semibold text-ink-muted uppercase tracking-wide">
          Trình diễn trực tiếp 60 FPS
        </span>
        <div className="flex flex-wrap items-center gap-1">
          {PREVIEW_MODES.map((m) => (
            <button
              key={m.id}
              type="button"
              onClick={() => setMode(m.id)}
              className={`px-2 py-0.5 rounded-md text-[11px] font-semibold transition duration-150 ${
                mode === m.id
                  ? 'bg-primary-solid text-white'
                  : 'text-ink-secondary hover:bg-subtle hover:text-ink'
              }`}
            >
              {m.label}
            </button>
          ))}
        </div>
      </div>
      <canvas
        ref={canvasRef}
        style={{ aspectRatio: '540 / 220' }}
        className="w-full block"
      />
    </div>
  );
}
