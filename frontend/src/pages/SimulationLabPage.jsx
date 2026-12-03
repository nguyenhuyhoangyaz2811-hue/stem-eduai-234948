import React, { useEffect, useRef, useState } from 'react';
import { useParams } from 'react-router-dom';
import AppShell from '../components/Layout/AppShell';
import api from '../services/api';

export default function SimulationLabPage() {
  const { id } = useParams();
  const canvasRef = useRef(null);
  const startTimeRef = useRef(Date.now());

  const [simulations, setSimulations] = useState([]);
  const [activeSim, setActiveSim] = useState(null);
  const [history, setHistory] = useState([]);
  const [msg, setMsg] = useState('');
  const [bvaError, setBvaError] = useState('');

  // Tham số 4 loại mô phỏng
  const [proj, setProj] = useState({ v0: 30, angle: 45, g: 9.8 });
  const [isPlaying, setIsPlaying] = useState(true);
  const [logic, setLogic] = useState({ A: 1, B: 0, gate: 'AND' });
  const [graph, setGraph] = useState({ a: 1, b: -2, c: -3 });
  const [chem, setChem] = useState({ temp_c: 25, conc_m: 1.0 });

  const loadSimulations = async () => {
    const { data } = await api.get('/simulations');
    setSimulations(data);
    const matched = data.find((s) => String(s.lesson_id) === String(id)) || data[0];
    if (matched) setActiveSim(matched);
  };

  const loadHistory = async (simId) => {
    const { data } = await api.get('/simulations/interactions/me', { params: simId ? { sim_id: simId } : {} });
    setHistory(data);
  };

  useEffect(() => { loadSimulations(); }, [id]);
  useEffect(() => {
    if (activeSim) {
      startTimeRef.current = Date.now();
      loadHistory(activeSim.sim_id);
      setBvaError('');
      setMsg('');
    }
  }, [activeSim?.sim_id]);

  // Tính toán chỉ số vật lý / logic / đồ thị / hóa học theo thời gian thực
  const getCurrentMetrics = () => {
    if (!activeSim) return { params: {}, metrics: {} };
    if (activeSim.sim_type === 'PROJECTILE_MOTION') {
      const rad = (proj.angle * Math.PI) / 180;
      const g = Math.max(Number(proj.g) || 9.8, 0.1);
      const v0 = Number(proj.v0) || 0;
      const flightTime = (2 * v0 * Math.sin(rad)) / g;
      const maxHeight = (v0 * v0 * Math.sin(rad) * Math.sin(rad)) / (2 * g);
      const range = (v0 * v0 * Math.sin(2 * rad)) / g;
      return {
        params: { v0, angle: Number(proj.angle), g },
        metrics: {
          range_m: Number(range.toFixed(2)),
          max_height_m: Number(maxHeight.toFixed(2)),
          flight_time_s: Number(flightTime.toFixed(2)),
        },
      };
    }
    if (activeSim.sim_type === 'LOGIC_CIRCUIT') {
      const { A, B, gate } = logic;
      let out = 0;
      if (gate === 'AND') out = A & B;
      else if (gate === 'OR') out = A | B;
      else if (gate === 'XOR') out = A ^ B;
      else if (gate === 'NOT') out = A ? 0 : 1;
      return { params: logic, metrics: { led_output: out } };
    }
    if (activeSim.sim_type === 'GRAPH_FUNCTION') {
      const { a, b, c } = graph;
      const vx = a !== 0 ? Number((-b / (2 * a)).toFixed(2)) : 0;
      const vy = Number((a * vx * vx + b * vx + c).toFixed(2));
      const delta = Number((b * b - 4 * a * c).toFixed(2));
      return {
        params: graph,
        metrics: { vertex: [vx, vy], delta, direction: a >= 0 ? 'up' : 'down' },
      };
    }
    const rate = Number(((chem.temp_c / 25) * chem.conc_m * 1.4).toFixed(2));
    return { params: chem, metrics: { reaction_rate_index: rate, effective_collisions_pct: Math.min(98, Math.round(rate * 18)) } };
  };

  // Kiểm tra biên BVA trực tiếp ở Frontend
  const validateBVA = (params) => {
    const cfg = activeSim?.default_params_obj || {};
    for (const [k, rule] of Object.entries(cfg)) {
      if (rule && typeof rule === 'object' && 'min' in rule && 'max' in rule && k in params) {
        const val = Number(params[k]);
        if (Number.isNaN(val) || val < rule.min || val > rule.max) {
          return `Vi phạm ngưỡng biên BVA: '${k}' phải nằm trong khoảng [${rule.min}, ${rule.max}].`;
        }
      }
    }
    return '';
  };

  // Động cơ đồ họa HTML5 Canvas 60 FPS
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || !activeSim) return;
    const ctx = canvas.getContext('2d');
    let animId;
    let t = 0;

    // Khởi tạo hạt cho mô phỏng hóa học
    const particles = Array.from({ length: Math.min(60, Math.round(chem.conc_m * 15) + 8) }, () => ({
      x: Math.random() * (canvas.width - 20) + 10,
      y: Math.random() * (canvas.height - 20) + 10,
      vx: (Math.random() - 0.5) * (chem.temp_c / 15),
      vy: (Math.random() - 0.5) * (chem.temp_c / 15),
      type: Math.random() > 0.5 ? 'A' : 'B',
    }));

    const render = () => {
      const W = canvas.width;
      const H = canvas.height;
      ctx.clearRect(0, 0, W, H);
      ctx.fillStyle = '#0F172A';
      ctx.fillRect(0, 0, W, H);

      // Lưới tọa độ nền
      ctx.strokeStyle = 'rgba(148, 163, 184, 0.14)';
      ctx.lineWidth = 1;
      for (let gx = 40; gx < W; gx += 40) {
        ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, H); ctx.stroke();
      }
      for (let gy = 40; gy < H; gy += 40) {
        ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(W, gy); ctx.stroke();
      }

      if (activeSim.sim_type === 'PROJECTILE_MOTION') {
        const { metrics } = getCurrentMetrics();
        const rad = (proj.angle * Math.PI) / 180;
        const padX = 50;
        const baseY = H - 40;
        const maxRange = Math.max(metrics.range_m, 100);
        const maxH = Math.max(metrics.max_height_m, 40);
        const scaleX = (W - 90) / (maxRange * 1.1);
        const scaleY = (H - 80) / (maxH * 1.2);
        const scale = Math.min(scaleX, scaleY);

        // Trục đất
        ctx.strokeStyle = '#38BDF8';
        ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(padX, baseY); ctx.lineTo(W - 20, baseY); ctx.stroke();

        // Quỹ đạo Parabol
        ctx.strokeStyle = '#14B8A6';
        ctx.lineWidth = 2.5;
        ctx.beginPath();
        const steps = 80;
        for (let i = 0; i <= steps; i++) {
          const ti = (metrics.flight_time_s * i) / steps;
          const x = proj.v0 * Math.cos(rad) * ti;
          const y = proj.v0 * Math.sin(rad) * ti - 0.5 * proj.g * ti * ti;
          const px = padX + x * scale;
          const py = baseY - Math.max(0, y) * scale;
          if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.stroke();

        // Quả bóng chuyển động 60 FPS
        const curT = metrics.flight_time_s > 0 ? t % (metrics.flight_time_s + 0.6) : 0;
        const clampedT = Math.min(curT, metrics.flight_time_s);
        const bx = padX + proj.v0 * Math.cos(rad) * clampedT * scale;
        const by = baseY - Math.max(0, proj.v0 * Math.sin(rad) * clampedT - 0.5 * proj.g * clampedT * clampedT) * scale;
        ctx.fillStyle = '#F59E0B';
        ctx.beginPath(); ctx.arc(bx, by, 8, 0, Math.PI * 2); ctx.fill();

        ctx.fillStyle = '#E2E8F0';
        ctx.font = '12px monospace';
        ctx.fillText(`v0=${proj.v0} m/s | alpha=${proj.angle}° | g=${proj.g} m/s²`, 16, 24);
        if (isPlaying) t += 0.035;
      } else if (activeSim.sim_type === 'LOGIC_CIRCUIT') {
        const { metrics } = getCurrentMetrics();
        const out = metrics.led_output;
        // Dây ngõ vào A & B
        ctx.lineWidth = 4;
        ctx.strokeStyle = logic.A ? '#22C55E' : '#475569';
        ctx.beginPath(); ctx.moveTo(90, 110); ctx.lineTo(250, 110); ctx.stroke();
        if (logic.gate !== 'NOT') {
          ctx.strokeStyle = logic.B ? '#22C55E' : '#475569';
          ctx.beginPath(); ctx.moveTo(90, 210); ctx.lineTo(250, 210); ctx.stroke();
        }
        // Dây ngõ ra
        ctx.strokeStyle = out ? '#FACC15' : '#475569';
        ctx.beginPath(); ctx.moveTo(390, 160); ctx.lineTo(540, 160); ctx.stroke();

        // Khối cổng Logic
        ctx.fillStyle = '#1E293B';
        ctx.strokeStyle = '#38BDF8';
        ctx.lineWidth = 3;
        ctx.fillRect(250, 90, 140, 140);
        ctx.strokeRect(250, 90, 140, 140);
        ctx.fillStyle = '#FFFFFF';
        ctx.font = 'bold 26px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(logic.gate, 320, 170);

        // Nhãn ngõ vào
        ctx.font = 'bold 16px monospace';
        ctx.fillStyle = logic.A ? '#4ADE80' : '#94A3B8';
        ctx.fillText(`A = ${logic.A}`, 55, 115);
        if (logic.gate !== 'NOT') {
          ctx.fillStyle = logic.B ? '#4ADE80' : '#94A3B8';
          ctx.fillText(`B = ${logic.B}`, 55, 215);
        }

        // Đèn LED ngõ ra
        ctx.beginPath();
        ctx.arc(570, 160, 26, 0, Math.PI * 2);
        ctx.fillStyle = out ? '#FACC15' : '#334155';
        ctx.fill();
        ctx.strokeStyle = '#FFFFFF';
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.fillStyle = out ? '#0F172A' : '#CBD5E1';
        ctx.fillText(`Y=${out}`, 570, 166);
        ctx.textAlign = 'left';
      } else if (activeSim.sim_type === 'GRAPH_FUNCTION') {
        const cx = W / 2;
        const cy = H / 2;
        const unit = 24;
        ctx.strokeStyle = '#94A3B8';
        ctx.lineWidth = 1.5;
        ctx.beginPath(); ctx.moveTo(0, cy); ctx.lineTo(W, cy); ctx.moveTo(cx, 0); ctx.lineTo(cx, H); ctx.stroke();

        ctx.strokeStyle = '#A855F7';
        ctx.lineWidth = 2.8;
        ctx.beginPath();
        for (let px = 0; px <= W; px += 2) {
          const x = (px - cx) / unit;
          const y = graph.a * x * x + graph.b * x + graph.c;
          const py = cy - y * unit;
          if (px === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.stroke();
        ctx.fillStyle = '#E2E8F0';
        ctx.font = '13px monospace';
        ctx.fillText(`y = (${graph.a})x² + (${graph.b})x + (${graph.c})`, 16, 26);
      } else {
        // CHEM_REACTION: Hạt phân tử chuyển động theo nhiệt độ
        particles.forEach((p) => {
          p.x += p.vx;
          p.y += p.vy;
          if (p.x < 10 || p.x > W - 10) p.vx *= -1;
          if (p.y < 10 || p.y > H - 10) p.vy *= -1;
          ctx.beginPath();
          ctx.arc(p.x, p.y, 7, 0, Math.PI * 2);
          ctx.fillStyle = p.type === 'A' ? '#38BDF8' : '#F43F5E';
          ctx.fill();
        });
        ctx.fillStyle = '#E2E8F0';
        ctx.font = '13px monospace';
        ctx.fillText(`Nhiệt độ: ${chem.temp_c}°C | Nồng độ: ${chem.conc_m} M`, 16, 26);
      }

      animId = requestAnimationFrame(render);
    };

    animId = requestAnimationFrame(render);
    return () => cancelAnimationFrame(animId);
  }, [activeSim, proj, isPlaying, logic, graph, chem]);

  const handleSaveInteraction = async () => {
    if (!activeSim) return;
    const { params, metrics } = getCurrentMetrics();
    const errText = validateBVA(params);
    if (errText) {
      setBvaError(errText);
      return;
    }
    setBvaError('');
    const durationSec = Math.max(1, Math.round((Date.now() - startTimeRef.current) / 1000));
    try {
      await api.post('/simulations/interactions', {
        sim_id: activeSim.sim_id,
        params,
        result_metrics: metrics,
        duration_sec: durationSec,
      });
      setMsg(`Đã lưu kết quả thực hành (${durationSec}s) vào bảng sim_interactions!`);
      startTimeRef.current = Date.now();
      loadHistory(activeSim.sim_id);
    } catch (err) {
      setBvaError(err.response?.data?.detail || 'Không thể lưu phiên thực hành.');
    }
  };

  const { metrics } = getCurrentMetrics();

  return (
    <AppShell title="UI-02: Phòng Thí nghiệm Mô phỏng HTML5 Canvas 60 FPS (FR-09)">
      {/* Thanh chọn bộ mô phỏng */}
      <div className="flex flex-wrap gap-2 mb-5">
        {simulations.map((s) => (
          <button
            key={s.sim_id}
            onClick={() => setActiveSim(s)}
            className={`px-3.5 py-2 rounded-xl text-xs font-bold border transition ${
              activeSim?.sim_id === s.sim_id
                ? 'bg-[#0F766E] text-white border-[#0F766E]'
                : 'bg-white text-slate-700 border-slate-200 hover:border-slate-400'
            }`}
          >
            [{s.subject_code}] {s.title}
          </button>
        ))}
      </div>

      {bvaError && <div className="mb-4 p-3 rounded-lg bg-red-50 border border-red-200 text-xs font-semibold text-red-700">{bvaError}</div>}
      {msg && <div className="mb-4 p-3 rounded-lg bg-teal-50 border border-teal-200 text-xs font-semibold text-[#0F766E]">{msg}</div>}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Khung Canvas 60 FPS */}
        <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-bold text-[#1F4E79]">{activeSim?.title || 'Đang tải...'}</h3>
            <span className="text-xs px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-600 font-mono">
              {activeSim?.sim_type}
            </span>
          </div>
          <canvas ref={canvasRef} width={660} height={330} className="w-full rounded-xl border border-slate-800 bg-slate-950" />
          <p className="text-xs text-slate-600 mt-3 bg-slate-50 p-3 rounded-lg border border-slate-200">
            <b>Hướng dẫn thí nghiệm:</b> {activeSim?.guide_text}
          </p>
        </div>

        {/* Bảng điều khiển tham số + BVA + Lưu kết quả */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm flex flex-col justify-between space-y-4">
          <div className="space-y-4">
            <h3 className="text-sm font-bold text-[#0F766E]">Bảng điều khiển Tham số (BVA)</h3>

            {activeSim?.sim_type === 'PROJECTILE_MOTION' && (
              <div className="space-y-3 text-xs">
                <div>
                  <label className="font-semibold flex justify-between">
                    <span>Vận tốc đầu v0 (5–100 m/s)</span>
                    <input type="number" value={proj.v0} onChange={(e) => setProj({ ...proj, v0: Number(e.target.value) })} className="w-16 border rounded px-1.5 text-right" />
                  </label>
                  <input type="range" min={5} max={100} value={proj.v0} onChange={(e) => setProj({ ...proj, v0: Number(e.target.value) })} className="w-full accent-[#0F766E]" />
                </div>
                <div>
                  <label className="font-semibold flex justify-between">
                    <span>Góc ném alpha (0–90°)</span>
                    <input type="number" value={proj.angle} onChange={(e) => setProj({ ...proj, angle: Number(e.target.value) })} className="w-16 border rounded px-1.5 text-right" />
                  </label>
                  <input type="range" min={0} max={90} value={proj.angle} onChange={(e) => setProj({ ...proj, angle: Number(e.target.value) })} className="w-full accent-[#0F766E]" />
                </div>
                <div>
                  <label className="font-semibold flex justify-between">
                    <span>Trọng trường g (1.6–24.8 m/s²)</span>
                    <input type="number" step="0.1" value={proj.g} onChange={(e) => setProj({ ...proj, g: Number(e.target.value) })} className="w-16 border rounded px-1.5 text-right" />
                  </label>
                  <input type="range" min={1.6} max={24.8} step={0.1} value={proj.g} onChange={(e) => setProj({ ...proj, g: Number(e.target.value) })} className="w-full accent-[#0F766E]" />
                </div>
                <button type="button" onClick={() => setIsPlaying(!isPlaying)} className="w-full border border-slate-300 py-1.5 rounded-lg font-semibold">
                  {isPlaying ? 'Tạm dừng chuyển động' : 'Tiếp tục mô phỏng'}
                </button>
              </div>
            )}

            {activeSim?.sim_type === 'LOGIC_CIRCUIT' && (
              <div className="space-y-3 text-xs">
                <div className="grid grid-cols-2 gap-2">
                  <button onClick={() => setLogic({ ...logic, A: logic.A ? 0 : 1 })} className={`py-2 rounded-lg font-bold border ${logic.A ? 'bg-emerald-600 text-white' : 'bg-slate-100'}`}>
                    Ngõ vào A = {logic.A}
                  </button>
                  <button onClick={() => setLogic({ ...logic, B: logic.B ? 0 : 1 })} className={`py-2 rounded-lg font-bold border ${logic.B ? 'bg-emerald-600 text-white' : 'bg-slate-100'}`}>
                    Ngõ vào B = {logic.B}
                  </button>
                </div>
                <div className="grid grid-cols-4 gap-1.5">
                  {['AND', 'OR', 'XOR', 'NOT'].map((g) => (
                    <button key={g} onClick={() => setLogic({ ...logic, gate: g })} className={`py-1.5 rounded-lg font-bold border ${logic.gate === g ? 'bg-[#1F4E79] text-white' : 'bg-white'}`}>
                      {g}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {activeSim?.sim_type === 'GRAPH_FUNCTION' && (
              <div className="space-y-3 text-xs">
                {['a', 'b', 'c'].map((k) => (
                  <div key={k}>
                    <label className="font-semibold flex justify-between"><span>Hệ số {k}</span><span>{graph[k]}</span></label>
                    <input type="range" min={k === 'a' ? -5 : -10} max={k === 'a' ? 5 : 10} step={0.5} value={graph[k]} onChange={(e) => setGraph({ ...graph, [k]: Number(e.target.value) })} className="w-full accent-purple-600" />
                  </div>
                ))}
              </div>
            )}

            {activeSim?.sim_type === 'CHEM_REACTION' && (
              <div className="space-y-3 text-xs">
                <div>
                  <label className="font-semibold flex justify-between"><span>Nhiệt độ (10–100°C)</span><span>{chem.temp_c}°C</span></label>
                  <input type="range" min={10} max={100} value={chem.temp_c} onChange={(e) => setChem({ ...chem, temp_c: Number(e.target.value) })} className="w-full accent-rose-600" />
                </div>
                <div>
                  <label className="font-semibold flex justify-between"><span>Nồng độ (0.1–5.0 M)</span><span>{chem.conc_m} M</span></label>
                  <input type="range" min={0.1} max={5.0} step={0.1} value={chem.conc_m} onChange={(e) => setChem({ ...chem, conc_m: Number(e.target.value) })} className="w-full accent-sky-600" />
                </div>
              </div>
            )}

            {/* Đại lượng đo được theo thời gian thực */}
            <div className="bg-slate-50 rounded-xl p-3 border border-slate-200 space-y-1.5">
              <p className="text-xs font-bold text-[#1F4E79]">Kết quả đo thời gian thực:</p>
              {Object.entries(metrics).map(([k, v]) => (
                <div key={k} className="flex justify-between text-xs font-mono">
                  <span className="text-slate-600">{k}:</span>
                  <span className="font-bold text-slate-900">{JSON.stringify(v)}</span>
                </div>
              ))}
            </div>
          </div>

          <button
            onClick={handleSaveInteraction}
            className="w-full bg-[#0F766E] hover:bg-teal-800 text-white font-semibold py-2.5 rounded-lg text-sm transition"
          >
            Lưu kết quả thực hành vào CSDL
          </button>
        </div>
      </div>

      {/* Nhật ký thực hành của tôi */}
      <div className="mt-6 bg-white rounded-xl border border-slate-200 p-4">
        <h3 className="text-sm font-bold text-[#1F4E79] mb-3">Lịch sử tương tác phòng mô phỏng của tôi ({history.length})</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 uppercase text-slate-600">
              <tr>
                <th className="px-3 py-2">ID</th>
                <th className="px-3 py-2">Tham số đã chỉnh</th>
                <th className="px-3 py-2">Đại lượng đo được</th>
                <th className="px-3 py-2">Thời lượng</th>
                <th className="px-3 py-2">Thời điểm</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 font-mono">
              {history.map((h) => (
                <tr key={h.interaction_id}>
                  <td className="px-3 py-2">#{h.interaction_id}</td>
                  <td className="px-3 py-2">{h.params_json}</td>
                  <td className="px-3 py-2 text-[#0F766E] font-semibold">{h.result_metrics}</td>
                  <td className="px-3 py-2">{h.duration_sec}s</td>
                  <td className="px-3 py-2 text-slate-500">{h.created_at}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </AppShell>
  );
}
