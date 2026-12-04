/**
 * Engine 11 (MATH): Vòng tròn Lượng giác & Sóng Hình Sin (TRIG_UNIT_CIRCLE)
 * Đồng bộ trực tiếp giữa điểm quay trên đường tròn đơn vị (trái) và đồ thị sóng sin/cos (phải).
 * Bảo vệ tuyệt đối tiệm cận đứng của tan(θ) tại 90° và 270° (không phát sinh Infinity).
 */

export function createInitialState(params) {
  return {
    phaseDeg: Number(params.angle_deg ?? 45),
    lastSliderDeg: Number(params.angle_deg ?? 45),
  };
}

export function onAction(action, state, params) {
  if (action === 'reset') {
    state.phaseDeg = Number(params.angle_deg ?? 45);
    state.lastSliderDeg = state.phaseDeg;
  }
}

export function step(state, params, dt) {
  const sliderDeg = Number(params.angle_deg ?? 45);
  if (Math.abs(sliderDeg - state.lastSliderDeg) > 0.01) {
    state.phaseDeg = sliderDeg;
    state.lastSliderDeg = sliderDeg;
  } else {
    const omega = Number(params.omega ?? 1.0);
    state.phaseDeg = (state.phaseDeg + dt * 55 * omega) % 360;
  }
  return {};
}

export function computeMetrics(params, state) {
  const rawDeg = state ? state.phaseDeg : Number(params.angle_deg ?? 45);
  const deg = ((rawDeg % 360) + 360) % 360;
  const rad = (deg * Math.PI) / 180;
  const amp = Number(params.amplitude ?? 1.0);
  const omega = Number(params.omega ?? 1.0);

  const sinVal = Math.sin(rad);
  const cosVal = Math.cos(rad);
  const nearAsymptote = Math.abs(cosVal) < 0.018;
  const tanVal = nearAsymptote ? 'Không xác định' : Number((sinVal / cosVal).toFixed(3));
  const waveY = amp * Math.sin(omega * rad);

  return {
    angle_deg: Number(deg.toFixed(1)),
    angle_rad: Number(rad.toFixed(3)),
    sin_val: Number(sinVal.toFixed(3)),
    cos_val: Number(cosVal.toFixed(3)),
    tan_val: tanVal,
    wave_y: Number(waveY.toFixed(3)),
  };
}

export function draw(ctx, w, h, params, state, theme) {
  const sliderDeg = Number(params.angle_deg ?? 45);
  if (Math.abs(sliderDeg - state.lastSliderDeg) > 0.01) {
    state.phaseDeg = sliderDeg;
    state.lastSliderDeg = sliderDeg;
  }

  ctx.fillStyle = theme.bg;
  ctx.fillRect(0, 0, w, h);

  const m = computeMetrics(params, state);
  const rad = (m.angle_deg * Math.PI) / 180;
  const amp = Number(params.amplitude ?? 1.0);
  const omega = Number(params.omega ?? 1.0);

  // Nửa trái: Đường tròn lượng giác đơn vị
  const cx = 175;
  const cy = h / 2 + 12;
  const radius = 108;

  ctx.fillStyle = theme.text;
  ctx.font = 'bold 12px "Be Vietnam Pro", sans-serif';
  ctx.textAlign = 'left';
  ctx.fillText('Đường tròn lượng giác (R = 1)', 24, 30);
  ctx.fillText(`Đồ thị sóng y = ${amp}·sin(${omega}θ) & cos(θ)`, 356, 30);

  // Trục đường tròn
  ctx.strokeStyle = theme.grid;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(cx - radius - 26, cy);
  ctx.lineTo(cx + radius + 26, cy);
  ctx.moveTo(cx, cy - radius - 26);
  ctx.lineTo(cx, cy + radius + 26);
  ctx.stroke();

  // Đường tròn đơn vị
  ctx.strokeStyle = theme.axis;
  ctx.lineWidth = 1.8;
  ctx.beginPath();
  ctx.arc(cx, cy, radius, 0, Math.PI * 2);
  ctx.stroke();

  // Điểm P(cos θ, sin θ)
  const px = cx + Math.cos(rad) * radius;
  const py = cy - Math.sin(rad) * radius;

  // Cung góc θ
  ctx.strokeStyle = theme.amber;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(cx, cy, 26, 0, -rad, true);
  ctx.stroke();

  // Đoạn cos(θ) (trục hoành)
  ctx.strokeStyle = theme.primary;
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(cx, cy);
  ctx.lineTo(px, cy);
  ctx.stroke();

  // Đoạn sin(θ) (cạnh đứng)
  ctx.strokeStyle = theme.accent;
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(px, cy);
  ctx.lineTo(px, py);
  ctx.stroke();

  // Bán kính OP
  ctx.strokeStyle = theme.text;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(cx, cy);
  ctx.lineTo(px, py);
  ctx.stroke();

  // Điểm P
  ctx.fillStyle = theme.danger;
  ctx.beginPath();
  ctx.arc(px, py, 5.5, 0, Math.PI * 2);
  ctx.fill();

  // Nửa phải: Sóng sin(ωθ) và cos(θ)
  const gx0 = 356;
  const gw = w - gx0 - 26;
  const yScale = radius / Math.max(1.5, amp);
  const toGX = (degVal) => gx0 + (degVal / 360) * gw;
  const toGY = (yVal) => cy - yVal * yScale;

  // Lưới đồ thị sóng (0°, 90°, 180°, 270°, 360°)
  ctx.strokeStyle = theme.grid;
  ctx.lineWidth = 1;
  ctx.font = '10px "JetBrains Mono", monospace';
  ctx.fillStyle = theme.muted;
  [0, 90, 180, 270, 360].forEach((dMark) => {
    const xPos = toGX(dMark);
    ctx.beginPath();
    ctx.moveTo(xPos, 54);
    ctx.lineTo(xPos, h - 46);
    ctx.stroke();
    ctx.textAlign = 'center';
    ctx.fillText(`${dMark}°`, xPos, h - 28);
  });

  ctx.strokeStyle = theme.axis;
  ctx.lineWidth = 1.4;
  ctx.beginPath();
  ctx.moveTo(gx0, cy);
  ctx.lineTo(gx0 + gw, cy);
  ctx.stroke();

  // Đường cong cos(θ) phụ (nét đứt mờ)
  ctx.save();
  ctx.setLineDash([4, 4]);
  ctx.strokeStyle = theme.primary;
  ctx.lineWidth = 1.6;
  ctx.beginPath();
  for (let d = 0; d <= 360; d += 3) {
    const r = (d * Math.PI) / 180;
    const x = toGX(d);
    const y = toGY(amp * Math.cos(omega * r));
    if (d === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  ctx.stroke();
  ctx.restore();

  // Đường cong sin(ωθ) chính
  ctx.strokeStyle = theme.accent;
  ctx.lineWidth = 2.6;
  ctx.beginPath();
  for (let d = 0; d <= 360; d += 2) {
    const r = (d * Math.PI) / 180;
    const x = toGX(d);
    const y = toGY(amp * Math.sin(omega * r));
    if (d === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  ctx.stroke();

  // Điểm đồng bộ trên sóng & đường gióng ngang khi A=1, ω=1
  const wavePtX = toGX(m.angle_deg);
  const wavePtY = toGY(m.wave_y);

  ctx.save();
  ctx.setLineDash([4, 4]);
  ctx.strokeStyle = theme.danger;
  ctx.lineWidth = 1.2;
  ctx.beginPath();
  ctx.moveTo(px, py);
  ctx.lineTo(wavePtX, wavePtY);
  ctx.stroke();
  ctx.restore();

  ctx.fillStyle = theme.danger;
  ctx.beginPath();
  ctx.arc(wavePtX, wavePtY, 5.5, 0, Math.PI * 2);
  ctx.fill();

  // Chú giải giá trị lượng giác góc dưới trái
  ctx.textAlign = 'left';
  ctx.font = '11px "JetBrains Mono", monospace';
  ctx.fillStyle = theme.accent;
  ctx.fillText(`sin(${m.angle_deg}°) = ${m.sin_val}`, 24, h - 32);
  ctx.fillStyle = theme.primary;
  ctx.fillText(`cos(${m.angle_deg}°) = ${m.cos_val}`, 24, h - 14);
  ctx.fillStyle = m.tan_val === 'Không xác định' ? theme.danger : theme.amber;
  ctx.fillText(`tan = ${m.tan_val}`, 196, h - 14);
}
