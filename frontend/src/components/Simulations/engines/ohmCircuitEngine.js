/**
 * Engine 8 (ENG): Mạch điện Định luật Ohm & Cầu phân áp (OHM_CIRCUIT)
 * Hỗ trợ chế độ Nối tiếp (SERIES — Cầu phân áp cảm biến) và Song song (PARALLEL).
 * Hoạt ảnh hạt điện tích trôi tỉ lệ thuận cường độ dòng điện I và độ sáng đèn tải theo công suất P.
 */

export function createInitialState() {
  return { phase: 0 };
}

export function onAction(action, state) {
  if (action === 'reset') state.phase = 0;
}

export function computeMetrics(params) {
  const u = Math.max(0.5, Number(params.voltage_v ?? 12));
  const r1 = Math.max(1, Number(params.r1_ohm ?? 100));
  const r2 = Math.max(1, Number(params.r2_ohm ?? 200));
  const mode = String(params.circuit_mode || 'SERIES').toUpperCase();

  let rEq = r1 + r2;
  let iTotal = 0;
  let u1 = 0;
  let u2 = 0;
  let i1 = 0;
  let i2 = 0;

  if (mode === 'PARALLEL') {
    rEq = (r1 * r2) / (r1 + r2);
    iTotal = u / rEq;
    i1 = u / r1;
    i2 = u / r2;
    u1 = u;
    u2 = u;
  } else {
    rEq = r1 + r2;
    iTotal = u / rEq;
    i1 = iTotal;
    i2 = iTotal;
    u1 = iTotal * r1;
    u2 = iTotal * r2;
  }

  const powerW = u * iTotal;
  return {
    circuit_mode: mode,
    r_eq_ohm: Number(rEq.toFixed(1)),
    current_ma: Number((iTotal * 1000).toFixed(1)),
    i1_ma: Number((i1 * 1000).toFixed(1)),
    i2_ma: Number((i2 * 1000).toFixed(1)),
    u1_v: Number(u1.toFixed(2)),
    u2_v: Number(u2.toFixed(2)),
    power_w: Number(powerW.toFixed(3)),
  };
}

export function step(state, params, dt) {
  const m = computeMetrics(params);
  // Tốc độ trôi điện tích tỉ lệ mượt theo cường độ dòng điện
  const driftRate = Math.min(3.2, 0.25 + (m.current_ma / 200) * 1.4);
  state.phase = (state.phase + dt * driftRate) % 1;
  return {};
}

function drawResistor(ctx, cx, cy, label, sub, theme, accent) {
  const w = 96;
  const h = 30;
  ctx.fillStyle = theme.surface;
  ctx.strokeStyle = accent;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.roundRect(cx - w / 2, cy - h / 2, w, h, 5);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = theme.text;
  ctx.font = 'bold 12px "JetBrains Mono", monospace';
  ctx.textAlign = 'center';
  ctx.fillText(label, cx, cy + 4);
  ctx.fillStyle = theme.muted;
  ctx.font = '11px "JetBrains Mono", monospace';
  ctx.fillText(sub, cx, cy - 22);
}

function drawDotsAlongPath(ctx, points, phase, count, color) {
  const segs = [];
  let totalLen = 0;
  for (let i = 0; i < points.length - 1; i += 1) {
    const len = Math.hypot(points[i + 1].x - points[i].x, points[i + 1].y - points[i].y);
    segs.push({ a: points[i], b: points[i + 1], len, start: totalLen });
    totalLen += len;
  }
  ctx.fillStyle = color;
  for (let k = 0; k < count; k += 1) {
    const dist = ((k / count + phase) % 1) * totalLen;
    const seg = segs.find((s) => dist >= s.start && dist <= s.start + s.len) || segs[0];
    const t = seg.len > 0 ? (dist - seg.start) / seg.len : 0;
    const px = seg.a.x + (seg.b.x - seg.a.x) * t;
    const py = seg.a.y + (seg.b.y - seg.a.y) * t;
    ctx.beginPath();
    ctx.arc(px, py, 3.6, 0, Math.PI * 2);
    ctx.fill();
  }
}

export function draw(ctx, w, h, params, state, theme) {
  ctx.fillStyle = theme.bg;
  ctx.fillRect(0, 0, w, h);

  const u = Number(params.voltage_v ?? 12);
  const r1 = Number(params.r1_ohm ?? 100);
  const r2 = Number(params.r2_ohm ?? 200);
  const m = computeMetrics(params);
  const isParallel = m.circuit_mode === 'PARALLEL';

  ctx.fillStyle = theme.text;
  ctx.font = 'bold 13px "Be Vietnam Pro", sans-serif';
  ctx.textAlign = 'left';
  ctx.fillText(
    isParallel
      ? 'Sơ đồ Mạch Song song (U chung, dòng rẽ hai nhánh I = I1 + I2)'
      : 'Sơ đồ Mạch Nối tiếp & Cầu phân áp (I chung, U_out đo trên R2)',
    26,
    32
  );

  // Vòng dây mạch chính
  const leftX = 96;
  const rightX = 504;
  const topY = 98;
  const botY = 336;
  const midY = (topY + botY) / 2;

  ctx.strokeStyle = theme.axis;
  ctx.lineWidth = 2.6;

  if (!isParallel) {
    // Mạch nối tiếp đơn
    ctx.beginPath();
    ctx.moveTo(leftX, topY);
    ctx.lineTo(rightX, topY);
    ctx.lineTo(rightX, botY);
    ctx.lineTo(leftX, botY);
    ctx.closePath();
    ctx.stroke();

    const loopPts = [
      { x: leftX, y: topY },
      { x: rightX, y: topY },
      { x: rightX, y: botY },
      { x: leftX, y: botY },
      { x: leftX, y: topY },
    ];
    drawDotsAlongPath(ctx, loopPts, state.phase, 18, theme.primary);

    drawResistor(ctx, 296, topY, `R1 = ${r1}Ω`, `U1 = ${m.u1_v} V`, theme, theme.primary);
    drawResistor(ctx, 296, botY, `R2 = ${r2}Ω`, `U_out = ${m.u2_v} V`, theme, theme.accent);

    // Điểm lấy áp U_out (Cầu phân áp)
    ctx.strokeStyle = theme.accent;
    ctx.setLineDash([4, 3]);
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.moveTo(rightX, topY + 60);
    ctx.lineTo(548, topY + 60);
    ctx.moveTo(rightX, botY - 40);
    ctx.lineTo(548, botY - 40);
    ctx.stroke();
    ctx.setLineDash([]);
  } else {
    // Mạch song song 2 nhánh
    const branchTop = 134;
    const branchBot = 294;
    const nodeL = 194;
    const nodeR = 456;

    ctx.beginPath();
    ctx.moveTo(leftX, midY - 60);
    ctx.lineTo(leftX, branchTop);
    ctx.lineTo(nodeR, branchTop);
    ctx.lineTo(nodeR, branchBot);
    ctx.lineTo(leftX, branchBot);
    ctx.lineTo(leftX, midY + 60);
    ctx.stroke();

    // Đường nối từ nguồn vào nút chia
    ctx.beginPath();
    ctx.moveTo(leftX, topY);
    ctx.lineTo(leftX, botY);
    ctx.moveTo(nodeL, branchTop);
    ctx.lineTo(nodeL, branchBot);
    ctx.stroke();

    const loop1 = [
      { x: leftX, y: branchTop },
      { x: nodeR, y: branchTop },
      { x: nodeR, y: midY },
      { x: nodeR, y: branchBot },
      { x: leftX, y: branchBot },
      { x: leftX, y: branchTop },
    ];
    drawDotsAlongPath(ctx, loop1, state.phase, 18, theme.primary);

    drawResistor(ctx, 325, branchTop, `R1 = ${r1}Ω`, `I1 = ${m.i1_ma} mA`, theme, theme.primary);
    drawResistor(ctx, 325, branchBot, `R2 = ${r2}Ω`, `I2 = ${m.i2_ma} mA`, theme, theme.accent);
  }

  // Nguồn pin bên trái
  ctx.fillStyle = theme.surface;
  ctx.strokeStyle = theme.amber;
  ctx.lineWidth = 2.2;
  ctx.beginPath();
  ctx.roundRect(leftX - 36, midY - 34, 72, 68, 8);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = theme.amber;
  ctx.font = 'bold 13px "JetBrains Mono", monospace';
  ctx.textAlign = 'center';
  ctx.fillText(`${u} V`, leftX, midY + 4);
  ctx.fillStyle = theme.muted;
  ctx.font = '10px "Be Vietnam Pro", sans-serif';
  ctx.fillText('Nguồn DC', leftX, midY - 16);

  // Đồng hồ đo & Bóng đèn chỉ báo tải bên phải
  const panelX = 550;
  const panelY = 74;
  const panelW = w - panelX - 22;
  const panelH = 294;

  ctx.fillStyle = theme.surface;
  ctx.strokeStyle = theme.border;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.roundRect(panelX, panelY, panelW, panelH, 8);
  ctx.fill();
  ctx.stroke();

  // Đèn chỉ thị độ sáng theo công suất P
  const bulbX = panelX + panelW / 2;
  const bulbY = panelY + 62;
  const intensity = Math.min(1, m.power_w / 4.0);
  ctx.fillStyle = `rgba(245, 158, 11, ${0.15 + intensity * 0.85})`;
  ctx.strokeStyle = theme.amber;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(bulbX, bulbY, 26, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = theme.text;
  ctx.font = 'bold 11px "JetBrains Mono", monospace';
  ctx.fillText(`${m.power_w} W`, bulbX, bulbY + 4);
  ctx.fillStyle = theme.muted;
  ctx.font = '10px "Be Vietnam Pro", sans-serif';
  ctx.fillText('Độ sáng tải theo công suất P', bulbX, bulbY + 42);

  // Bảng thông số đo trực tiếp
  const readouts = [
    ['R tương đương', `${m.r_eq_ohm} Ω`],
    ['Dòng tổng I', `${m.current_ma} mA`],
    ['Áp U1 / U2', `${m.u1_v}V / ${m.u2_v}V`],
    ['Công suất P', `${m.power_w} W`],
  ];
  ctx.textAlign = 'left';
  readouts.forEach(([k, v], idx) => {
    const ry = panelY + 146 + idx * 34;
    ctx.fillStyle = theme.muted;
    ctx.font = '11px "Be Vietnam Pro", sans-serif';
    ctx.fillText(k, panelX + 14, ry);
    ctx.fillStyle = theme.text;
    ctx.font = 'bold 12px "JetBrains Mono", monospace';
    ctx.textAlign = 'right';
    ctx.fillText(v, panelX + panelW - 14, ry);
    ctx.textAlign = 'left';
  });
}
