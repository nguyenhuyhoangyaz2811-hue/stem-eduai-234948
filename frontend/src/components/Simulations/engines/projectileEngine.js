/**
 * Engine 1 (SCI): Chuyển động Ném xiên 2D & Quỹ đạo Parabol (PROJECTILE_MOTION)
 * Vật lý chính xác: x(t) = v0*cos(α)*t, y(t) = v0*sin(α)*t - 0.5*g*t^2.
 * Hỗ trợ Ghost Trail so sánh hai góc phụ nhau / vận tốc khác nhau.
 */

export function createInitialState() {
  return {
    t: 0,
    ghostParams: null,
  };
}

export function computeMetrics(params) {
  const v0 = Number(params.v0 ?? 30);
  const angle = Number(params.angle ?? 45);
  const g = Math.max(0.1, Number(params.g ?? 9.8));
  const rad = (angle * Math.PI) / 180;
  const vx = v0 * Math.cos(rad);
  const vy0 = v0 * Math.sin(rad);
  const flightTime = (2 * vy0) / g;
  const maxHeight = (vy0 * vy0) / (2 * g);
  const range = (v0 * v0 * Math.sin(2 * rad)) / g;

  return {
    range_m: Number(range.toFixed(2)),
    max_height_m: Number(maxHeight.toFixed(2)),
    flight_time_s: Number(flightTime.toFixed(2)),
    vx_ms: Number(vx.toFixed(2)),
    vy0_ms: Number(vy0.toFixed(2)),
  };
}

export function step(state, params, dt) {
  const metrics = computeMetrics(params);
  const totalT = Math.max(0.4, metrics.flight_time_s);
  state.t += dt;
  if (state.t > totalT + 0.6) {
    state.t = 0;
  }
  return {};
}

export function onAction(action, state, params) {
  if (action === 'reset') {
    state.t = 0;
  } else if (action === 'snapshot_ghost') {
    state.ghostParams = { ...params };
  } else if (action === 'clear_ghost') {
    state.ghostParams = null;
  }
}

function sampleTrajectory(params) {
  const v0 = Number(params.v0 ?? 30);
  const angle = Number(params.angle ?? 45);
  const g = Math.max(0.1, Number(params.g ?? 9.8));
  const rad = (angle * Math.PI) / 180;
  const vx = v0 * Math.cos(rad);
  const vy0 = v0 * Math.sin(rad);
  const totalT = Math.max(0.001, (2 * vy0) / g);
  const pts = [];
  const N = 80;
  for (let i = 0; i <= N; i += 1) {
    const ti = (totalT * i) / N;
    const x = vx * ti;
    const y = Math.max(0, vy0 * ti - 0.5 * g * ti * ti);
    pts.push({ x, y });
  }
  return { pts, totalT, vx, vy0, g };
}

export function draw(ctx, w, h, params, state, theme) {
  const padL = 56;
  const padR = 28;
  const padT = 30;
  const padB = 46;
  const plotW = w - padL - padR;
  const plotH = h - padT - padB;

  const metrics = computeMetrics(params);
  const mainTraj = sampleTrajectory(params);
  const ghostTraj = state.ghostParams ? sampleTrajectory(state.ghostParams) : null;
  const ghostMetrics = state.ghostParams ? computeMetrics(state.ghostParams) : null;

  const maxXData = Math.max(
    100,
    metrics.range_m * 1.12,
    ghostMetrics ? ghostMetrics.range_m * 1.12 : 0
  );
  const maxYData = Math.max(
    40,
    metrics.max_height_m * 1.25,
    ghostMetrics ? ghostMetrics.max_height_m * 1.25 : 0
  );

  // Giữ tỉ lệ lưới dễ đọc theo bước chẵn
  const maxX = Math.ceil(maxXData / 20) * 20;
  const maxY = Math.ceil(maxYData / 10) * 10;

  const toX = (xm) => padL + (xm / maxX) * plotW;
  const toY = (ym) => h - padB - (ym / maxY) * plotH;

  // Nền canvas
  ctx.fillStyle = theme.bg;
  ctx.fillRect(0, 0, w, h);

  // Lưới tọa độ
  ctx.strokeStyle = theme.grid;
  ctx.lineWidth = 1;
  ctx.font = '11px "JetBrains Mono", monospace';
  ctx.fillStyle = theme.muted;

  const xSteps = 5;
  for (let i = 0; i <= xSteps; i += 1) {
    const xm = (maxX * i) / xSteps;
    const px = toX(xm);
    ctx.beginPath();
    ctx.moveTo(px, padT);
    ctx.lineTo(px, h - padB);
    ctx.stroke();
    ctx.textAlign = 'center';
    ctx.fillText(`${Math.round(xm)} m`, px, h - padB + 18);
  }

  const ySteps = 4;
  for (let i = 0; i <= ySteps; i += 1) {
    const ym = (maxY * i) / ySteps;
    const py = toY(ym);
    ctx.beginPath();
    ctx.moveTo(padL, py);
    ctx.lineTo(w - padR, py);
    ctx.stroke();
    ctx.textAlign = 'right';
    ctx.fillText(`${Math.round(ym)} m`, padL - 8, py + 4);
  }

  // Trục đất Ox & trục đứng Oy
  ctx.strokeStyle = theme.axis;
  ctx.lineWidth = 1.6;
  ctx.beginPath();
  ctx.moveTo(padL, padT);
  ctx.lineTo(padL, h - padB);
  ctx.lineTo(w - padR, h - padB);
  ctx.stroke();

  // Mốc bia mục tiêu 80 m cho Nhiệm vụ Lab #1
  if (80 <= maxX) {
    const tx = toX(80);
    const ty = toY(0);
    ctx.strokeStyle = theme.amber;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(tx, ty - 14);
    ctx.lineTo(tx, ty + 4);
    ctx.stroke();
    ctx.fillStyle = theme.amber;
    ctx.beginPath();
    ctx.arc(tx, ty - 14, 5, 0, Math.PI * 2);
    ctx.fill();
    ctx.font = '10px "JetBrains Mono", monospace';
    ctx.textAlign = 'center';
    ctx.fillText('Bia 80m', tx, ty - 23);
  }

  // Quỹ đạo chốt so sánh (Ghost Trail)
  if (ghostTraj && ghostTraj.pts.length > 1) {
    ctx.save();
    ctx.setLineDash([6, 5]);
    ctx.strokeStyle = theme.amber;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ghostTraj.pts.forEach((p, idx) => {
      const px = toX(p.x);
      const py = toY(p.y);
      if (idx === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    ctx.stroke();
    ctx.restore();
  }

  // Quỹ đạo chính
  ctx.strokeStyle = theme.accent;
  ctx.lineWidth = 2.6;
  ctx.beginPath();
  mainTraj.pts.forEach((p, idx) => {
    const px = toX(p.x);
    const py = toY(p.y);
    if (idx === 0) ctx.moveTo(px, py);
    else ctx.lineTo(px, py);
  });
  ctx.stroke();

  // Điểm cao nhất H
  const apexX = toX(metrics.range_m / 2);
  const apexY = toY(metrics.max_height_m);
  ctx.save();
  ctx.setLineDash([3, 3]);
  ctx.strokeStyle = theme.muted;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(apexX, apexY);
  ctx.lineTo(apexX, toY(0));
  ctx.stroke();
  ctx.restore();

  ctx.fillStyle = theme.primary;
  ctx.beginPath();
  ctx.arc(apexX, apexY, 4, 0, Math.PI * 2);
  ctx.fill();
  ctx.font = '11px "JetBrains Mono", monospace';
  ctx.textAlign = 'center';
  ctx.fillText(`H = ${metrics.max_height_m} m`, apexX, Math.max(padT + 12, apexY - 10));

  // Điểm rơi tầm xa L
  const landX = toX(metrics.range_m);
  const landY = toY(0);
  ctx.fillStyle = theme.accent;
  ctx.beginPath();
  ctx.arc(landX, landY, 4.5, 0, Math.PI * 2);
  ctx.fill();

  // Vị trí vật đang chuyển động & vectơ vận tốc tức thời
  const curT = Math.min(state.t, mainTraj.totalT);
  const curX = mainTraj.vx * curT;
  const curY = Math.max(0, mainTraj.vy0 * curT - 0.5 * mainTraj.g * curT * curT);
  const curVy = mainTraj.vy0 - mainTraj.g * curT;
  const bx = toX(curX);
  const by = toY(curY);

  const vecScale = 0.85;
  ctx.strokeStyle = theme.primary;
  ctx.lineWidth = 1.8;
  ctx.beginPath();
  ctx.moveTo(bx, by);
  ctx.lineTo(bx + mainTraj.vx * vecScale, by - curVy * vecScale);
  ctx.stroke();

  ctx.fillStyle = theme.danger;
  ctx.beginPath();
  ctx.arc(bx, by, 6.5, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = theme.bg;
  ctx.lineWidth = 2;
  ctx.stroke();

  // Chú thích nhỏ góc trên phải
  ctx.font = '11px "JetBrains Mono", monospace';
  ctx.textAlign = 'right';
  ctx.fillStyle = theme.text;
  ctx.fillText(
    `v0=${params.v0} m/s · α=${params.angle}° · g=${params.g} m/s²`,
    w - padR,
    padT - 8
  );
  if (state.ghostParams) {
    ctx.fillStyle = theme.amber;
    ctx.fillText(
      `So sánh: v0=${state.ghostParams.v0}, α=${state.ghostParams.angle}°, L=${ghostMetrics.range_m}m`,
      w - padR,
      padT + 10
    );
  }
}
