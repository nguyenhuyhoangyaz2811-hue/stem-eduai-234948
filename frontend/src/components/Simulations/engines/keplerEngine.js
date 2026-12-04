/**
 * Engine 14 (ASTRONOMY): Quỹ đạo Hành tinh & Định luật II Kepler (KEPLER_ORBIT)
 * Giải phương trình Kepler M = E - e*sin(E) bằng Newton-Raphson chính xác để bảo đảm
 * hành tinh tăng tốc ở cận nhật, giảm tốc ở viễn nhật và quét các cung diện tích bằng nhau.
 */

function solveEccentricAnomaly(M, e) {
  let E = M;
  for (let i = 0; i < 6; i += 1) {
    const f = E - e * Math.sin(E) - M;
    const fp = 1 - e * Math.cos(E);
    E -= f / Math.max(1e-6, fp);
  }
  return E;
}

function orbitPointFromM(M, a, e) {
  const E = solveEccentricAnomaly(M, e);
  const x = a * (Math.cos(E) - e);
  const y = a * Math.sqrt(Math.max(0, 1 - e * e)) * Math.sin(E);
  const r = Math.max(1e-4, a * (1 - e * Math.cos(E)));
  return { x, y, r, E };
}

export function createInitialState() {
  return {
    meanAnomaly: 0.25,
    trail: [],
  };
}

export function onAction(action, state) {
  if (action === 'reset') {
    state.meanAnomaly = 0.25;
    state.trail = [];
  }
}

export function step(state, params, dt) {
  const a = Math.max(0.4, Number(params.semi_major_au ?? 1.5));
  const scale = Math.max(0.5, Number(params.time_scale ?? 1.5));
  const periodYr = Math.pow(a, 1.5);
  // Tốc độ góc trung bình n = 2π / T (tỷ lệ thời gian thực 1 năm ~ 4 giây khi scale = 1)
  const dM = ((2 * Math.PI) / Math.max(0.3, periodYr)) * (dt * 0.42 * scale);
  state.meanAnomaly = (state.meanAnomaly + dM) % (Math.PI * 2);
  return {};
}

export function computeMetrics(params, state) {
  const a = Math.max(0.4, Number(params.semi_major_au ?? 1.5));
  const e = Math.max(0, Math.min(0.75, Number(params.eccentricity ?? 0.45)));
  const M = state ? state.meanAnomaly : 0.25;

  const periodYr = Math.pow(a, 1.5);
  const pt = orbitPointFromM(M, a, e);
  // Phương trình Vis-viva (vận tốc quỹ đạo Trái Đất chuẩn ~ 29.78 km/s tại 1 AU)
  const vKms = 29.78 * Math.sqrt(Math.max(0, 2 / pt.r - 1 / a));
  const rPeri = a * (1 - e);
  const rAph = a * (1 + e);

  return {
    period_yr: Number(periodYr.toFixed(2)),
    radius_au: Number(pt.r.toFixed(3)),
    velocity_kms: Number(vKms.toFixed(2)),
    perihelion_au: Number(rPeri.toFixed(2)),
    aphelion_au: Number(rAph.toFixed(2)),
  };
}

function drawEqualAreaSector(ctx, toScreen, a, e, mStart, mSpan, fillColor, strokeColor) {
  const sun = toScreen(0, 0);
  ctx.save();
  ctx.fillStyle = fillColor;
  ctx.strokeStyle = strokeColor;
  ctx.lineWidth = 1.4;
  ctx.beginPath();
  ctx.moveTo(sun.sx, sun.sy);
  const steps = 24;
  for (let i = 0; i <= steps; i += 1) {
    const M = mStart + (mSpan * i) / steps;
    const pt = orbitPointFromM(M, a, e);
    const sp = toScreen(pt.x, pt.y);
    ctx.lineTo(sp.sx, sp.sy);
  }
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  ctx.restore();
}

export function draw(ctx, w, h, params, state, theme) {
  ctx.fillStyle = theme.bg;
  ctx.fillRect(0, 0, w, h);

  const a = Math.max(0.4, Number(params.semi_major_au ?? 1.5));
  const e = Math.max(0, Math.min(0.75, Number(params.eccentricity ?? 0.45)));
  const b = a * Math.sqrt(Math.max(0.01, 1 - e * e));
  const m = computeMetrics(params, state);

  // Tự động căn giữa quỹ đạo elip vừa vặn trong khung 760×420
  const maxSpanX = 2 * a;
  const maxSpanY = 2 * b;
  const scale = Math.min((w - 190) / Math.max(0.5, maxSpanX), (h - 115) / Math.max(0.5, maxSpanY));

  const ellipseCenterX = w * 0.48;
  const ellipseCenterY = h * 0.54;
  // Mặt Trời nằm tại tiêu điểm phải F1 cách tâm elip đoạn c = a*e
  const sunX = ellipseCenterX + a * e * scale;
  const sunY = ellipseCenterY;

  const toScreen = (xAu, yAu) => ({
    sx: sunX + xAu * scale,
    sy: sunY - yAu * scale,
  });

  // Lưới nền mảnh
  ctx.strokeStyle = theme.grid;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(30, ellipseCenterY);
  ctx.lineTo(w - 30, ellipseCenterY);
  ctx.moveTo(ellipseCenterX, 46);
  ctx.lineTo(ellipseCenterX, h - 26);
  ctx.stroke();

  // Hai cung diện tích bằng nhau (ΔM giống nhau ở Cận nhật và Viễn nhật) chứng minh Định luật II Kepler
  const sectorSpan = 0.55;
  drawEqualAreaSector(
    ctx,
    toScreen,
    a,
    e,
    -sectorSpan / 2,
    sectorSpan,
    theme.isDark ? 'rgba(251, 146, 60, 0.22)' : 'rgba(234, 88, 12, 0.14)',
    theme.amber
  );
  drawEqualAreaSector(
    ctx,
    toScreen,
    a,
    e,
    Math.PI - sectorSpan / 2,
    sectorSpan,
    theme.isDark ? 'rgba(56, 189, 248, 0.22)' : 'rgba(2, 132, 199, 0.14)',
    theme.primary
  );

  // Đường quỹ đạo Elip (khi e = 0 sẽ là đường tròn chính xác)
  ctx.strokeStyle = theme.axis;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.ellipse(ellipseCenterX, ellipseCenterY, a * scale, b * scale, 0, 0, Math.PI * 2);
  ctx.stroke();

  // Đánh dấu Cận nhật & Viễn nhật
  const peri = toScreen(a * (1 - e), 0);
  const aph = toScreen(-a * (1 + e), 0);
  ctx.font = '10.5px "JetBrains Mono", monospace';
  ctx.fillStyle = theme.muted;
  ctx.textAlign = 'center';
  ctx.fillText(`Cận nhật (${m.perihelion_au} AU)`, peri.sx, peri.sy + 20);
  ctx.fillText(`Viễn nhật (${m.aphelion_au} AU)`, aph.sx, aph.sy + 20);

  // Mặt Trời tại tiêu điểm
  ctx.fillStyle = '#F59E0B';
  ctx.beginPath();
  ctx.arc(sunX, sunY, 15, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = '#EA580C';
  ctx.lineWidth = 2;
  ctx.stroke();

  // Vị trí hiện tại của hành tinh & bán kính vectơ r
  const curPt = orbitPointFromM(state.meanAnomaly, a, e);
  const nextPt = orbitPointFromM(state.meanAnomaly + 0.04, a, e);
  const pScr = toScreen(curPt.x, curPt.y);
  const nScr = toScreen(nextPt.x, nextPt.y);

  ctx.save();
  ctx.setLineDash([4, 4]);
  ctx.strokeStyle = theme.accent;
  ctx.lineWidth = 1.6;
  ctx.beginPath();
  ctx.moveTo(sunX, sunY);
  ctx.lineTo(pScr.sx, pScr.sy);
  ctx.stroke();
  ctx.restore();

  // Vectơ vận tốc tiếp tuyến tỉ lệ độ lớn vận tốc quỹ đạo v
  const dirX = nScr.sx - pScr.sx;
  const dirY = nScr.sy - pScr.sy;
  const dirLen = Math.max(1e-4, Math.hypot(dirX, dirY));
  const vLenPx = Math.min(72, Math.max(18, m.velocity_kms * 1.4));
  const vx = (dirX / dirLen) * vLenPx;
  const vy = (dirY / dirLen) * vLenPx;

  ctx.strokeStyle = theme.primary;
  ctx.lineWidth = 2.4;
  ctx.beginPath();
  ctx.moveTo(pScr.sx, pScr.sy);
  ctx.lineTo(pScr.sx + vx, pScr.sy + vy);
  ctx.stroke();

  // Hành tinh
  ctx.fillStyle = theme.primary;
  ctx.beginPath();
  ctx.arc(pScr.sx, pScr.sy, 8.5, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = theme.bg;
  ctx.lineWidth = 2;
  ctx.stroke();

  // Ghi chú đầu trang
  ctx.textAlign = 'left';
  ctx.fillStyle = theme.text;
  ctx.font = 'bold 13px "Be Vietnam Pro", sans-serif';
  ctx.fillText(
    e < 0.01
      ? `Quỹ đạo Tròn (e = 0)  ·  T = ${m.period_yr} năm`
      : `Quỹ đạo Elip Kepler (e = ${e})  ·  Hai vùng tô màu có diện tích quét bằng nhau`,
    24,
    28
  );
  ctx.font = '11px "JetBrains Mono", monospace';
  ctx.fillStyle = theme.muted;
  ctx.textAlign = 'right';
  ctx.fillText(`r = ${m.radius_au} AU  ·  v = ${m.velocity_kms} km/s`, w - 24, 28);
}
