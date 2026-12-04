import React, { useEffect, useRef, useState } from 'react';
import { Activity, Cpu, Orbit } from 'lucide-react';

const MODES = [
  {
    id: 'PROJECTILE',
    label: 'Quỹ đạo Vật lý',
    Icon: Orbit,
    formula: 'v0 = 35 m/s  •  α = 45°  •  H = 31.2 m  •  L = 125.0 m',
  },
  {
    id: 'WAVE',
    label: 'Sóng Hàm số',
    Icon: Activity,
    formula: 'y(x,t) = A·sin(kx − ωt)  •  f = 2.0 Hz  •  λ = 120 px',
  },
  {
    id: 'LOGIC',
    label: 'Cổng Logic',
    Icon: Cpu,
    formula: 'Half-Adder:  S = A ⊕ B   •   C_out = A · B',
  },
];

export default function LoginPreviewCanvas() {
  const canvasRef = useRef(null);
  const [mode, setMode] = useState('PROJECTILE');
  const modeRef = useRef(mode);

  useEffect(() => {
    modeRef.current = mode;
  }, [mode]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return undefined;
    const ctx = canvas.getContext('2d');
    let animId;
    let tick = 0;

    const render = () => {
      const W = canvas.width;
      const H = canvas.height;
      const currentMode = modeRef.current;

      ctx.clearRect(0, 0, W, H);
      ctx.fillStyle = '#071422';
      ctx.fillRect(0, 0, W, H);

      // Lưới tọa độ mảnh trong khung mô phỏng
      ctx.strokeStyle = 'rgba(148, 163, 184, 0.1)';
      ctx.lineWidth = 1;
      for (let x = 32; x < W; x += 32) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, H);
        ctx.stroke();
      }
      for (let y = 32; y < H; y += 32) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(W, y);
        ctx.stroke();
      }

      if (currentMode === 'PROJECTILE') {
        const v0 = 35;
        const g = 9.8;
        const rad = Math.PI / 4;
        const totalT = (2 * v0 * Math.sin(rad)) / g; // ~5.05s
        const maxRange = 125.0;
        const maxH = 31.25;
        const padX = 42;
        const baseY = H - 30;
        const scaleX = (W - 84) / maxRange;
        const scaleY = (H - 68) / maxH;

        // Trục mặt đất
        ctx.strokeStyle = '#38BDF8';
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.moveTo(padX, baseY);
        ctx.lineTo(W - 24, baseY);
        ctx.stroke();

        // Đường gióng độ cao cực đại H
        const peakX = padX + (maxRange / 2) * scaleX;
        const peakY = baseY - maxH * scaleY;
        ctx.save();
        ctx.setLineDash([4, 4]);
        ctx.strokeStyle = 'rgba(251, 191, 36, 0.55)';
        ctx.beginPath();
        ctx.moveTo(peakX, baseY);
        ctx.lineTo(peakX, peakY);
        ctx.stroke();
        ctx.restore();

        ctx.fillStyle = '#FBBF24';
        ctx.font = '11px ui-monospace, Consolas, monospace';
        ctx.fillText('H = 31.2 m', peakX + 6, peakY + 12);
        ctx.fillStyle = '#7DD3FC';
        ctx.fillText('L = 125.0 m', W - 96, baseY - 8);

        // Đường quỹ đạo Parabol
        ctx.strokeStyle = '#2DD4BF';
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        const steps = 72;
        for (let i = 0; i <= steps; i++) {
          const ti = (totalT * i) / steps;
          const x = v0 * Math.cos(rad) * ti;
          const y = v0 * Math.sin(rad) * ti - 0.5 * g * ti * ti;
          const px = padX + x * scaleX;
          const py = baseY - Math.max(0, y) * scaleY;
          if (i === 0) ctx.moveTo(px, py);
          else ctx.lineTo(px, py);
        }
        ctx.stroke();

        // Vật chuyển động 60 FPS kèm véc-tơ vận tốc tiếp tuyến
        const curT = (tick * 0.035) % (totalT + 0.5);
        const clamped = Math.min(curT, totalT);
        const bx = padX + v0 * Math.cos(rad) * clamped * scaleX;
        const by =
          baseY -
          Math.max(0, v0 * Math.sin(rad) * clamped - 0.5 * g * clamped * clamped) * scaleY;

        ctx.fillStyle = '#F59E0B';
        ctx.beginPath();
        ctx.arc(bx, by, 6.5, 0, Math.PI * 2);
        ctx.fill();
      } else if (currentMode === 'WAVE') {
        const midY = H / 2;
        ctx.strokeStyle = 'rgba(148, 163, 184, 0.35)';
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.moveTo(20, midY);
        ctx.lineTo(W - 20, midY);
        ctx.stroke();

        // Sóng chính y1
        ctx.strokeStyle = '#38BDF8';
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        for (let px = 20; px <= W - 20; px += 2) {
          const y = midY - Math.sin((px / 120) * Math.PI * 2 - tick * 0.06) * 52;
          if (px === 20) ctx.moveTo(px, y);
          else ctx.lineTo(px, y);
        }
        ctx.stroke();

        // Sóng giao thoa y2 nét mảnh
        ctx.strokeStyle = '#2DD4BF';
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        for (let px = 20; px <= W - 20; px += 2) {
          const y = midY - Math.cos((px / 80) * Math.PI * 2 + tick * 0.04) * 28;
          if (px === 20) ctx.moveTo(px, y);
          else ctx.lineTo(px, y);
        }
        ctx.stroke();

        const markerX = 140;
        const markerY = midY - Math.sin((markerX / 120) * Math.PI * 2 - tick * 0.06) * 52;
        ctx.fillStyle = '#FBBF24';
        ctx.beginPath();
        ctx.arc(markerX, markerY, 5.5, 0, Math.PI * 2);
        ctx.fill();
      } else {
        // Cổng Logic Half-Adder tự động duyệt 4 tổ hợp (0,0) -> (1,1)
        const stateIdx = Math.floor(tick / 55) % 4;
        const A = (stateIdx >> 1) & 1;
        const B = stateIdx & 1;
        const sumBit = A ^ B;
        const carryBit = A & B;

        ctx.font = 'bold 13px ui-monospace, Consolas, monospace';
        ctx.fillStyle = A ? '#4ADE80' : '#94A3B8';
        ctx.fillText(`A = ${A}`, 34, 72);
        ctx.fillStyle = B ? '#4ADE80' : '#94A3B8';
        ctx.fillText(`B = ${B}`, 34, 146);

        // Đường dây tín hiệu tới XOR và AND
        ctx.lineWidth = 2.8;
        ctx.strokeStyle = A ? '#22C55E' : '#334155';
        ctx.beginPath();
        ctx.moveTo(88, 68);
        ctx.lineTo(220, 68);
        ctx.moveTo(150, 68);
        ctx.lineTo(150, 128);
        ctx.lineTo(220, 128);
        ctx.stroke();

        ctx.strokeStyle = B ? '#22C55E' : '#334155';
        ctx.beginPath();
        ctx.moveTo(88, 142);
        ctx.lineTo(125, 142);
        ctx.lineTo(125, 88);
        ctx.lineTo(220, 88);
        ctx.moveTo(125, 142);
        ctx.lineTo(220, 148);
        ctx.stroke();

        // Khối XOR & AND
        ctx.fillStyle = '#0F2942';
        ctx.strokeStyle = '#38BDF8';
        ctx.lineWidth = 2;
        ctx.fillRect(220, 52, 92, 48);
        ctx.strokeRect(220, 52, 92, 48);
        ctx.fillRect(220, 116, 92, 48);
        ctx.strokeRect(220, 116, 92, 48);

        ctx.fillStyle = '#F1F5F9';
        ctx.textAlign = 'center';
        ctx.fillText('XOR', 266, 81);
        ctx.fillText('AND', 266, 145);

        // Ngõ ra S và C_out
        ctx.strokeStyle = sumBit ? '#FACC15' : '#334155';
        ctx.beginPath();
        ctx.moveTo(312, 76);
        ctx.lineTo(418, 76);
        ctx.stroke();

        ctx.strokeStyle = carryBit ? '#2DD4BF' : '#334155';
        ctx.beginPath();
        ctx.moveTo(312, 140);
        ctx.lineTo(418, 140);
        ctx.stroke();

        ctx.beginPath();
        ctx.arc(436, 76, 15, 0, Math.PI * 2);
        ctx.fillStyle = sumBit ? '#FACC15' : '#1E293B';
        ctx.fill();
        ctx.strokeStyle = '#CBD5E1';
        ctx.stroke();

        ctx.beginPath();
        ctx.arc(436, 140, 15, 0, Math.PI * 2);
        ctx.fillStyle = carryBit ? '#2DD4BF' : '#1E293B';
        ctx.fill();
        ctx.stroke();

        ctx.textAlign = 'left';
        ctx.fillStyle = '#F1F5F9';
        ctx.fillText(`S = ${sumBit}`, 462, 81);
        ctx.fillText(`C = ${carryBit}`, 462, 145);
      }

      tick += 1;
      animId = window.requestAnimationFrame(render);
    };

    animId = window.requestAnimationFrame(render);
    return () => window.cancelAnimationFrame(animId);
  }, []);

  const activeMeta = MODES.find((m) => m.id === mode) || MODES[0];

  return (
    <div className="rounded-lg border border-white/15 bg-[#081523] overflow-hidden">
      <div className="px-3.5 py-2 border-b border-white/10 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1.5">
          {MODES.map((m) => {
            const IconComp = m.Icon;
            const active = mode === m.id;
            return (
              <button
                type="button"
                key={m.id}
                onClick={() => setMode(m.id)}
                className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[11.5px] font-semibold transition duration-150 ${
                  active
                    ? 'bg-[#0D7A6F] text-white'
                    : 'text-slate-300 hover:bg-white/10 hover:text-white'
                }`}
              >
                <IconComp size={13} strokeWidth={1.75} />
                <span>{m.label}</span>
              </button>
            );
          })}
        </div>
        <span className="text-[11px] font-mono text-teal-300 tabular-nums truncate">
          {activeMeta.formula}
        </span>
      </div>

      <canvas ref={canvasRef} width={560} height={196} className="w-full h-[186px] block" />
    </div>
  );
}
