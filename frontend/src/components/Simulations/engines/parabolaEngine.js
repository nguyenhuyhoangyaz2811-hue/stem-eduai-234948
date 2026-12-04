/**
 * Engine 10 (MATH): Khảo sát Hàm bậc hai Parabol y = ax² + bx + c (GRAPH_FUNCTION)
 * Hỗ trợ hiển thị đỉnh I, trục đối xứng, nghiệm cắt Ox, Ghost Trail so sánh và bảo vệ a = 0.
 */

export function createInitialState() {
  return {
    ghostParams: null,
  };
}

export function step() {
  return {};
}

export function onAction(action, state, params) {
  if (action === 'reset') {
    state.ghostParams = null;
  } else if (action === 'snapshot_ghost') {
    state.ghostParams = { ...params };
  } else if (action === 'clear_ghost') {
    state.ghostParams = null;
  }
}

export function computeMetrics(params) {
  const a = Number(params.a ?? 1);
  const b = Number(params.b ?? -2);
  const c = Number(params.c ?? -3);

  if (Math.abs(a) < 1e-6) {
    const root = Math.abs(b) > 1e-6 ? Number((-c / b).toFixed(2)) : null;
    return {
      vertex: null,
      vertex_label: 'Hàm bậc nhất (a = 0)',
      delta: 0,
      roots: root !== null ? [root] : [],
      roots_label: root !== null ? `x = ${root}` : 'Không cắt Ox',
      concavity: 'Đường thẳng',
    };
  }

  const delta = b * b - 4 * a * c;
  const vx = -b / (2 * a);
  const vy = a * vx * vx + b * vx + c;
  const roots = [];
  if (delta > 1e-6) {
    const s = Math.sqrt(delta);
    roots.push(Number(((-b - s) / (2 * a)).toFixed(2)));
    roots.push(Number(((-b + s) / (2 * a)).toFixed(2)));
  } else if (Math.abs(delta) <= 1e-6) {
    roots.push(Number(vx.toFixed(2)));
  }

  const rootsLabel =
    roots.length === 2
      ? `x₁ = ${roots[0]}, x₂ = ${roots[1]}`
      : roots.length === 1
      ? `Nghiệm kép x = ${roots[0]}`
      : 'Vô nghiệm thực (Δ < 0)';

  return {
    vertex: [Number(vx.toFixed(2)), Number(vy.toFixed(2))],
    vertex_label: `I(${vx.toFixed(2)}; ${vy.toFixed(2)})`,
    delta: Number(delta.toFixed(2)),
    roots,
    roots_label: rootsLabel,
    concavity: a > 0 ? 'Bề lõm lên (a > 0)' : 'Bề lõm xuống (a < 0)',
  };
}

function plotCurve(ctx, toX, toY, params, color, width, dashed = false) {
  const a = Number(params.a ?? 1);
  const b = Number(params.b ?? -2);
  const c = Number(params.c ?? -3);
  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  if (dashed) ctx.setLineDash([6, 5]);
  ctx.beginPath();
  let started = false;
  for (let x = -10; x <= 10; x += 0.08) {
    const y = a * x * x + b * x + c;
    if (y >= -14 && y <= 14) {
      const px = toX(x);
      const py = toY(y);
      if (!started) {
        ctx.moveTo(px, py);
        started = true;
      } else {
        ctx.lineTo(px, py);
      }
    } else {
      started = false;
    }
  }
  ctx.stroke();
  ctx.restore();
}

export function draw(ctx, w, h, params, state, theme) {
  ctx.fillStyle = theme.bg;
  ctx.fillRect(0, 0, w, h);

  const cx = w / 2;
  const cy = h / 2;
  const scaleX = (w - 84) / 20; // x ∈ [-10, 10]
  const scaleY = (h - 68) / 20; // y ∈ [-10, 10]
  const toX = (x) => cx + x * scaleX;
  const toY = (y) => cy - y * scaleY;

  // Lưới tọa độ Oxy
  ctx.strokeStyle = theme.grid;
  ctx.lineWidth = 1;
  ctx.font = '10px "JetBrains Mono", monospace';
  ctx.fillStyle = theme.muted;

  for (let x = -10; x <= 10; x += 2) {
    const px = toX(x);
    ctx.beginPath();
    ctx.moveTo(px, 24);
    ctx.lineTo(px, h - 24);
    ctx.stroke();
    if (x !== 0) {
      ctx.textAlign = 'center';
      ctx.fillText(String(x), px, cy + 14);
    }
  }
  for (let y = -10; y <= 10; y += 2) {
    const py = toY(y);
    ctx.beginPath();
    ctx.moveTo(28, py);
    ctx.lineTo(w - 28, py);
    ctx.stroke();
    if (y !== 0) {
      ctx.textAlign = 'right';
      ctx.fillText(String(y), cx - 6, py + 3);
    }
  }

  // Hai trục Ox, Oy
  ctx.strokeStyle = theme.axis;
  ctx.lineWidth = 1.6;
  ctx.beginPath();
  ctx.moveTo(28, cy);
  ctx.lineTo(w - 28, cy);
  ctx.moveTo(cx, 24);
  ctx.lineTo(cx, h - 24);
  ctx.stroke();

  const metrics = computeMetrics(params);

  // Trục đối xứng x = -b / (2a)
  if (metrics.vertex) {
    const vxPx = toX(metrics.vertex[0]);
    if (vxPx >= 28 && vxPx <= w - 28) {
      ctx.save();
      ctx.setLineDash([4, 4]);
      ctx.strokeStyle = theme.muted;
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.moveTo(vxPx, 28);
      ctx.lineTo(vxPx, h - 28);
      ctx.stroke();
      ctx.restore();
    }
  }

  // Đường cong chốt so sánh (Ghost Trail)
  if (state.ghostParams) {
    plotCurve(ctx, toX, toY, state.ghostParams, theme.amber, 2, true);
  }

  // Đường cong chính
  plotCurve(ctx, toX, toY, params, theme.accent, 2.8, false);

  // Đánh dấu đỉnh Parabol I
  if (metrics.vertex) {
    const [vx, vy] = metrics.vertex;
    if (vx >= -10 && vx <= 10 && vy >= -10 && vy <= 10) {
      const px = toX(vx);
      const py = toY(vy);
      ctx.fillStyle = theme.danger;
      ctx.beginPath();
      ctx.arc(px, py, 5.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.font = 'bold 11px "JetBrains Mono", monospace';
      ctx.textAlign = 'left';
      ctx.fillText(`I(${vx}; ${vy})`, px + 8, py - 8);
    }
  }

  // Đánh dấu các nghiệm giao với trục hoành Ox
  metrics.roots.forEach((rx, idx) => {
    if (rx >= -10 && rx <= 10) {
      const px = toX(rx);
      ctx.fillStyle = theme.primary;
      ctx.beginPath();
      ctx.arc(px, cy, 4.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.font = '10px "JetBrains Mono", monospace';
      ctx.textAlign = 'center';
      ctx.fillText(`x${idx + 1}=${rx}`, px, cy - 10);
    }
  });

  // Biểu thức hàm số góc trên trái
  const a = Number(params.a ?? 1);
  const b = Number(params.b ?? -2);
  const c = Number(params.c ?? -3);
  const signB = b >= 0 ? `+ ${b}` : `- ${Math.abs(b)}`;
  const signC = c >= 0 ? `+ ${c}` : `- ${Math.abs(c)}`;
  ctx.fillStyle = theme.surface;
  ctx.strokeStyle = theme.border;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.roundRect(24, 14, 248, 30, 6);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = theme.text;
  ctx.font = 'bold 12px "JetBrains Mono", monospace';
  ctx.textAlign = 'left';
  ctx.fillText(`y = ${a}x² ${signB}x ${signC}`, 34, 33);
}
