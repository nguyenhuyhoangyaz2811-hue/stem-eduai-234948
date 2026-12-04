/**
 * Engine 20 (MECHANICS_ROBOTICS): Bộ điều khiển Tự động PID — Drone Giữ độ cao (PID_CONTROLLER)
 * Mô phỏng vòng kín u(t) = Kp*e + Ki*∫e dt + Kd*de/dt, có nút tạo nhiễu gió đột ngột
 * và biểu đồ đáp ứng thời gian thực tính trực tiếp độ vọt lố (Overshoot %) & sai số xác lập.
 */

export function createInitialState(params) {
  const sp = Number(params.setpoint ?? 55);
  return {
    altitude: 15,
    velocity: 0,
    integral: 0,
    prevError: sp - 15,
    lastControl: 0,
    gustForce: 0,
    gustTimer: 0,
    elapsed: 0,
    peakAltitude: 15,
    settledAt: null,
    history: [{ t: 0, y: 15, sp }],
    lastSetpoint: sp,
    rotorPhase: 0,
  };
}

function resetDrone(state, params) {
  const sp = Number(params.setpoint ?? 55);
  state.altitude = 15;
  state.velocity = 0;
  state.integral = 0;
  state.prevError = sp - 15;
  state.lastControl = 0;
  state.gustForce = 0;
  state.gustTimer = 0;
  state.elapsed = 0;
  state.peakAltitude = 15;
  state.settledAt = null;
  state.history = [{ t: 0, y: 15, sp }];
  state.lastSetpoint = sp;
}

export function onAction(action, state, params) {
  if (action === 'reset') {
    resetDrone(state, params);
  } else if (action === 'wind_gust') {
    // Tạo cơn gió giật mạnh hướng xuống trong 0.55 giây để kiểm tra khả năng phục hồi PID
    state.gustForce = -52;
    state.gustTimer = 0.55;
    state.settledAt = null;
  }
}

export function step(state, params, dt) {
  const kp = Number(params.kp ?? 3.2);
  const ki = Number(params.ki ?? 0.9);
  const kd = Number(params.kd ?? 1.6);
  const sp = Number(params.setpoint ?? 55);

  if (Math.abs(sp - state.lastSetpoint) > 0.1) {
    state.lastSetpoint = sp;
    state.peakAltitude = state.altitude;
    state.settledAt = null;
  }

  const clampedDt = Math.min(dt, 0.04);
  const sub = 4;
  const h = clampedDt / sub;

  for (let i = 0; i < sub; i += 1) {
    const error = sp - state.altitude;
    state.integral = Math.max(-60, Math.min(60, state.integral + error * h));
    const deriv = (error - state.prevError) / Math.max(1e-4, h);
    state.prevError = error;

    // Lực nâng từ bộ PID (kèm chống bão hòa động cơ)
    const u = Math.max(-45, Math.min(95, kp * error + ki * state.integral + kd * deriv));
    state.lastControl = u;

    if (state.gustTimer > 0) {
      state.gustTimer = Math.max(0, state.gustTimer - h);
      if (state.gustTimer === 0) state.gustForce = 0;
    }

    // Phương trình động lực học dọc: lực nâng PID - trọng lực dư - lực cản không khí + gió
    const gravityBias = 14.0;
    const accel = u - gravityBias - 0.55 * state.velocity + state.gustForce;
    state.velocity += accel * h;
    state.altitude += state.velocity * h;

    if (state.altitude < 2) {
      state.altitude = 2;
      state.velocity = Math.max(0, state.velocity);
    } else if (state.altitude > 98) {
      state.altitude = 98;
      state.velocity = Math.min(0, state.velocity);
    }

    if (state.altitude > state.peakAltitude) {
      state.peakAltitude = state.altitude;
    }
  }

  state.elapsed += clampedDt;
  state.rotorPhase = (state.rotorPhase + clampedDt * 24) % (Math.PI * 2);

  if (state.settledAt === null && Math.abs(sp - state.altitude) <= 2.0 && Math.abs(state.velocity) <= 1.5 && state.elapsed > 0.6) {
    state.settledAt = Number(state.elapsed.toFixed(1));
  }

  state.history.push({ t: state.elapsed, y: state.altitude, sp });
  if (state.history.length > 220) state.history.shift();
  return {};
}

export function computeMetrics(params, state) {
  const sp = Number(params.setpoint ?? 55);
  const alt = state ? state.altitude : 15;
  const peak = state ? state.peakAltitude : 15;
  const overshootPct = peak > sp ? ((peak - sp) / Math.max(1, sp - 15)) * 100 : 0;
  const steadyError = sp - alt;

  return {
    altitude_m: Number(alt.toFixed(1)),
    steady_error_m: Number(steadyError.toFixed(2)),
    overshoot_pct: Number(Math.max(0, overshootPct).toFixed(1)),
    settling_time_s: state?.settledAt !== null && state?.settledAt !== undefined ? `${state.settledAt} s` : 'Đang ổn định...',
  };
}

export function draw(ctx, w, h, params, state, theme) {
  ctx.fillStyle = theme.bg;
  ctx.fillRect(0, 0, w, h);

  const sp = Number(params.setpoint ?? 55);
  const m = computeMetrics(params, state);

  // KHUNG TRÁI: Buồng bay Drone giữ độ cao 0..100 m
  const bay = { x: 24, y: 40, w: 226, h: 350 };
  ctx.fillStyle = theme.surface;
  ctx.strokeStyle = theme.border;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.roundRect(bay.x, bay.y, bay.w, bay.h, 10);
  ctx.fill();
  ctx.stroke();

  const altToY = (alt) => bay.y + bay.h - 24 - (alt / 100) * (bay.h - 56);

  ctx.fillStyle = theme.text;
  ctx.font = 'bold 12px "Be Vietnam Pro", sans-serif';
  ctx.textAlign = 'center';
  ctx.fillText('Drone Tự hành (0–100 m)', bay.x + bay.w / 2, bay.y + 20);

  // Vạch thước độ cao & đường mục tiêu Setpoint
  const spY = altToY(sp);
  ctx.save();
  ctx.setLineDash([5, 4]);
  ctx.strokeStyle = theme.success;
  ctx.lineWidth = 1.8;
  ctx.beginPath();
  ctx.moveTo(bay.x + 14, spY);
  ctx.lineTo(bay.x + bay.w - 14, spY);
  ctx.stroke();
  ctx.restore();
  ctx.fillStyle = theme.success;
  ctx.font = 'bold 10.5px "JetBrains Mono", monospace';
  ctx.textAlign = 'right';
  ctx.fillText(`SP=${sp}m`, bay.x + bay.w - 16, spY - 5);

  // Hiển thị mũi tên nhiễu gió khi đang có gió giật
  if (state.gustTimer > 0) {
    ctx.strokeStyle = theme.danger;
    ctx.lineWidth = 2;
    for (let i = 0; i < 3; i += 1) {
      const gx = bay.x + 56 + i * 54;
      ctx.beginPath();
      ctx.moveTo(gx, bay.y + 42);
      ctx.lineTo(gx, bay.y + 78);
      ctx.stroke();
    }
    ctx.fillStyle = theme.danger;
    ctx.font = 'bold 11px "Be Vietnam Pro", sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('NHIỄU GIÓ MẠNH ↓', bay.x + bay.w / 2, bay.y + 94);
  }

  // Vẽ Drone tại độ cao hiện tại
  const droneX = bay.x + bay.w / 2;
  const droneY = altToY(state.altitude);

  // Luồng đẩy cánh quạt tỉ lệ lực điều khiển u
  if (state.lastControl > 5) {
    const thrustH = Math.min(34, state.lastControl * 0.4);
    ctx.fillStyle = 'rgba(234, 88, 12, 0.35)';
    ctx.fillRect(droneX - 38, droneY + 8, 14, thrustH);
    ctx.fillRect(droneX + 24, droneY + 8, 14, thrustH);
  }

  // Thân drone & hai cánh quạt quay
  ctx.strokeStyle = theme.text;
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(droneX - 42, droneY);
  ctx.lineTo(droneX + 42, droneY);
  ctx.stroke();

  ctx.fillStyle = theme.primary;
  ctx.beginPath();
  ctx.roundRect(droneX - 18, droneY - 8, 36, 16, 5);
  ctx.fill();

  const bladeW = 14 + Math.sin(state.rotorPhase) * 6;
  ctx.strokeStyle = theme.accent;
  ctx.lineWidth = 2.4;
  ctx.beginPath();
  ctx.moveTo(droneX - 34 - bladeW, droneY - 6);
  ctx.lineTo(droneX - 34 + bladeW, droneY - 6);
  ctx.moveTo(droneX + 34 - bladeW, droneY - 6);
  ctx.lineTo(droneX + 34 + bladeW, droneY - 6);
  ctx.stroke();

  ctx.fillStyle = theme.text;
  ctx.font = 'bold 11.5px "JetBrains Mono", monospace';
  ctx.textAlign = 'center';
  ctx.fillText(`y = ${m.altitude_m} m`, droneX, bay.y + bay.h - 8);

  // KHUNG PHẢI: Đồ thị đáp ứng thời gian thực y(t) so với Setpoint
  const gx = 296;
  const gy = 54;
  const gw = w - gx - 24;
  const gh = h - 102;

  ctx.textAlign = 'left';
  ctx.fillStyle = theme.text;
  ctx.font = 'bold 13px "Be Vietnam Pro", sans-serif';
  ctx.fillText(
    `Đồ thị Đáp ứng PID (Kp=${params.kp}, Ki=${params.ki}, Kd=${params.kd})`,
    gx,
    30
  );

  // Lưới đồ thị
  ctx.strokeStyle = theme.grid;
  ctx.lineWidth = 1;
  ctx.font = '10px "JetBrains Mono", monospace';
  ctx.fillStyle = theme.muted;
  for (let v = 0; v <= 100; v += 20) {
    const py = gy + gh - (v / 100) * gh;
    ctx.beginPath();
    ctx.moveTo(gx, py);
    ctx.lineTo(gx + gw, py);
    ctx.stroke();
    ctx.textAlign = 'right';
    ctx.fillText(`${v}m`, gx - 6, py + 3);
  }

  ctx.strokeStyle = theme.axis;
  ctx.lineWidth = 1.4;
  ctx.beginPath();
  ctx.moveTo(gx, gy);
  ctx.lineTo(gx, gy + gh);
  ctx.lineTo(gx + gw, gy + gh);
  ctx.stroke();

  // Đường Setpoint mục tiêu trên đồ thị
  const plotSpY = gy + gh - (sp / 100) * gh;
  ctx.save();
  ctx.setLineDash([5, 4]);
  ctx.strokeStyle = theme.success;
  ctx.lineWidth = 1.8;
  ctx.beginPath();
  ctx.moveTo(gx, plotSpY);
  ctx.lineTo(gx + gw, plotSpY);
  ctx.stroke();
  ctx.restore();

  // Đường cong độ cao thực tế y(t)
  if (state.history.length > 1) {
    ctx.strokeStyle = theme.primary;
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    state.history.forEach((pt, idx) => {
      const px = gx + (idx / Math.max(1, state.history.length - 1)) * gw;
      const py = gy + gh - (pt.y / 100) * gh;
      if (idx === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    ctx.stroke();
  }

  // Ghi chú Overshoot & Settling Time dưới đồ thị
  ctx.textAlign = 'left';
  ctx.font = '11.5px "JetBrains Mono", monospace';
  ctx.fillStyle = m.overshoot_pct <= 10 ? theme.success : theme.amber;
  ctx.fillText(
    `Vọt lố (Overshoot): ${m.overshoot_pct}%   ·   Sai số: ${m.steady_error_m} m   ·   Xác lập: ${m.settling_time_s}`,
    gx,
    h - 18
  );
}
