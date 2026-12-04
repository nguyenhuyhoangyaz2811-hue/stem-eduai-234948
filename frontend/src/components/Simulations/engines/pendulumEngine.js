/**
 * Engine 2 (SCI): Con lắc đơn & Bảo toàn Cơ năng (PENDULUM_ENERGY)
 * Tích phân phương trình vi phân phi tuyến d²θ/dt² = -(g/L)*sin(θ) - b*dθ/dt bằng RK4.
 * Trực quan hóa đồng thời dao động con lắc và biểu đồ cột năng lượng Wđ – Wt – Wtoàn phần.
 */

export function createInitialState(params) {
  const rad = ((Number(params.angle_deg ?? 35)) * Math.PI) / 180;
  return {
    theta: rad,
    omega: 0,
    elapsed: 0,
    trail: [],
    lastAngleDeg: Number(params.angle_deg ?? 35),
  };
}

export function onAction(action, state, params) {
  if (action === 'reset') {
    const rad = ((Number(params.angle_deg ?? 35)) * Math.PI) / 180;
    state.theta = rad;
    state.omega = 0;
    state.elapsed = 0;
    state.trail = [];
    state.lastAngleDeg = Number(params.angle_deg ?? 35);
  }
}

export function step(state, params, dt) {
  const angleDeg = Number(params.angle_deg ?? 35);
  // Đồng bộ lại biên độ khi học sinh kéo thanh trượt góc ban đầu
  if (Math.abs(angleDeg - state.lastAngleDeg) > 0.01) {
    state.theta = (angleDeg * Math.PI) / 180;
    state.omega = 0;
    state.trail = [];
    state.lastAngleDeg = angleDeg;
  }

  const L = Math.max(0.2, Number(params.length_m ?? 2.0));
  const g = Math.max(0.5, Number(params.gravity ?? 9.8));
  const b = Math.max(0, Number(params.damping ?? 0.0));

  const subSteps = 4;
  const h = Math.min(dt, 0.05) / subSteps;

  const accel = (th, om) => -(g / L) * Math.sin(th) - b * om;

  for (let i = 0; i < subSteps; i += 1) {
    const k1Th = state.omega;
    const k1Om = accel(state.theta, state.omega);

    const k2Th = state.omega + 0.5 * h * k1Om;
    const k2Om = accel(state.theta + 0.5 * h * k1Th, state.omega + 0.5 * h * k1Om);

    const k3Th = state.omega + 0.5 * h * k2Om;
    const k3Om = accel(state.theta + 0.5 * h * k2Th, state.omega + 0.5 * h * k2Om);

    const k4Th = state.omega + h * k3Om;
    const k4Om = accel(state.theta + h * k3Th, state.omega + h * k3Om);

    state.theta += (h / 6) * (k1Th + 2 * k2Th + 2 * k3Th + k4Th);
    state.omega += (h / 6) * (k1Om + 2 * k2Om + 2 * k3Om + k4Om);
  }

  state.elapsed += dt;
  state.trail.push(state.theta);
  if (state.trail.length > 48) state.trail.shift();
  return {};
}

export function computeMetrics(params, state) {
  const L = Math.max(0.2, Number(params.length_m ?? 2.0));
  const g = Math.max(0.5, Number(params.gravity ?? 9.8));
  const m = Math.max(0.1, Number(params.mass_kg ?? 1.0));
  const theta0 = ((Number(params.angle_deg ?? 35)) * Math.PI) / 180;

  const theta = state ? state.theta : theta0;
  const omega = state ? state.omega : 0;

  const period = 2 * Math.PI * Math.sqrt(L / g);
  const vMax = Math.sqrt(Math.max(0, 2 * g * L * (1 - Math.cos(theta0))));
  const height = L * (1 - Math.cos(theta));
  const vCur = Math.abs(omega * L);
  const potentialJ = m * g * height;
  const kineticJ = 0.5 * m * vCur * vCur;
  const totalJ = potentialJ + kineticJ;
  const initialTotalJ = m * g * L * (1 - Math.cos(theta0));

  return {
    period_s: Number(period.toFixed(2)),
    v_max_ms: Number(vMax.toFixed(2)),
    kinetic_j: Number(kineticJ.toFixed(2)),
    potential_j: Number(potentialJ.toFixed(2)),
    total_energy_j: Number(totalJ.toFixed(2)),
    initial_energy_j: Number(initialTotalJ.toFixed(2)),
    current_angle_deg: Number(((theta * 180) / Math.PI).toFixed(1)),
  };
}

export function draw(ctx, w, h, params, state, theme) {
  ctx.fillStyle = theme.bg;
  ctx.fillRect(0, 0, w, h);

  const metrics = computeMetrics(params, state);
  const L = Number(params.length_m ?? 2.0);
  const m = Number(params.mass_kg ?? 1.0);
  const pivotX = w * 0.34;
  const pivotY = 58;
  const pxLen = 85 + (L / 4.0) * 195;

  // Giá treo cố định
  ctx.fillStyle = theme.border;
  ctx.fillRect(pivotX - 66, pivotY - 12, 132, 12);
  ctx.strokeStyle = theme.axis;
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.moveTo(pivotX - 66, pivotY);
  ctx.lineTo(pivotX + 66, pivotY);
  ctx.stroke();

  // Đường thẳng đứng cân bằng
  ctx.save();
  ctx.setLineDash([5, 5]);
  ctx.strokeStyle = theme.grid;
  ctx.lineWidth = 1.4;
  ctx.beginPath();
  ctx.moveTo(pivotX, pivotY);
  ctx.lineTo(pivotX, pivotY + pxLen + 36);
  ctx.stroke();
  ctx.restore();

  // Cung quỹ đạo dao động
  const theta0 = ((Number(params.angle_deg ?? 35)) * Math.PI) / 180;
  ctx.strokeStyle = theme.grid;
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.arc(pivotX, pivotY, pxLen, Math.PI / 2 - theta0, Math.PI / 2 + theta0);
  ctx.stroke();

  // Vệt dao động gần nhất
  if (state.trail.length > 2) {
    ctx.strokeStyle = theme.accent;
    ctx.lineWidth = 2.5;
    ctx.globalAlpha = 0.35;
    ctx.beginPath();
    state.trail.forEach((th, idx) => {
      const tx = pivotX + pxLen * Math.sin(th);
      const ty = pivotY + pxLen * Math.cos(th);
      if (idx === 0) ctx.moveTo(tx, ty);
      else ctx.lineTo(tx, ty);
    });
    ctx.stroke();
    ctx.globalAlpha = 1;
  }

  // Cung đo góc lệch hiện tại
  ctx.strokeStyle = theme.amber;
  ctx.lineWidth = 1.8;
  ctx.beginPath();
  const startA = Math.PI / 2;
  const endA = Math.PI / 2 - state.theta;
  ctx.arc(pivotX, pivotY, 46, Math.min(startA, endA), Math.max(startA, endA));
  ctx.stroke();

  const bobX = pivotX + pxLen * Math.sin(state.theta);
  const bobY = pivotY + pxLen * Math.cos(state.theta);

  // Dây treo
  ctx.strokeStyle = theme.text;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(pivotX, pivotY);
  ctx.lineTo(bobX, bobY);
  ctx.stroke();

  // Mức gốc thế năng h = 0
  const lowestY = pivotY + pxLen;
  ctx.save();
  ctx.setLineDash([4, 4]);
  ctx.strokeStyle = theme.muted;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(pivotX - 140, lowestY);
  ctx.lineTo(pivotX + 140, lowestY);
  ctx.stroke();
  ctx.restore();
  ctx.font = '11px "JetBrains Mono", monospace';
  ctx.fillStyle = theme.muted;
  ctx.textAlign = 'left';
  ctx.fillText('Mốc Wt = 0', pivotX - 138, lowestY + 15);

  // Vectơ vận tốc tiếp tuyến
  const vCur = state.omega * L;
  const vScale = 14;
  const vx = vCur * Math.cos(state.theta) * vScale;
  const vy = -vCur * Math.sin(state.theta) * vScale;
  if (Math.hypot(vx, vy) > 3) {
    ctx.strokeStyle = theme.primary;
    ctx.lineWidth = 2.2;
    ctx.beginPath();
    ctx.moveTo(bobX, bobY);
    ctx.lineTo(bobX + vx, bobY + vy);
    ctx.stroke();
  }

  // Quả nặng
  const radius = 12 + Math.min(10, m * 2.2);
  ctx.fillStyle = theme.accent;
  ctx.beginPath();
  ctx.arc(bobX, bobY, radius, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = theme.text;
  ctx.lineWidth = 1.6;
  ctx.stroke();

  ctx.fillStyle = '#FFFFFF';
  ctx.font = 'bold 11px "JetBrains Mono", monospace';
  ctx.textAlign = 'center';
  ctx.fillText(`${m}kg`, bobX, bobY + 4);

  // Trục chốt
  ctx.fillStyle = theme.text;
  ctx.beginPath();
  ctx.arc(pivotX, pivotY, 4.5, 0, Math.PI * 2);
  ctx.fill();

  // Biểu đồ cột Bảo toàn Cơ năng ở nửa phải
  const panelX = w * 0.61;
  const panelY = 48;
  const panelW = w * 0.34;
  const panelH = h - 92;

  ctx.fillStyle = theme.surface;
  ctx.strokeStyle = theme.border;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.roundRect(panelX, panelY, panelW, panelH, 8);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = theme.text;
  ctx.font = 'bold 12px "Be Vietnam Pro", sans-serif';
  ctx.textAlign = 'left';
  ctx.fillText('Biểu đồ Cơ năng (Joule)', panelX + 14, panelY + 24);
  ctx.font = '11px "JetBrains Mono", monospace';
  ctx.fillStyle = theme.muted;
  ctx.fillText(`θ = ${metrics.current_angle_deg}° · T = ${metrics.period_s}s`, panelX + 14, panelY + 42);

  const maxE = Math.max(1, metrics.initial_energy_j * 1.15);
  const bars = [
    { label: 'Động năng', sub: 'Wđ', val: metrics.kinetic_j, color: theme.primary },
    { label: 'Thế năng', sub: 'Wt', val: metrics.potential_j, color: theme.amber },
    { label: 'Cơ năng', sub: 'W', val: metrics.total_energy_j, color: theme.accent },
  ];

  const barBaseY = panelY + panelH - 42;
  const maxBarH = panelH - 115;
  const barW = 44;
  const gap = (panelW - 28 - bars.length * barW) / (bars.length + 1);

  // Đường mức W ban đầu
  const initY = barBaseY - (metrics.initial_energy_j / maxE) * maxBarH;
  ctx.save();
  ctx.setLineDash([4, 3]);
  ctx.strokeStyle = theme.muted;
  ctx.beginPath();
  ctx.moveTo(panelX + 14, initY);
  ctx.lineTo(panelX + panelW - 14, initY);
  ctx.stroke();
  ctx.restore();

  bars.forEach((b, idx) => {
    const bx = panelX + 14 + gap + idx * (barW + gap);
    const bh = Math.max(2, (b.val / maxE) * maxBarH);
    ctx.fillStyle = b.color;
    ctx.beginPath();
    ctx.roundRect(bx, barBaseY - bh, barW, bh, [4, 4, 0, 0]);
    ctx.fill();

    ctx.fillStyle = theme.text;
    ctx.font = '11px "JetBrains Mono", monospace';
    ctx.textAlign = 'center';
    ctx.fillText(`${b.val.toFixed(1)}`, bx + barW / 2, barBaseY - bh - 6);
    ctx.fillText(b.sub, bx + barW / 2, barBaseY + 16);
    ctx.fillStyle = theme.muted;
    ctx.font = '10px "Be Vietnam Pro", sans-serif';
    ctx.fillText(b.label, bx + barW / 2, barBaseY + 30);
  });
}
