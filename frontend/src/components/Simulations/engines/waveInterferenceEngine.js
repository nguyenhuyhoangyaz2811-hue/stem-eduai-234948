/**
 * Engine 17 (PHYSICS): Giao thoa Sóng cơ 2 Nguồn Kết hợp (WAVE_INTERFERENCE)
 * Vẽ sóng tròn đồng tâm 60 FPS từ S1, S2, các vân cực đại/cực tiểu giao thoa
 * và cho phép kéo trực tiếp điểm đo M bằng chuột để đọc hiệu đường đi d2 - d1 & biên độ tổng hợp.
 */

const SCALE_PX_PER_CM = 20;
const CX = 380;
const CY = 215;

function toScreen(xCm, yCm) {
  return { sx: CX + xCm * SCALE_PX_PER_CM, sy: CY - yCm * SCALE_PX_PER_CM };
}

function toWorld(sx, sy) {
  return {
    x: Math.max(-17, Math.min(17, (sx - CX) / SCALE_PX_PER_CM)),
    y: Math.max(-9, Math.min(9, (CY - sy) / SCALE_PX_PER_CM)),
  };
}

export function createInitialState() {
  return {
    phase: 0,
    probe: { x: 4.5, y: 5.0 },
    draggingProbe: false,
  };
}

export function onAction(action, state) {
  if (action === 'reset') {
    state.phase = 0;
    state.probe = { x: 4.5, y: 5.0 };
    state.draggingProbe = false;
  }
}

export function step(state, _params, dt) {
  state.phase = (state.phase + dt * 2.4) % 1;
  return {};
}

export function onPointerDown(pos, state) {
  const mScr = toScreen(state.probe.x, state.probe.y);
  if (Math.hypot(pos.x - mScr.sx, pos.y - mScr.sy) <= 22) {
    state.draggingProbe = true;
  } else {
    const pt = toWorld(pos.x, pos.y);
    state.probe = { x: Number(pt.x.toFixed(1)), y: Number(pt.y.toFixed(1)) };
    state.draggingProbe = true;
  }
}

export function onPointerMove(pos, state) {
  if (!state.draggingProbe) return;
  const pt = toWorld(pos.x, pos.y);
  state.probe = { x: Number(pt.x.toFixed(1)), y: Number(pt.y.toFixed(1)) };
}

export function onPointerUp(_pos, state) {
  state.draggingProbe = false;
}

export function computeMetrics(params, state) {
  const lam = Math.max(0.5, Number(params.wavelength_cm ?? 3.0));
  const dist = Math.max(2, Number(params.source_dist_cm ?? 14.0));
  const dPhiRad = ((Number(params.phase_diff_deg ?? 0)) * Math.PI) / 180;
  const probe = state?.probe || { x: 4.5, y: 5.0 };

  const s1x = -dist / 2;
  const s2x = dist / 2;
  const d1 = Math.hypot(probe.x - s1x, probe.y);
  const d2 = Math.hypot(probe.x - s2x, probe.y);
  const deltaD = Math.abs(d2 - d1);
  const kOrder = deltaD / lam;
  // Biên độ chuẩn hóa (mỗi nguồn A = 1 -> cực đại = 2.00)
  const amp = 2 * Math.abs(Math.cos((Math.PI * (d2 - d1)) / lam + dPhiRad / 2));

  let nodeType = 'Trung gian';
  if (amp >= 1.85) nodeType = 'Cực đại giao thoa';
  else if (amp <= 0.25) nodeType = 'Cực tiểu giao thoa';

  // Số vân cực đại trên đoạn nối hai nguồn S1S2
  const maxLines = 2 * Math.floor(dist / lam) + 1;

  return {
    delta_d_cm: Number(deltaD.toFixed(2)),
    order_k: Number(kOrder.toFixed(2)),
    amplitude_rel: Number(amp.toFixed(2)),
    node_type: nodeType,
    max_lines_count: maxLines,
  };
}

export function draw(ctx, w, h, params, state, theme) {
  ctx.fillStyle = theme.bg;
  ctx.fillRect(0, 0, w, h);

  const lam = Math.max(0.5, Number(params.wavelength_cm ?? 3.0));
  const dist = Math.max(2, Number(params.source_dist_cm ?? 14.0));
  const dPhiDeg = Number(params.phase_diff_deg ?? 0);
  const dPhiRad = (dPhiDeg * Math.PI) / 180;
  const m = computeMetrics(params, state);

  const s1 = toScreen(-dist / 2, 0);
  const s2 = toScreen(dist / 2, 0);
  const lamPx = lam * SCALE_PX_PER_CM;

  // Vẽ lưới tọa độ cm mảnh
  ctx.strokeStyle = theme.grid;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(20, CY);
  ctx.lineTo(w - 20, CY);
  ctx.moveTo(CX, 38);
  ctx.lineTo(CX, h - 20);
  ctx.stroke();

  // Sóng tròn đồng tâm lan truyền 60 FPS từ S1 và S2
  const maxRings = Math.ceil(520 / lamPx) + 1;
  for (let i = 0; i < maxRings; i += 1) {
    const r1 = (i + state.phase) * lamPx;
    const r2 = (i + ((state.phase - dPhiDeg / 360 + 1) % 1)) * lamPx;

    if (r1 > 4 && r1 < 540) {
      ctx.strokeStyle = theme.primary;
      ctx.globalAlpha = Math.max(0.06, 0.34 - r1 / 1400);
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.arc(s1.sx, s1.sy, r1, 0, Math.PI * 2);
      ctx.stroke();
    }
    if (r2 > 4 && r2 < 540) {
      ctx.strokeStyle = theme.accent;
      ctx.globalAlpha = Math.max(0.06, 0.34 - r2 / 1400);
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.arc(s2.sx, s2.sy, r2, 0, Math.PI * 2);
      ctx.stroke();
    }
  }
  ctx.globalAlpha = 1;

  // Vẽ các vân cực đại (nét liền mảnh) và cực tiểu (nét đứt mảnh) dạng Hypebol
  const kMax = Math.floor(dist / lam);
  const drawHyperbola = (deltaTarget, color, dashed) => {
    const aHyp = Math.abs(deltaTarget) / 2;
    const cHyp = dist / 2;
    if (aHyp >= cHyp - 0.05) return;
    const bHyp = Math.sqrt(Math.max(0.01, cHyp * cHyp - aHyp * aHyp));
    const sign = deltaTarget >= 0 ? 1 : -1;

    ctx.save();
    ctx.strokeStyle = color;
    ctx.lineWidth = dashed ? 1.1 : 1.5;
    ctx.globalAlpha = dashed ? 0.45 : 0.65;
    if (dashed) ctx.setLineDash([4, 4]);
    ctx.beginPath();
    let started = false;
    for (let y = -9.2; y <= 9.2; y += 0.35) {
      const x = sign * aHyp * Math.sqrt(1 + (y * y) / (bHyp * bHyp));
      const p = toScreen(x, y);
      if (p.sx >= 18 && p.sx <= w - 18 && p.sy >= 38 && p.sy <= h - 18) {
        if (!started) {
          ctx.moveTo(p.sx, p.sy);
          started = true;
        } else {
          ctx.lineTo(p.sx, p.sy);
        }
      }
    }
    ctx.stroke();
    ctx.restore();
  };

  for (let k = -kMax; k <= kMax; k += 1) {
    const dMax = (k - dPhiRad / (2 * Math.PI)) * lam;
    drawHyperbola(dMax, theme.success, false);
    const dMin = (k + 0.5 - dPhiRad / (2 * Math.PI)) * lam;
    drawHyperbola(dMin, theme.muted, true);
  }

  // Đường truyền từ S1 và S2 tới điểm đo M
  const mScr = toScreen(state.probe.x, state.probe.y);
  ctx.save();
  ctx.setLineDash([4, 3]);
  ctx.strokeStyle = theme.text;
  ctx.lineWidth = 1.4;
  ctx.beginPath();
  ctx.moveTo(s1.sx, s1.sy);
  ctx.lineTo(mScr.sx, mScr.sy);
  ctx.lineTo(s2.sx, s2.sy);
  ctx.stroke();
  ctx.restore();

  // Hai nguồn sóng S1, S2
  [
    { p: s1, label: 'S₁', color: theme.primary },
    { p: s2, label: 'S₂', color: theme.accent },
  ].forEach((src) => {
    ctx.fillStyle = src.color;
    ctx.beginPath();
    ctx.arc(src.p.sx, src.p.sy, 8, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#FFFFFF';
    ctx.font = 'bold 10px "JetBrains Mono", monospace';
    ctx.textAlign = 'center';
    ctx.fillText(src.label, src.p.sx, src.p.sy + 3.5);
  });

  // Điểm đo M (kéo trực tiếp bằng chuột)
  const mColor = m.amplitude_rel >= 1.85 ? theme.success : m.amplitude_rel <= 0.25 ? theme.danger : theme.amber;
  ctx.fillStyle = mColor;
  ctx.beginPath();
  ctx.arc(mScr.sx, mScr.sy, 8, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = theme.bg;
  ctx.lineWidth = 2;
  ctx.stroke();

  ctx.fillStyle = theme.text;
  ctx.font = 'bold 11.5px "JetBrains Mono", monospace';
  ctx.textAlign = 'left';
  ctx.fillText(`M (|d₂-d₁|=${m.delta_d_cm}cm, A=${m.amplitude_rel})`, mScr.sx + 11, mScr.sy - 6);

  // Tiêu đề hướng dẫn
  ctx.fillStyle = theme.text;
  ctx.font = 'bold 12.5px "Be Vietnam Pro", sans-serif';
  ctx.fillText(
    'Nhấp hoặc kéo điểm M bất kỳ để đo hiệu đường đi d₂ - d₁ (Nét liền: Cực đại · Nét đứt: Cực tiểu)',
    20,
    24
  );
}
