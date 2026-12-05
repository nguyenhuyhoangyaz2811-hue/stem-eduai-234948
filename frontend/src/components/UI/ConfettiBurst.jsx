import React, { useCallback, useEffect, useRef } from 'react';

const CONFETTI_COLORS = ['#2563EB', '#F97316', '#10B981', '#F59E0B', '#E11D48'];
const BURST_DURATION_MS = 1800;

/**
 * Pháo giấy hình học siêu nhẹ vẽ bằng Canvas 2D thuần (0 thư viện ngoài).
 * Tự dọn sạch sau 1.8s, tôn trọng prefers-reduced-motion và ẩn hoàn toàn khi in A4.
 * Kích hoạt qua prop triggerKey hoặc sự kiện toàn cục: window.dispatchEvent(new CustomEvent('stem:celebrate'))
 */
export default function ConfettiBurst({ triggerKey = 0 }) {
  const canvasRef = useRef(null);
  const rafRef = useRef(0);

  const launch = useCallback(() => {
    if (typeof window === 'undefined') return;
    if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) return;

    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    if (rafRef.current) {
      cancelAnimationFrame(rafRef.current);
      rafRef.current = 0;
    }

    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const width = window.innerWidth;
    const height = window.innerHeight;
    canvas.width = Math.floor(width * dpr);
    canvas.height = Math.floor(height * dpr);
    canvas.style.width = `${width}px`;
    canvas.style.height = `${height}px`;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const origins = [
      { x: width * 0.28, y: height * 0.22 },
      { x: width * 0.5, y: height * 0.16 },
      { x: width * 0.72, y: height * 0.22 },
    ];

    const shapes = ['rect', 'circle', 'triangle'];
    const particles = Array.from({ length: 64 }, (_, i) => {
      const origin = origins[i % origins.length];
      const angle = -Math.PI / 2 + (Math.random() - 0.5) * 1.9;
      const speed = 4.2 + Math.random() * 6.4;
      return {
        x: origin.x + (Math.random() - 0.5) * 32,
        y: origin.y + (Math.random() - 0.5) * 18,
        vx: Math.cos(angle) * speed,
        vy: Math.sin(angle) * speed - 1.5,
        size: 6 + Math.random() * 6,
        color: CONFETTI_COLORS[i % CONFETTI_COLORS.length],
        shape: shapes[i % shapes.length],
        rot: Math.random() * Math.PI * 2,
        vrot: (Math.random() - 0.5) * 0.22,
      };
    });

    const startTime = performance.now();

    const frame = (now) => {
      const elapsed = now - startTime;
      const progress = elapsed / BURST_DURATION_MS;
      ctx.clearRect(0, 0, width, height);

      if (progress >= 1) {
        rafRef.current = 0;
        return;
      }

      const alpha = progress > 0.72 ? Math.max(0, 1 - (progress - 0.72) / 0.28) : 1;
      ctx.globalAlpha = alpha;

      for (let i = 0; i < particles.length; i += 1) {
        const p = particles[i];
        p.x += p.vx;
        p.y += p.vy;
        p.vy += 0.22;
        p.vx *= 0.985;
        p.rot += p.vrot;

        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.rot);
        ctx.fillStyle = p.color;

        if (p.shape === 'circle') {
          ctx.beginPath();
          ctx.arc(0, 0, p.size * 0.48, 0, Math.PI * 2);
          ctx.fill();
        } else if (p.shape === 'triangle') {
          const r = p.size * 0.62;
          ctx.beginPath();
          ctx.moveTo(0, -r);
          ctx.lineTo(r * 0.88, r * 0.75);
          ctx.lineTo(-r * 0.88, r * 0.75);
          ctx.closePath();
          ctx.fill();
        } else {
          ctx.fillRect(-p.size * 0.55, -p.size * 0.34, p.size * 1.1, p.size * 0.68);
        }
        ctx.restore();
      }

      ctx.globalAlpha = 1;
      rafRef.current = requestAnimationFrame(frame);
    };

    rafRef.current = requestAnimationFrame(frame);
  }, []);

  useEffect(() => {
    if (triggerKey > 0) {
      launch();
    }
  }, [triggerKey, launch]);

  useEffect(() => {
    const onCelebrate = () => launch();
    window.addEventListener('stem:celebrate', onCelebrate);
    return () => {
      window.removeEventListener('stem:celebrate', onCelebrate);
      if (rafRef.current) {
        cancelAnimationFrame(rafRef.current);
        rafRef.current = 0;
      }
    };
  }, [launch]);

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className="no-print mascot-no-print fixed inset-0 pointer-events-none z-[80]"
    />
  );
}
