/**
 * Engine 16 (MECHANICS_ROBOTICS): Động học Cánh tay Robot 2 Bậc tự do (ROBOT_ARM_IK)
 * Hỗ trợ Động học thuận (góc khớp -> tọa độ đầu gắp) và Động học ngược (click trực tiếp lên Canvas).
 * Bảo vệ vùng làm việc hình vành khăn |L1 - L2| <= r <= L1 + L2 (cảnh báo mềm, 0 NaN).
 */

const ORIGIN = { x: 380, y: 270, scale: 1.05 };

function toScreen(xCm, yCm) {
  return {
    sx: ORIGIN.x + xCm * ORIGIN.scale,
    sy: ORIGIN.y - yCm * ORIGIN.scale,
  };
}

function toWorld(sx, sy) {
  return {
    x: (sx - ORIGIN.x) / ORIGIN.scale,
    y: (ORIGIN.y - sy) / ORIGIN.scale,
  };
}

export function createInitialState() {
  return {
    target: { x: 95, y: 95 },
    outOfReach: false,
  };
}

export function step() {
  return {};
}

export function onAction(action, state) {
  if (action === 'reset') {
    state.target = { x: 95, y: 95 };
    state.outOfReach = false;
  }
}

function clampAngle(deg) {
  let a = ((deg + 180) % 360 + 360) % 360 - 180;
  return Math.max(-150, Math.min(150, Math.round(a)));
}

export function onPointerDown(pos, state, params, setParams) {
  const pt = toWorld(pos.x, pos.y);
  state.target = { x: Number(pt.x.toFixed(1)), y: Number(pt.y.toFixed(1)) };

  const l1 = Math.max(40, Number(params.l1_cm ?? 90));
  const l2 = Math.max(30, Number(params.l2_cm ?? 70));
  const r = Math.hypot(pt.x, pt.y);
  const rMin = Math.abs(l1 - l2);
  const rMax = l1 + l2;

  if (r > rMax || r < rMin || r < 1e-4) {
    state.outOfReach = true;
    return;
  }

  // Giải Động học ngược (Inverse Kinematics — cấu hình khuỷu tay dưới)
  const cosTheta2 = Math.max(-1, Math.min(1, (r * r - l1 * l1 - l2 * l2) / (2 * l1 * l2)));
  const th2Rad = Math.acos(cosTheta2);
  const k1 = l1 + l2 * Math.cos(th2Rad);
  const k2 = l2 * Math.sin(th2Rad);
  const th1Rad = Math.atan2(pt.y, pt.x) - Math.atan2(k2, k1);

  state.outOfReach = false;
  setParams((prev) => ({
    ...prev,
    theta1_deg: clampAngle((th1Rad * 180) / Math.PI),
    theta2_deg: clampAngle((th2Rad * 180) / Math.PI),
  }));
}

export function computeMetrics(params, state) {
  const l1 = Math.max(40, Number(params.l1_cm ?? 90));
  const l2 = Math.max(30, Number(params.l2_cm ?? 70));
  const th1 = ((Number(params.theta1_deg ?? 35)) * Math.PI) / 180;
  const th2 = ((Number(params.theta2_deg ?? 45)) * Math.PI) / 180;

  const x1 = l1 * Math.cos(th1);
  const y1 = l1 * Math.sin(th1);
  const x2 = x1 + l2 * Math.cos(th1 + th2);
  const y2 = y1 + l2 * Math.sin(th1 + th2);

  const tgt = state?.target || { x: 95, y: 95 };
  const distToTarget = Math.hypot(x2 - tgt.x, y2 - tgt.y);
  const rTgt = Math.hypot(tgt.x, tgt.y);
  const reachable = rTgt >= Math.abs(l1 - l2) && rTgt <= l1 + l2;

  // Ước lượng mômen tĩnh tại khớp vai khi gắp tải 1 kg (N·m)
  const torqueNm = Math.abs(9.8 * (0.5 * (x1 / 100) + 1.0 * (x2 / 100)));

  return {
    end_coords: `(${x2.toFixed(1)}; ${y2.toFixed(1)}) cm`,
    end_x_cm: Number(x2.toFixed(1)),
    end_y_cm: Number(y2.toFixed(1)),
    target_dist_cm: Number(distToTarget.toFixed(1)),
    torque_nm: Number(torqueNm.toFixed(2)),
    workspace_status: state?.outOfReach || !reachable ? 'Ngoài vùng với tới' : 'Trong vùng làm việc',
    reachable: !(state?.outOfReach || !reachable),
  };
}

export function draw(ctx, w, h, params, state, theme) {
  ctx.fillStyle = theme.bg;
  ctx.fillRect(0, 0, w, h);

  const l1 = Math.max(40, Number(params.l1_cm ?? 90));
  const l2 = Math.max(30, Number(params.l2_cm ?? 70));
  const th1 = ((Number(params.theta1_deg ?? 35)) * Math.PI) / 180;
  const th2 = ((Number(params.theta2_deg ?? 45)) * Math.PI) / 180;
  const m = computeMetrics(params, state);

  const rMax = (l1 + l2) * ORIGIN.scale;
  const rMin = Math.abs(l1 - l2) * ORIGIN.scale;

  // Vòng không gian làm việc hình vành khăn (Workspace Annulus)
  ctx.save();
  ctx.fillStyle = theme.isDark ? 'rgba(59, 130, 246, 0.08)' : 'rgba(29, 78, 216, 0.06)';
  ctx.beginPath();
  ctx.arc(ORIGIN.x, ORIGIN.y, rMax, 0, Math.PI * 2);
  ctx.fill();

  if (rMin > 2) {
    ctx.fillStyle = theme.bg;
    ctx.beginPath();
    ctx.arc(ORIGIN.x, ORIGIN.y, rMin, 0, Math.PI * 2);
    ctx.fill();
  }

  ctx.setLineDash([5, 4]);
  ctx.strokeStyle = theme.primary;
  ctx.lineWidth = 1.2;
  ctx.beginPath();
  ctx.arc(ORIGIN.x, ORIGIN.y, rMax, 0, Math.PI * 2);
  ctx.stroke();

  if (rMin > 2) {
    ctx.strokeStyle = theme.muted;
    ctx.beginPath();
    ctx.arc(ORIGIN.x, ORIGIN.y, rMin, 0, Math.PI * 2);
    ctx.stroke();
  }
  ctx.restore();

  // Hai trục tọa độ Oxy tại đế robot
  ctx.strokeStyle = theme.grid;
  ctx.lineWidth = 1.2;
  ctx.beginPath();
  ctx.moveTo(28, ORIGIN.y);
  ctx.lineTo(w - 28, ORIGIN.y);
  ctx.moveTo(ORIGIN.x, 38);
  ctx.lineTo(ORIGIN.x, h - 22);
  ctx.stroke();

  // Tính vị trí khớp vai O, khớp khuỷu J1, đầu gắp E
  const x1 = l1 * Math.cos(th1);
  const y1 = l1 * Math.sin(th1);
  const x2 = x1 + l2 * Math.cos(th1 + th2);
  const y2 = y1 + l2 * Math.sin(th1 + th2);

  const p0 = toScreen(0, 0);
  const p1 = toScreen(x1, y1);
  const p2 = toScreen(x2, y2);

  // Đế robot cố định
  ctx.fillStyle = theme.border;
  ctx.strokeStyle = theme.axis;
  ctx.lineWidth = 1.6;
  ctx.beginPath();
  ctx.roundRect(p0.sx - 28, p0.sy + 6, 56, 18, 4);
  ctx.fill();
  ctx.stroke();

  // Thanh tay L1 & L2
  ctx.lineCap = 'round';
  ctx.strokeStyle = theme.primary;
  ctx.lineWidth = 10;
  ctx.beginPath();
  ctx.moveTo(p0.sx, p0.sy);
  ctx.lineTo(p1.sx, p1.sy);
  ctx.stroke();

  ctx.strokeStyle = theme.accent;
  ctx.lineWidth = 8;
  ctx.beginPath();
  ctx.moveTo(p1.sx, p1.sy);
  ctx.lineTo(p2.sx, p2.sy);
  ctx.stroke();

  // Hai khớp xoay
  [
    { p: p0, r: 9 },
    { p: p1, r: 7.5 },
  ].forEach((j) => {
    ctx.fillStyle = theme.surface;
    ctx.strokeStyle = theme.text;
    ctx.lineWidth = 2.2;
    ctx.beginPath();
    ctx.arc(j.p.sx, j.p.sy, j.r, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  });

  // Đầu gắp End-Effector tại p2
  const gripAngle = -(th1 + th2);
  ctx.save();
  ctx.translate(p2.sx, p2.sy);
  ctx.rotate(gripAngle);
  ctx.strokeStyle = theme.text;
  ctx.lineWidth = 2.4;
  ctx.beginPath();
  ctx.moveTo(0, -6);
  ctx.lineTo(14, -9);
  ctx.lineTo(20, -4);
  ctx.moveTo(0, 6);
  ctx.lineTo(14, 9);
  ctx.lineTo(20, 4);
  ctx.stroke();
  ctx.restore();

  ctx.fillStyle = theme.danger;
  ctx.beginPath();
  ctx.arc(p2.sx, p2.sy, 4.5, 0, Math.PI * 2);
  ctx.fill();

  // Điểm mục tiêu người dùng vừa click để giải Động học ngược
  const tgt = state.target || { x: 95, y: 95 };
  const tScr = toScreen(tgt.x, tgt.y);
  ctx.strokeStyle = state.outOfReach ? theme.danger : theme.success;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(tScr.sx, tScr.sy, 9, 0, Math.PI * 2);
  ctx.moveTo(tScr.sx - 13, tScr.sy);
  ctx.lineTo(tScr.sx + 13, tScr.sy);
  ctx.moveTo(tScr.sx, tScr.sy - 13);
  ctx.lineTo(tScr.sx, tScr.sy + 13);
  ctx.stroke();

  // Thông báo trạng thái đầu trang & cảnh báo mềm nếu vượt vùng làm việc
  ctx.textAlign = 'left';
  ctx.fillStyle = theme.text;
  ctx.font = 'bold 12.5px "Be Vietnam Pro", sans-serif';
  ctx.fillText(
    'Nhấp trực tiếp vào bất kỳ điểm nào trong vùng làm việc để giải Động học ngược (IK)',
    22,
    26
  );

  if (state.outOfReach) {
    ctx.fillStyle = theme.isDark ? 'rgba(220, 38, 38, 0.22)' : '#FEE2E2';
    ctx.strokeStyle = theme.danger;
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.roundRect(22, 38, 410, 28, 6);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = theme.danger;
    ctx.font = 'bold 11.5px "Be Vietnam Pro", sans-serif';
    ctx.fillText(
      `Mục tiêu (${tgt.x}; ${tgt.y}) nằm ngoài vùng làm việc [${Math.abs(l1 - l2)}; ${l1 + l2}] cm`,
      32,
      56
    );
  }

  ctx.textAlign = 'right';
  ctx.font = '11px "JetBrains Mono", monospace';
  ctx.fillStyle = theme.muted;
  ctx.fillText(`Đầu gắp: ${m.end_coords}  ·  Vùng với: [${Math.abs(l1 - l2)}; ${l1 + l2}] cm`, w - 22, 26);
}
