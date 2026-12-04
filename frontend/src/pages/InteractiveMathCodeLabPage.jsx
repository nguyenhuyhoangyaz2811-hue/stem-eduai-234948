import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  Code2,
  FunctionSquare,
  Monitor,
  Pause,
  Play,
  RotateCcw,
  SkipBack,
  SkipForward,
  ZoomIn,
  ZoomOut,
} from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import { getCanvasTheme } from '../components/Simulations/simulationRegistry';
import { useTheme } from '../context/ThemeContext';
import { ALGORITHM_PRESETS, runAlgorithmTrace } from '../utils/algorithmStepper';
import {
  compileMathExpression,
  numericalDerivative,
  riemannIntegral,
} from '../utils/safeMathEval';

const GRAPH_W = 780;
const GRAPH_H = 440;

const CURVE_COLORS = ['#1D4ED8', '#EA580C', '#059669'];

const QUICK_FORMULAS = [
  { label: 'a·sin(b·x)', expr: 'a*sin(b*x)' },
  { label: 'Parabol ax²+bx-2', expr: 'a*x^2 + b*x - 2' },
  { label: 'Hyperbol 1/x', expr: 'a/x' },
  { label: 'tan(x)', expr: 'tan(x)' },
  { label: 'Tắt dần e^(-0.2x)cos(bx)', expr: 'a*exp(-0.2*abs(x))*cos(b*x)' },
  { label: 'Hàm mũ ln(x+4)', expr: 'ln(x+4)' },
];

export default function InteractiveMathCodeLabPage() {
  const { isDark } = useTheme();
  const [activeTab, setActiveTab] = useState('graph');
  const [presenterMode, setPresenterMode] = useState(false);

  // ================= TAB 1: XƯỞNG ĐỒ THỊ GIẢI TÍCH (SAFE SHUNTING-YARD) =================
  const [curves, setCurves] = useState([
    { id: 'f', name: 'f(x)', expr: 'a*sin(b*x)', visible: true, color: CURVE_COLORS[0] },
    { id: 'g', name: 'g(x)', expr: '0.25*x^2 - 1.5', visible: true, color: CURVE_COLORS[1] },
    { id: 'h', name: 'h(x)', expr: '1/x', visible: false, color: CURVE_COLORS[2] },
  ]);
  const [paramA, setParamA] = useState(2.0);
  const [paramB, setParamB] = useState(1.0);
  const [view, setView] = useState({ cx: 0, cy: 0, scale: 48 });
  const [hoverPoint, setHoverPoint] = useState(null);

  // Tùy chọn Đạo hàm tiếp tuyến & Tích phân Riemann trên f(x)
  const [showTangent, setShowTangent] = useState(true);
  const [tangentX, setTangentX] = useState(1.0);
  const [showIntegral, setShowIntegral] = useState(false);
  const [intX1, setIntX1] = useState(0.0);
  const [intX2, setIntX2] = useState(3.1);
  const [intSteps, setIntSteps] = useState(16);

  const canvasRef = useRef(null);
  const panRef = useRef({ active: false, startX: 0, startY: 0, origCx: 0, origCy: 0 });

  const compiledCurves = useMemo(() => {
    return curves.map((c) => {
      if (!c.expr.trim()) return { ...c, compiled: null, error: '' };
      try {
        const compiled = compileMathExpression(c.expr, {
          angleMode: 'rad',
          allowedVars: ['x', 'a', 'b'],
        });
        return { ...c, compiled, error: '' };
      } catch (err) {
        return { ...c, compiled: null, error: err.message };
      }
    });
  }, [curves]);

  const primaryCompiled = compiledCurves[0]?.compiled || null;

  const calculusReadout = useMemo(() => {
    const vars = { a: paramA, b: paramB };
    const fx0 = primaryCompiled ? primaryCompiled.compute({ ...vars, x: tangentX }) : Number.NaN;
    const slope = primaryCompiled ? numericalDerivative(primaryCompiled, tangentX, vars) : Number.NaN;
    const riemann =
      showIntegral && primaryCompiled
        ? riemannIntegral(primaryCompiled, Math.min(intX1, intX2), Math.max(intX1, intX2), intSteps, vars)
        : { area: 0, rects: [] };
    return { fx0, slope, riemann };
  }, [primaryCompiled, paramA, paramB, tangentX, showIntegral, intX1, intX2, intSteps]);

  // Vẽ đồ thị toán học HiDPI sắc nét
  useEffect(() => {
    if (activeTab !== 'graph' || !canvasRef.current) return;
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = GRAPH_W * dpr;
    canvas.height = GRAPH_H * dpr;

    const theme = getCanvasTheme(isDark);
    const toSx = (x) => GRAPH_W / 2 + (x - view.cx) * view.scale;
    const toSy = (y) => GRAPH_H / 2 - (y - view.cy) * view.scale;
    const toWx = (sx) => view.cx + (sx - GRAPH_W / 2) / view.scale;

    ctx.save();
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = theme.bg;
    ctx.fillRect(0, 0, GRAPH_W, GRAPH_H);

    // Lưới tọa độ tự động điều chỉnh bước chia
    const step = view.scale >= 75 ? 0.5 : view.scale >= 28 ? 1 : 2;
    const minX = Math.floor(toWx(0) / step) * step;
    const maxX = Math.ceil(toWx(GRAPH_W) / step) * step;
    const minY = Math.floor((view.cy - GRAPH_H / (2 * view.scale)) / step) * step;
    const maxY = Math.ceil((view.cy + GRAPH_H / (2 * view.scale)) / step) * step;

    ctx.strokeStyle = theme.grid;
    ctx.lineWidth = 1;
    for (let x = minX; x <= maxX; x += step) {
      const sx = toSx(x);
      ctx.beginPath();
      ctx.moveTo(sx, 0);
      ctx.lineTo(sx, GRAPH_H);
      ctx.stroke();
    }
    for (let y = minY; y <= maxY; y += step) {
      const sy = toSy(y);
      ctx.beginPath();
      ctx.moveTo(0, sy);
      ctx.lineTo(GRAPH_W, sy);
      ctx.stroke();
    }

    // Trục Ox & Oy
    const ox = toSy(0);
    const oy = toSx(0);
    ctx.strokeStyle = theme.axis;
    ctx.lineWidth = 1.6;
    if (ox >= 0 && ox <= GRAPH_H) {
      ctx.beginPath();
      ctx.moveTo(0, ox);
      ctx.lineTo(GRAPH_W, ox);
      ctx.stroke();
    }
    if (oy >= 0 && oy <= GRAPH_W) {
      ctx.beginPath();
      ctx.moveTo(oy, 0);
      ctx.lineTo(oy, GRAPH_H);
      ctx.stroke();
    }

    // Nhãn chia trục số
    ctx.fillStyle = theme.muted;
    ctx.font = presenterMode ? '12px monospace' : '10.5px monospace';
    ctx.textAlign = 'center';
    for (let x = minX; x <= maxX; x += step) {
      if (Math.abs(x) < 1e-6) continue;
      const sx = toSx(x);
      const labelY = Math.max(14, Math.min(GRAPH_H - 6, ox + 14));
      ctx.fillText(String(Number(x.toFixed(1))), sx, labelY);
    }
    ctx.textAlign = 'right';
    for (let y = minY; y <= maxY; y += step) {
      if (Math.abs(y) < 1e-6) continue;
      const sy = toSy(y);
      const labelX = Math.max(26, Math.min(GRAPH_W - 6, oy - 6));
      ctx.fillText(String(Number(y.toFixed(1))), labelX, sy + 4);
    }

    // Hình chữ nhật Tổng Riemann dưới f(x)
    if (showIntegral && calculusReadout.riemann.rects.length > 0) {
      ctx.fillStyle = 'rgba(29, 78, 216, 0.16)';
      ctx.strokeStyle = 'rgba(29, 78, 216, 0.5)';
      ctx.lineWidth = 1;
      for (const r of calculusReadout.riemann.rects) {
        const sx = toSx(r.x);
        const sw = r.width * view.scale;
        const syTop = toSy(Math.max(0, r.height));
        const syBot = toSy(Math.min(0, r.height));
        ctx.fillRect(sx, syTop, sw, Math.max(1, syBot - syTop));
        ctx.strokeRect(sx, syTop, sw, Math.max(1, syBot - syTop));
      }
    }

    // Vẽ tối đa 3 đường cong hàm số — tự ngắt nét tại tiệm cận / điểm gián đoạn
    const vars = { a: paramA, b: paramB };
    const samples = 640;
    compiledCurves.forEach((curve) => {
      if (!curve.visible || !curve.compiled) return;
      ctx.strokeStyle = curve.color;
      ctx.lineWidth = presenterMode ? 3.2 : 2.4;
      ctx.beginPath();
      let drawing = false;
      let prevSy = null;

      for (let i = 0; i <= samples; i += 1) {
        const sx = (i / samples) * GRAPH_W;
        const wx = toWx(sx);
        const wy = curve.compiled.compute({ ...vars, x: wx });
        if (!Number.isFinite(wy) || Math.abs(wy) > 1e4) {
          drawing = false;
          prevSy = null;
          continue;
        }
        const sy = toSy(wy);
        // Ngắt nét nếu nhảy tiệm cận đứng (1/x, tan(x))
        if (prevSy !== null && Math.abs(sy - prevSy) > GRAPH_H * 0.65) {
          drawing = false;
        }
        if (sy < -GRAPH_H || sy > GRAPH_H * 2) {
          drawing = false;
          prevSy = null;
          continue;
        }
        if (!drawing) {
          ctx.moveTo(sx, sy);
          drawing = true;
        } else {
          ctx.lineTo(sx, sy);
        }
        prevSy = sy;
      }
      ctx.stroke();
    });

    // Vẽ đường tiếp tuyến tại x0 trên f(x)
    if (
      showTangent &&
      Number.isFinite(calculusReadout.fx0) &&
      Number.isFinite(calculusReadout.slope)
    ) {
      const span = 2.6;
      const xL = tangentX - span;
      const yL = calculusReadout.fx0 + calculusReadout.slope * -span;
      const xR = tangentX + span;
      const yR = calculusReadout.fx0 + calculusReadout.slope * span;

      ctx.strokeStyle = '#DC2626';
      ctx.lineWidth = 2;
      ctx.setLineDash([6, 4]);
      ctx.beginPath();
      ctx.moveTo(toSx(xL), toSy(yL));
      ctx.lineTo(toSx(xR), toSy(yR));
      ctx.stroke();
      ctx.setLineDash([]);

      const px = toSx(tangentX);
      const py = toSy(calculusReadout.fx0);
      ctx.fillStyle = '#DC2626';
      ctx.beginPath();
      ctx.arc(px, py, 5.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = theme.text;
      ctx.font = 'bold 11.5px monospace';
      ctx.textAlign = 'left';
      ctx.fillText(
        `x₀=${tangentX.toFixed(1)}, f'=${calculusReadout.slope.toFixed(2)}`,
        px + 10,
        py - 8
      );
    }

    // Điểm dò tọa độ khi di chuột
    if (hoverPoint && Number.isFinite(hoverPoint.y)) {
      const hx = toSx(hoverPoint.x);
      const hy = toSy(hoverPoint.y);
      ctx.strokeStyle = theme.muted;
      ctx.lineWidth = 1;
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.moveTo(hx, 0);
      ctx.lineTo(hx, GRAPH_H);
      ctx.stroke();
      ctx.setLineDash([]);

      ctx.fillStyle = '#1D4ED8';
      ctx.beginPath();
      ctx.arc(hx, hy, 4.5, 0, Math.PI * 2);
      ctx.fill();
    }

    ctx.restore();
  }, [
    activeTab,
    isDark,
    view,
    compiledCurves,
    paramA,
    paramB,
    showTangent,
    tangentX,
    showIntegral,
    calculusReadout,
    hoverPoint,
    presenterMode,
  ]);

  const handleGraphPointerDown = (e) => {
    panRef.current = {
      active: true,
      startX: e.clientX,
      startY: e.clientY,
      origCx: view.cx,
      origCy: view.cy,
    };
  };

  const handleGraphPointerMove = (e) => {
    const rect = canvasRef.current?.getBoundingClientRect();
    if (!rect) return;
    if (panRef.current.active) {
      const dxPx = ((e.clientX - panRef.current.startX) / rect.width) * GRAPH_W;
      const dyPx = ((e.clientY - panRef.current.startY) / rect.height) * GRAPH_H;
      setView((prev) => ({
        ...prev,
        cx: panRef.current.origCx - dxPx / prev.scale,
        cy: panRef.current.origCy + dyPx / prev.scale,
      }));
      return;
    }

    const sx = ((e.clientX - rect.left) / rect.width) * GRAPH_W;
    const wx = view.cx + (sx - GRAPH_W / 2) / view.scale;
    const wy = primaryCompiled ? primaryCompiled.compute({ x: wx, a: paramA, b: paramB }) : Number.NaN;
    setHoverPoint({ x: wx, y: wy });
  };

  const handleGraphPointerUp = () => {
    panRef.current.active = false;
  };

  const handleGraphWheel = (e) => {
    e.preventDefault();
    const factor = e.deltaY < 0 ? 1.15 : 0.87;
    setView((prev) => ({
      ...prev,
      scale: Math.max(16, Math.min(180, prev.scale * factor)),
    }));
  };

  // ================= TAB 2: TRÌNH CHẠY TỪNG BƯỚC THUẬT TOÁN (SAFE STEPPER) =================
  const [algoId, setAlgoId] = useState('binary_search');
  const [algoInputs, setAlgoInputs] = useState(ALGORITHM_PRESETS[0].defaultInputs);
  const [stepIdx, setStepIdx] = useState(0);
  const [autoRunning, setAutoRunning] = useState(false);

  const trace = useMemo(() => runAlgorithmTrace(algoId, algoInputs), [algoId, algoInputs]);
  const safeStepIdx = Math.min(stepIdx, Math.max(0, trace.steps.length - 1));
  const currentStep = trace.steps[safeStepIdx] || trace.steps[0];

  useEffect(() => {
    if (!autoRunning) return undefined;
    const timer = window.setInterval(() => {
      setStepIdx((prev) => {
        if (prev >= trace.steps.length - 1) {
          setAutoRunning(false);
          return prev;
        }
        return prev + 1;
      });
    }, 750);
    return () => window.clearInterval(timer);
  }, [autoRunning, trace.steps.length]);

  const selectAlgorithm = (id) => {
    const preset = ALGORITHM_PRESETS.find((p) => p.id === id) || ALGORITHM_PRESETS[0];
    setAlgoId(preset.id);
    setAlgoInputs({ ...preset.defaultInputs });
    setStepIdx(0);
    setAutoRunning(false);
  };

  return (
    <AppShell
      title="Xưởng Đồ thị Giải tích & Bước Thuật toán"
      presenterMode={presenterMode}
      actions={
        <button
          type="button"
          onClick={() => setPresenterMode((v) => !v)}
          className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] border text-[12.5px] font-semibold transition duration-150 ${
            presenterMode
              ? 'bg-primary-solid text-white border-transparent'
              : 'bg-surface border-borderline text-ink-secondary hover:text-ink hover:bg-subtle'
          }`}
        >
          <Monitor size={14.5} strokeWidth={1.75} />
          <span>{presenterMode ? 'Thoát Trình chiếu' : 'Trình chiếu lớp học'}</span>
        </button>
      }
    >
      <div className="space-y-5">
        {/* Chuyển giữa 2 Xưởng */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-borderline pb-3">
          <div role="tablist" className="inline-flex items-center p-1 rounded-[10px] bg-subtle border border-borderline">
            <button
              type="button"
              role="tab"
              aria-selected={activeTab === 'graph'}
              onClick={() => setActiveTab('graph')}
              className={`inline-flex items-center gap-2 px-4 py-1.5 rounded-lg text-[13px] font-semibold transition duration-150 ${
                activeTab === 'graph' ? 'bg-surface text-ink shadow-sm' : 'text-ink-secondary hover:text-ink'
              }`}
            >
              <FunctionSquare size={15} strokeWidth={1.75} />
              <span>Xưởng Đồ thị & Giải tích</span>
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={activeTab === 'algo'}
              onClick={() => setActiveTab('algo')}
              className={`inline-flex items-center gap-2 px-4 py-1.5 rounded-lg text-[13px] font-semibold transition duration-150 ${
                activeTab === 'algo' ? 'bg-surface text-ink shadow-sm' : 'text-ink-secondary hover:text-ink'
              }`}
            >
              <Code2 size={15} strokeWidth={1.75} />
              <span>Bước Thuật toán & Call Stack</span>
            </button>
          </div>

          <p className="text-[12px] text-ink-muted">
            Bộ phân tích Shunting-yard & Stepper thuần JavaScript — an toàn tuyệt đối.
          </p>
        </div>

        {/* ==================== TAB 1: XƯỞNG ĐỒ THỊ GIẢI TÍCH ==================== */}
        {activeTab === 'graph' && (
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
            <div className="xl:col-span-8 space-y-3">
              <div className="card-paper overflow-hidden">
                <canvas
                  ref={canvasRef}
                  onPointerDown={handleGraphPointerDown}
                  onPointerMove={handleGraphPointerMove}
                  onPointerUp={handleGraphPointerUp}
                  onPointerLeave={() => {
                    handleGraphPointerUp();
                    setHoverPoint(null);
                  }}
                  onWheel={handleGraphWheel}
                  style={{ aspectRatio: `${GRAPH_W} / ${GRAPH_H}`, touchAction: 'none' }}
                  className="w-full block cursor-grab active:cursor-grabbing"
                />

                <div className="px-4 py-2.5 border-t border-borderline bg-surface flex flex-wrap items-center justify-between gap-2 text-[12px]">
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => setView((v) => ({ ...v, scale: Math.min(180, v.scale * 1.25) }))}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-borderline bg-subtle hover:bg-surface text-ink"
                    >
                      <ZoomIn size={14} /> Phóng to
                    </button>
                    <button
                      type="button"
                      onClick={() => setView((v) => ({ ...v, scale: Math.max(16, v.scale * 0.8) }))}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-borderline bg-subtle hover:bg-surface text-ink"
                    >
                      <ZoomOut size={14} /> Thu nhỏ
                    </button>
                    <button
                      type="button"
                      onClick={() => setView({ cx: 0, cy: 0, scale: 48 })}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-borderline bg-subtle hover:bg-surface text-ink-secondary"
                    >
                      <RotateCcw size={13.5} /> Tâm (0; 0)
                    </button>
                  </div>

                  <div className="font-mono text-ink-secondary tabular-nums">
                    {hoverPoint && Number.isFinite(hoverPoint.y)
                      ? `Dò f(${hoverPoint.x.toFixed(2)}) = ${hoverPoint.y.toFixed(3)}`
                      : 'Kéo chuột để di chuyển mặt phẳng, cuộn chuột để phóng to/thu nhỏ'}
                  </div>
                </div>
              </div>

              {/* Thanh số đo giải tích thời gian thực */}
              <div className="card-paper grid grid-cols-1 sm:grid-cols-3 divide-y sm:divide-y-0 sm:divide-x divide-borderline tabular-nums">
                <div className="px-4 py-3">
                  <p className="text-[11px] text-ink-muted">Giá trị tại x₀ = {tangentX.toFixed(1)}</p>
                  <p className={`font-mono font-bold text-ink ${presenterMode ? 'text-[18px]' : 'text-[15px]'}`}>
                    f(x₀) = {Number.isFinite(calculusReadout.fx0) ? calculusReadout.fx0.toFixed(3) : 'Không xác định'}
                  </p>
                </div>
                <div className="px-4 py-3">
                  <p className="text-[11px] text-ink-muted">Đạo hàm số (Hệ số góc tiếp tuyến)</p>
                  <p className={`font-mono font-bold text-danger ${presenterMode ? 'text-[18px]' : 'text-[15px]'}`}>
                    f&apos;(x₀) = {Number.isFinite(calculusReadout.slope) ? calculusReadout.slope.toFixed(3) : '—'}
                  </p>
                </div>
                <div className="px-4 py-3">
                  <p className="text-[11px] text-ink-muted">
                    Tổng Riemann ∫[{Math.min(intX1, intX2).toFixed(1)}; {Math.max(intX1, intX2).toFixed(1)}] ({intSteps} ô)
                  </p>
                  <p className={`font-mono font-bold text-primary ${presenterMode ? 'text-[18px]' : 'text-[15px]'}`}>
                    {showIntegral ? calculusReadout.riemann.area.toFixed(3) : 'Đang tắt'}
                  </p>
                </div>
              </div>
            </div>

            {/* Cột phải: Hàm số + Tham số a, b + Đạo hàm & Tích phân */}
            <aside className="xl:col-span-4 card-paper p-5 space-y-5">
              <div className="space-y-3">
                <h2 className="font-heading text-[15px] font-bold text-ink">Hàm số khảo sát (tối đa 3 đường)</h2>
                {compiledCurves.map((c, idx) => (
                  <div key={c.id} className="space-y-1">
                    <div className="flex items-center gap-2">
                      <input
                        type="checkbox"
                        checked={c.visible}
                        onChange={(e) =>
                          setCurves((prev) =>
                            prev.map((item, i) => (i === idx ? { ...item, visible: e.target.checked } : item))
                          )
                        }
                        aria-label={`Hiển thị ${c.name}`}
                        className="accent-[#1D4ED8]"
                      />
                      <span
                        className="w-2.5 h-2.5 rounded-full shrink-0"
                        style={{ backgroundColor: c.color }}
                      />
                      <span className="font-mono text-[12.5px] font-bold text-ink w-10">{c.name} =</span>
                      <input
                        type="text"
                        value={c.expr}
                        onChange={(e) =>
                          setCurves((prev) =>
                            prev.map((item, i) => (i === idx ? { ...item, expr: e.target.value } : item))
                          )
                        }
                        placeholder="VD: a*sin(b*x)"
                        className="flex-1 px-2.5 py-1.5 rounded-lg border border-borderline font-mono text-[12.5px]"
                      />
                    </div>
                    {c.error && <p className="text-[11px] text-danger pl-7">{c.error}</p>}
                  </div>
                ))}

                <div className="flex flex-wrap gap-1.5 pt-1">
                  {QUICK_FORMULAS.map((qf) => (
                    <button
                      key={qf.label}
                      type="button"
                      onClick={() =>
                        setCurves((prev) =>
                          prev.map((item, i) => (i === 0 ? { ...item, expr: qf.expr, visible: true } : item))
                        )
                      }
                      className="px-2 py-1 rounded-md border border-borderline bg-subtle hover:bg-surface text-[11px] font-mono text-ink-secondary hover:text-primary"
                    >
                      {qf.label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="pt-4 border-t border-bordersubtle space-y-3">
                <h3 className="font-heading text-[13.5px] font-bold text-ink">Tham số trượt động (a, b)</h3>
                <div className="space-y-1">
                  <div className="flex justify-between text-[12px] tabular-nums">
                    <span>Tham số a</span>
                    <span className="font-mono font-bold text-primary">{paramA.toFixed(1)}</span>
                  </div>
                  <input
                    type="range"
                    min={-5}
                    max={5}
                    step={0.1}
                    value={paramA}
                    onChange={(e) => setParamA(Number(e.target.value))}
                    className="w-full accent-[#1D4ED8]"
                  />
                </div>
                <div className="space-y-1">
                  <div className="flex justify-between text-[12px] tabular-nums">
                    <span>Tham số b</span>
                    <span className="font-mono font-bold text-accent">{paramB.toFixed(1)}</span>
                  </div>
                  <input
                    type="range"
                    min={-5}
                    max={5}
                    step={0.1}
                    value={paramB}
                    onChange={(e) => setParamB(Number(e.target.value))}
                    className="w-full accent-[#EA580C]"
                  />
                </div>
              </div>

              <div className="pt-4 border-t border-bordersubtle space-y-3">
                <label className="flex items-center justify-between text-[12.5px] font-semibold text-ink">
                  <span>Tiếp tuyến Đạo hàm f&apos;(x₀)</span>
                  <input
                    type="checkbox"
                    checked={showTangent}
                    onChange={(e) => setShowTangent(e.target.checked)}
                    className="accent-[#DC2626]"
                  />
                </label>
                {showTangent && (
                  <div className="space-y-1">
                    <div className="flex justify-between text-[11.5px] font-mono text-ink-muted">
                      <span>Hoành độ tiếp điểm x₀</span>
                      <span className="text-ink font-bold">{tangentX.toFixed(1)}</span>
                    </div>
                    <input
                      type="range"
                      min={-6}
                      max={6}
                      step={0.1}
                      value={tangentX}
                      onChange={(e) => setTangentX(Number(e.target.value))}
                      className="w-full accent-[#DC2626]"
                    />
                  </div>
                )}

                <label className="flex items-center justify-between text-[12.5px] font-semibold text-ink pt-1">
                  <span>Tích phân Tổng Riemann ∫ f(x)dx</span>
                  <input
                    type="checkbox"
                    checked={showIntegral}
                    onChange={(e) => setShowIntegral(e.target.checked)}
                    className="accent-[#1D4ED8]"
                  />
                </label>
                {showIntegral && (
                  <div className="space-y-2.5 text-[11.5px]">
                    <div className="grid grid-cols-2 gap-2">
                      <div>
                        <span className="text-ink-muted block">Cận dưới x₁: {intX1.toFixed(1)}</span>
                        <input
                          type="range"
                          min={-6}
                          max={6}
                          step={0.1}
                          value={intX1}
                          onChange={(e) => setIntX1(Number(e.target.value))}
                          className="w-full accent-[#1D4ED8]"
                        />
                      </div>
                      <div>
                        <span className="text-ink-muted block">Cận trên x₂: {intX2.toFixed(1)}</span>
                        <input
                          type="range"
                          min={-6}
                          max={6}
                          step={0.1}
                          value={intX2}
                          onChange={(e) => setIntX2(Number(e.target.value))}
                          className="w-full accent-[#1D4ED8]"
                        />
                      </div>
                    </div>
                    <div>
                      <div className="flex justify-between font-mono text-ink-muted">
                        <span>Số hình chữ nhật chia nhỏ n</span>
                        <span className="text-ink font-bold">{intSteps}</span>
                      </div>
                      <input
                        type="range"
                        min={4}
                        max={60}
                        step={2}
                        value={intSteps}
                        onChange={(e) => setIntSteps(Number(e.target.value))}
                        className="w-full accent-[#1D4ED8]"
                      />
                    </div>
                  </div>
                )}
              </div>
            </aside>
          </div>
        )}

        {/* ==================== TAB 2: TRÌNH CHẠY TỪNG BƯỚC THUẬT TOÁN ==================== */}
        {activeTab === 'algo' && (
          <div className="space-y-5">
            <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3">
              {ALGORITHM_PRESETS.map((preset) => {
                const active = algoId === preset.id;
                return (
                  <button
                    key={preset.id}
                    type="button"
                    onClick={() => selectAlgorithm(preset.id)}
                    className={`p-3.5 rounded-[10px] border text-left transition duration-150 space-y-1 ${
                      active
                        ? 'bg-primary-soft border-primary text-ink'
                        : 'bg-surface border-borderline hover:bg-subtle/60 text-ink-secondary'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-heading text-[13.5px] font-bold text-ink">{preset.title}</span>
                      <span className="text-[10.5px] font-mono font-bold text-primary shrink-0">
                        {preset.complexity}
                      </span>
                    </div>
                    <p className="text-[11.5px] text-ink-muted line-clamp-2">{preset.description}</p>
                  </button>
                );
              })}
            </div>

            <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
              {/* Mã giả + Giải thích từng bước + Trực quan hóa dữ liệu */}
              <div className="xl:col-span-7 space-y-4">
                <div className="card-paper p-5 space-y-4">
                  {/* Tham số đầu vào có thể chỉnh trực tiếp */}
                  <div className="flex flex-wrap items-end gap-3 pb-3 border-b border-bordersubtle">
                    {algoId === 'binary_search' && (
                      <>
                        <div className="flex-1 min-w-[200px] space-y-1">
                          <label className="block text-[11.5px] font-semibold text-ink-secondary">
                            Mảng số nguyên (tự sắp xếp tăng dần)
                          </label>
                          <input
                            type="text"
                            value={algoInputs.arrayText || ''}
                            onChange={(e) => {
                              setAlgoInputs((p) => ({ ...p, arrayText: e.target.value }));
                              setStepIdx(0);
                              setAutoRunning(false);
                            }}
                            className="w-full px-3 py-1.5 rounded-lg border border-borderline font-mono text-[12.5px]"
                          />
                        </div>
                        <div className="w-28 space-y-1">
                          <label className="block text-[11.5px] font-semibold text-ink-secondary">
                            Khóa target
                          </label>
                          <input
                            type="number"
                            value={algoInputs.target ?? 42}
                            onChange={(e) => {
                              setAlgoInputs((p) => ({ ...p, target: Number(e.target.value) }));
                              setStepIdx(0);
                              setAutoRunning(false);
                            }}
                            className="w-full px-3 py-1.5 rounded-lg border border-borderline font-mono text-[12.5px]"
                          />
                        </div>
                      </>
                    )}

                    {algoId === 'factorial_rec' && (
                      <div className="w-48 space-y-1">
                        <label className="block text-[11.5px] font-semibold text-ink-secondary">
                          Giá trị n (1..9): {algoInputs.n}
                        </label>
                        <input
                          type="range"
                          min={1}
                          max={9}
                          value={algoInputs.n ?? 5}
                          onChange={(e) => {
                            setAlgoInputs({ n: Number(e.target.value) });
                            setStepIdx(0);
                            setAutoRunning(false);
                          }}
                          className="w-full accent-[#1D4ED8]"
                        />
                      </div>
                    )}

                    {algoId === 'euclid_gcd' && (
                      <>
                        <div className="w-32 space-y-1">
                          <label className="block text-[11.5px] font-semibold text-ink-secondary">Số nguyên a</label>
                          <input
                            type="number"
                            min={1}
                            max={9999}
                            value={algoInputs.a ?? 252}
                            onChange={(e) => {
                              setAlgoInputs((p) => ({ ...p, a: Number(e.target.value) }));
                              setStepIdx(0);
                              setAutoRunning(false);
                            }}
                            className="w-full px-3 py-1.5 rounded-lg border border-borderline font-mono text-[12.5px]"
                          />
                        </div>
                        <div className="w-32 space-y-1">
                          <label className="block text-[11.5px] font-semibold text-ink-secondary">Số nguyên b</label>
                          <input
                            type="number"
                            min={1}
                            max={9999}
                            value={algoInputs.b ?? 105}
                            onChange={(e) => {
                              setAlgoInputs((p) => ({ ...p, b: Number(e.target.value) }));
                              setStepIdx(0);
                              setAutoRunning(false);
                            }}
                            className="w-full px-3 py-1.5 rounded-lg border border-borderline font-mono text-[12.5px]"
                          />
                        </div>
                      </>
                    )}

                    {algoId === 'sieve_eratosthenes' && (
                      <div className="w-56 space-y-1">
                        <label className="block text-[11.5px] font-semibold text-ink-secondary">
                          Giới hạn N (10..50): {algoInputs.limit}
                        </label>
                        <input
                          type="range"
                          min={10}
                          max={50}
                          value={algoInputs.limit ?? 28}
                          onChange={(e) => {
                            setAlgoInputs({ limit: Number(e.target.value) });
                            setStepIdx(0);
                            setAutoRunning(false);
                          }}
                          className="w-full accent-[#1D4ED8]"
                        />
                      </div>
                    )}
                  </div>

                  {/* Mã giả với highlight dòng đang chạy */}
                  <div className="rounded-[10px] border border-borderline bg-subtle/40 overflow-hidden font-mono">
                    {trace.codeLines.map((lineText, i) => {
                      const activeLine = currentStep?.line === i + 1;
                      return (
                        <div
                          key={i}
                          className={`px-4 py-2 border-l-4 transition-colors duration-100 ${
                            presenterMode ? 'text-[15.5px]' : 'text-[13px]'
                          } ${
                            activeLine
                              ? 'bg-primary-soft border-primary text-primary font-bold'
                              : 'border-transparent text-ink'
                          }`}
                        >
                          {lineText}
                        </div>
                      );
                    })}
                  </div>

                  {/* Thanh điều khiển bước chạy */}
                  <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => {
                          setAutoRunning(false);
                          setStepIdx(0);
                        }}
                        className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-borderline bg-subtle hover:bg-surface text-[12px] font-semibold text-ink"
                      >
                        <RotateCcw size={13.5} /> Đặt lại
                      </button>
                      <button
                        type="button"
                        disabled={safeStepIdx <= 0}
                        onClick={() => {
                          setAutoRunning(false);
                          setStepIdx((s) => Math.max(0, s - 1));
                        }}
                        className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-borderline bg-subtle hover:bg-surface disabled:opacity-40 text-[12px] font-semibold text-ink"
                      >
                        <SkipBack size={13.5} /> Lùi 1 bước
                      </button>
                      <button
                        type="button"
                        disabled={safeStepIdx >= trace.steps.length - 1}
                        onClick={() => {
                          setAutoRunning(false);
                          setStepIdx((s) => Math.min(trace.steps.length - 1, s + 1));
                        }}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-primary-solid hover:bg-primary-solidhover disabled:opacity-40 text-white text-[12px] font-semibold"
                      >
                        <SkipForward size={13.5} /> Bước tiếp
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          if (safeStepIdx >= trace.steps.length - 1) setStepIdx(0);
                          setAutoRunning((r) => !r);
                        }}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-accent-solid hover:bg-accent-solidhover text-white text-[12px] font-semibold"
                      >
                        {autoRunning ? <Pause size={13.5} /> : <Play size={13.5} />}
                        <span>{autoRunning ? 'Tạm dừng' : 'Tự chạy'}</span>
                      </button>
                    </div>

                    <span className="font-mono text-[12px] font-semibold text-ink-secondary tabular-nums">
                      Bước {safeStepIdx + 1} / {trace.steps.length}
                    </span>
                  </div>

                  {/* Diễn giải sư phạm tại bước hiện tại */}
                  {currentStep && (
                    <div className="p-3.5 rounded-[10px] bg-primary-soft/60 border border-primary/25 text-[13.5px] text-ink">
                      <b>Giải thích bước {safeStepIdx + 1}:</b> {currentStep.note}
                    </div>
                  )}

                  {/* Minh họa trực quan mảng Binary Search hoặc Lưới Sàng Eratosthenes */}
                  {currentStep?.arrayVisual && (
                    <div className="flex flex-wrap gap-2 pt-1">
                      {currentStep.arrayVisual.items.map((val, idx) => {
                        const { left, right, mid, found } = currentStep.arrayVisual;
                        const isOut = idx < left || idx > right;
                        const isFound = found === idx;
                        const isMid = mid === idx;
                        return (
                          <div
                            key={idx}
                            className={`w-12 py-2 rounded-lg border text-center font-mono tabular-nums ${
                              isFound
                                ? 'bg-success text-white border-success font-bold'
                                : isMid
                                ? 'bg-accent-solid text-white border-accent-solid font-bold'
                                : isOut
                                ? 'bg-subtle text-ink-muted border-borderline opacity-45'
                                : 'bg-surface text-ink border-primary/50 font-semibold'
                            }`}
                          >
                            <div className="text-[13px]">{val}</div>
                            <div className="text-[9.5px] opacity-80">[{idx}]</div>
                          </div>
                        );
                      })}
                    </div>
                  )}

                  {currentStep?.sieveVisual && (
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {Array.from({ length: currentStep.sieveVisual.limit - 1 }).map((_, idx) => {
                        const num = idx + 2;
                        const prime = currentStep.sieveVisual.isPrime[num];
                        const isP = currentStep.sieveVisual.currentP === num;
                        const isMarked = currentStep.sieveVisual.markedM === num;
                        return (
                          <span
                            key={num}
                            className={`w-9 h-9 rounded-lg border flex items-center justify-center font-mono text-[12px] font-bold tabular-nums ${
                              isMarked
                                ? 'bg-danger text-white border-danger'
                                : isP
                                ? 'bg-primary-solid text-white border-primary-solid'
                                : prime
                                ? 'bg-success-soft text-success border-emerald-300 dark:border-emerald-800'
                                : 'bg-subtle text-ink-muted border-borderline line-through opacity-50'
                            }`}
                          >
                            {num}
                          </span>
                        );
                      })}
                    </div>
                  )}
                </div>
              </div>

              {/* Cột phải: Bảng theo dõi biến & Call Stack */}
              <div className="xl:col-span-5 space-y-4">
                <section className="card-paper p-5 space-y-3">
                  <h3 className="font-heading text-[14.5px] font-bold text-ink">
                    Bảng Theo dõi Biến (Variable Watch)
                  </h3>
                  <table className="w-full text-[13px] text-left tabular-nums">
                    <thead className="text-[11px] uppercase text-ink-muted border-b border-bordersubtle">
                      <tr>
                        <th className="py-1.5">Tên biến</th>
                        <th className="py-1.5 text-right">Giá trị hiện tại</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-bordersubtle font-mono">
                      {Object.entries(currentStep?.variables || {}).map(([k, v]) => (
                        <tr key={k}>
                          <td className="py-2 text-ink-secondary">{k}</td>
                          <td className="py-2 text-right font-bold text-primary">{String(v)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </section>

                <section className="card-paper p-5 space-y-3">
                  <h3 className="font-heading text-[14.5px] font-bold text-ink">
                    Ngăn xếp Lời gọi (Call Stack)
                  </h3>
                  {currentStep?.stack?.length > 0 ? (
                    <div className="space-y-1.5 flex flex-col-reverse">
                      {currentStep.stack.map((frame, i) => (
                        <div
                          key={`${frame}-${i}`}
                          className={`px-3 py-2 rounded-lg border font-mono text-[12.5px] ${
                            i === currentStep.stack.length - 1
                              ? 'bg-accent-soft border-accent/40 text-accent font-bold'
                              : 'bg-subtle border-borderline text-ink-secondary'
                          }`}
                        >
                          #{i + 1} — {frame}
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-[12.5px] text-ink-muted">Call Stack trống (thuật toán đã trả kết quả).</p>
                  )}

                  {currentStep?.output && (
                    <div className="pt-2 border-t border-bordersubtle">
                      <p className="text-[11px] font-semibold uppercase text-ink-muted mb-1">Kết quả đầu ra</p>
                      <p className="p-2.5 rounded-lg bg-success-soft border border-emerald-300 dark:border-emerald-800 font-mono text-[12.5px] font-bold text-success">
                        {currentStep.output}
                      </p>
                    </div>
                  )}
                </section>
              </div>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
