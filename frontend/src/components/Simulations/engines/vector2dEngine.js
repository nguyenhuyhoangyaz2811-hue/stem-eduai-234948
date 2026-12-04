/**
 * Engine 12 (MATH): Vectơ 2D, Tổng hợp Lực & Tích vô hướng (VECTOR_2D)
 * Hỗ trợ kéo thả trực tiếp đầu mũi tên vectơ u và v bằng chuột/cảm ứng trên mặt phẳng Oxy.
 * Hiển thị quy tắc hình bình hành (u+v), hiệu vectơ (u-v), góc kẹp θ và ký hiệu vuông góc khi u·v = 0.
 */

const PLANE = { w: 760, h: 420, cx: 380, cy: 215, scale: 24 };

function toScreen(x, y) {
  return {
    sx: PLANE.cx + x * PLANE.scale,
    sy: PLANE.cy - y * PLANE.scale,
  };
}

function toMath(sx, sy) {
  const clamp = (v) => Math.max(-8, Math.min(8, Math.round(v * 2) / 2));
  return {
    x: clamp((sx - PLANE.cx) / PLANE.scale),
    y: clamp((PLANE.cy - sy) / PLANE.scale),
  };
}

export function createInitialState() {
  return { dragging: null };
}

export function step() {
  return {};
}

export function onAction(action, state) {
  if (action === 'reset') state.dragging = null;
}

export function onPointerDown(pos, state, params) {
  const uTip = toScreen(Number(params.ax ?? 4), Number(params.ay ?? 2));
  const vTip = toScreen(Number(params.bx ?? 1), Number(params.by ?? 5));
  const dU = Math.hypot(pos.x - uTip.sx, pos.y - uTip.sy);
  const dV = Math.hypot(pos.x - vTip.sx, pos.y - vTip.sy);
  if (dU <= 18 && dU <= dV) {
    state.dragging = 'u';
  } else if (dV <= 18) {
    state.dragging = 'v';
  }
}

export function onPointerMove(pos, state, _params, setParams) {
  if (!state.dragging) return;
  const pt = toMath(pos.x, pos.y);
  if (state.dragging === 'u') {
    setParams((prev) => ({ ...prev, ax: pt.x, ay: pt.y }));
  } else if (state.dragging === 'v') {
    setParams((prev) => ({ ...prev, bx: pt.x, by: pt.y }));
  }
}

export function onPointerUp(_pos, state) {
  state.dragging = null;
}

export function computeMetrics(params) {
  const ax = Number(params.ax ?? 4);
  const ay = Number(params.ay ?? 2);
  const bx = Number(params.bx ?? 1);
  const by = Number(params.by ?? 5);
  const op = String(params.op_mode || 'ADD').toUpperCase();

  const rx = op === 'SUB' ? ax - bx : ax + bx;
  const ry = op === 'SUB' ? ay - by : ay + by;

  const magU = Math.hypot(ax, ay);
  const magV = Math.hypot(bx, by);
  const magR = Math.hypot(rx, ry);
  const dot = ax * bx + ay * by;

  let angleDeg = null;
  if (magU > 1e-6 && magV > 1e-6) {
    const cosVal = Math.max(-1, Math.min(1, dot / (magU * magV)));
    angleDeg = Number(((Math.acos(cosVal) * 180) / Math.PI).toFixed(1));
  }

  return {
    op_mode: op,
    mag_u: Number(magU.toFixed(2)),
    mag_v: Number(magV.toFixed(2)),
    mag_result: Number(magR.toFixed(2)),
    dot_product: Number(dot.toFixed(2)),
    angle_deg: angleDeg,
    angle_label: angleDeg === null ? 'Không xác định' : `${angleDeg}°`,
    result_coords: `(${rx}; ${ry})`,
    is_orthogonal: magU > 1e-6 && magV > 1e-6 && Math.abs(dot) < 1e-4,
  };
}

function drawVectorArrow(ctx, x1, y1, x2, y2, color, label, showHandle = false) {
  const p1 = toScreen(x1, y1);
  const p2 = toScreen(x2, y2);
  const angle = Math.atan2(p2.sy - p1.sy, p2.sx - p1.sx);
  const len = Math.hypot(p2.sx - p1.sx, p2.sy - p1.sy);

  ctx.save();
  ctx.strokeStyle = color;
  ctx.fillStyle = color;
  ctx.lineWidth = 2.8;
  ctx.beginPath();
  ctx.moveTo(p1.sx, p1.sy);
  ctx.lineTo(p2.sx, p2.sy);
  ctx.stroke();

  if (len > 4) {
    const head = 11;
    ctx.beginPath();
    ctx.moveTo(p2.sx, p2.sy);
    ctx.lineTo(p2.sx - head * Math.cos(angle - Math.PI / 6), p2.sy - head * Math.sin(angle - Math.PI / 6));
    ctx.lineTo(p2.sx - head * Math.cos(angle + Math.PI / 6), p2.sy - head * Math.sin(angle + Math.PI / 6));
    ctx.closePath();
    ctx.fill();
  }

  if (showHandle) {
    ctx.beginPath();
    ctx.arc(p2.sx, p2.sy, 7, 0, Math.PI * 2);
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.6;
    ctx.stroke();
  }

  ctx.font = 'bold 12px "JetBrains Mono", monospace';
  ctx.textAlign = 'left';
  ctx.fillText(label, p2.sx + 10, p2.sy - 6);
  ctx.restore();
}

export function draw(ctx, w, h, params, _state, theme) {
  ctx.fillStyle = theme.bg;
  ctx.fillRect(0, 0, w, h);

  const ax = Number(params.ax ?? 4);
  const ay = Number(params.ay ?? 2);
  const bx = Number(params.bx ?? 1);
  const by = Number(params.by ?? 5);
  const m = computeMetrics(params);
  const rx = m.op_mode === 'SUB' ? ax - bx : ax + bx;
  const ry = m.op_mode === 'SUB' ? ay - by : ay + by;

  // Lưới tọa độ Oxy
  ctx.strokeStyle = theme.grid;
  ctx.lineWidth = 1;
  ctx.font = '10px "JetBrains Mono", monospace';
  ctx.fillStyle = theme.muted;

  for (let x = -14; x <= 14; x += 2) {
    const { sx } = toScreen(x, 0);
    if (sx < 16 || sx > w - 16) continue;
    ctx.beginPath();
    ctx.moveTo(sx, 20);
    ctx.lineTo(sx, h - 20);
    ctx.stroke();
    if (x !== 0) {
      ctx.textAlign = 'center';
      ctx.fillText(String(x), sx, PLANE.cy + 14);
    }
  }
  for (let y = -8; y <= 8; y += 2) {
    const { sy } = toScreen(0, y);
    if (sy < 20 || sy > h - 20) continue;
    ctx.beginPath();
    ctx.moveTo(20, sy);
    ctx.lineTo(w - 20, sy);
    ctx.stroke();
    if (y !== 0) {
      ctx.textAlign = 'right';
      ctx.fillText(String(y), PLANE.cx - 6, sy + 3);
    }
  }

  // Hai trục Ox, Oy
  ctx.strokeStyle = theme.axis;
  ctx.lineWidth = 1.6;
  ctx.beginPath();
  ctx.moveTo(20, PLANE.cy);
  ctx.lineTo(w - 20, PLANE.cy);
  ctx.moveTo(PLANE.cx, 20);
  ctx.lineTo(PLANE.cx, h - 20);
  ctx.stroke();

  // Đường dựng hình bình hành (ADD) hoặc tam giác (SUB)
  ctx.save();
  ctx.setLineDash([5, 4]);
  ctx.strokeStyle = theme.muted;
  ctx.lineWidth = 1.3;
  const pU = toScreen(ax, ay);
  const pV = toScreen(bx, by);
  const pR = toScreen(rx, ry);
  ctx.beginPath();
  if (m.op_mode === 'ADD') {
    ctx.moveTo(pU.sx, pU.sy);
    ctx.lineTo(pR.sx, pR.sy);
    ctx.lineTo(pV.sx, pV.sy);
  } else {
    ctx.moveTo(pV.sx, pV.sy);
    ctx.lineTo(pU.sx, pU.sy);
  }
  ctx.stroke();
  ctx.restore();

  // Cung góc kẹp θ hoặc ký hiệu vuông góc 90°
  if (m.angle_deg !== null) {
    const angU = Math.atan2(-ay, ax);
    const angV = Math.atan2(-by, bx);
    let diff = angV - angU;
    while (diff > Math.PI) diff -= Math.PI * 2;
    while (diff < -Math.PI) diff += Math.PI * 2;
    ctx.strokeStyle = m.is_orthogonal ? theme.success : theme.amber;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(PLANE.cx, PLANE.cy, 28, angU, angU + diff, diff < 0);
    ctx.stroke();
  }

  // Vẽ các vectơ
  drawVectorArrow(ctx, 0, 0, ax, ay, theme.primary, `u(${ax}; ${ay})`, true);
  drawVectorArrow(ctx, 0, 0, bx, by, theme.amber, `v(${bx}; ${by})`, true);
  drawVectorArrow(
    ctx,
    0,
    0,
    rx,
    ry,
    theme.accent,
    m.op_mode === 'SUB' ? `u - v ${m.result_coords}` : `u + v ${m.result_coords}`,
    false
  );

  // Hộp thông tin hướng dẫn kéo thả & tích vô hướng
  ctx.fillStyle = theme.surface;
  ctx.strokeStyle = theme.border;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.roundRect(18, 14, 285, 52, 6);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = theme.text;
  ctx.font = 'bold 11px "Be Vietnam Pro", sans-serif';
  ctx.textAlign = 'left';
  ctx.fillText('Kéo trực tiếp đầu mũi tên u, v trên lưới Oxy', 28, 34);
  ctx.font = '11px "JetBrains Mono", monospace';
  ctx.fillStyle = m.is_orthogonal ? theme.success : theme.accent;
  ctx.fillText(
    `u·v = ${m.dot_product}  |  θ = ${m.angle_label}${m.is_orthogonal ? ' (Vuông góc)' : ''}`,
    28,
    54
  );
}
