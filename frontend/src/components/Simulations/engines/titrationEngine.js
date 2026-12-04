/**
 * Engine 15 (CHEMISTRY): Chuẩn độ Axit – Bazơ & Đường cong pH (PH_TITRATION)
 * Chuẩn độ 25 mL dung dịch HCl (nồng độ acid_molarity) bằng NaOH 0.1 M từ buret.
 * Xử lý chính xác tuyệt đối điểm tương đương (V = Veq -> pH = 7.00, không chia cho 0).
 */

const ACID_VOL_ML = 25.0;
const BASE_MOLARITY = 0.1;

export function calculatePh(naohMl, acidMolarity) {
  const va = ACID_VOL_ML;
  const ca = Math.max(0.05, Number(acidMolarity ?? 0.1));
  const vb = Math.max(0, Number(naohMl ?? 0));
  const cb = BASE_MOLARITY;
  const vEq = (ca * va) / cb;

  // Điểm tương đương chính xác: trung hòa hoàn toàn tạo NaCl + H2O -> pH = 7.00
  if (Math.abs(vb - vEq) < 1e-4) {
    return { ph: 7.0, vEq };
  }

  const totalV = va + vb;
  if (vb < vEq) {
    const hConc = Math.max(1e-7, (ca * va - cb * vb) / totalV);
    const ph = Math.max(0, Math.min(7, -Math.log10(hConc)));
    return { ph, vEq };
  }
  const ohConc = Math.max(1e-7, (cb * vb - ca * va) / totalV);
  const ph = Math.max(7, Math.min(14, 14 + Math.log10(ohConc)));
  return { ph, vEq };
}

function getSolutionColor(ph, indicator) {
  const ind = String(indicator || 'PHENOLPHTHALEIN').toUpperCase();
  if (ind === 'PHENOLPHTHALEIN') {
    if (ph < 8.1) return 'rgba(203, 213, 225, 0.25)';
    if (ph < 9.5) return 'rgba(244, 114, 182, 0.42)';
    return 'rgba(219, 39, 119, 0.68)';
  }
  if (ind === 'LITMUS') {
    if (ph < 5.5) return 'rgba(239, 68, 68, 0.55)';
    if (ph <= 8.0) return 'rgba(139, 92, 246, 0.42)';
    return 'rgba(37, 99, 235, 0.58)';
  }
  // UNIVERSAL indicator: chuyển phổ pH 1..14
  if (ph < 3) return 'rgba(220, 38, 38, 0.65)';
  if (ph < 5.5) return 'rgba(234, 88, 12, 0.60)';
  if (ph < 6.6) return 'rgba(234, 179, 8, 0.58)';
  if (ph <= 7.4) return 'rgba(22, 163, 74, 0.58)';
  if (ph < 9.5) return 'rgba(13, 148, 136, 0.58)';
  if (ph < 11.5) return 'rgba(2, 132, 199, 0.62)';
  return 'rgba(30, 58, 138, 0.68)';
}

export function createInitialState() {
  return { dropPhase: 0 };
}

export function step(state, params, dt) {
  const v = Number(params.naoh_ml ?? 0);
  if (v > 0) {
    state.dropPhase = (state.dropPhase + dt * 1.4) % 1;
  }
  return {};
}

export function onAction(action, state) {
  if (action === 'reset') state.dropPhase = 0;
}

export function computeMetrics(params) {
  const vb = Number(params.naoh_ml ?? 0);
  const ca = Number(params.acid_molarity ?? 0.1);
  const indicator = String(params.indicator || 'PHENOLPHTHALEIN').toUpperCase();
  const { ph, vEq } = calculatePh(vb, ca);

  let envState = 'Môi trường Axit';
  if (Math.abs(ph - 7.0) <= 0.15) envState = 'Trung tính (Điểm tương đương)';
  else if (ph > 7.15) envState = 'Môi trường Bazơ';

  return {
    ph_value: Number(ph.toFixed(2)),
    v_eq_ml: Number(vEq.toFixed(1)),
    env_state: envState,
    indicator,
  };
}

export function draw(ctx, w, h, params, state, theme) {
  ctx.fillStyle = theme.bg;
  ctx.fillRect(0, 0, w, h);

  const vb = Number(params.naoh_ml ?? 0);
  const ca = Number(params.acid_molarity ?? 0.1);
  const ind = String(params.indicator || 'PHENOLPHTHALEIN').toUpperCase();
  const m = computeMetrics(params);

  // KHUNG TRÁI: Buret nhỏ giọt vào Bình tam giác chứa 25 mL HCl
  const leftBox = { x: 24, y: 36, w: 236, h: 356 };
  ctx.fillStyle = theme.surface;
  ctx.strokeStyle = theme.border;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.roundRect(leftBox.x, leftBox.y, leftBox.w, leftBox.h, 10);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = theme.text;
  ctx.font = 'bold 12px "Be Vietnam Pro", sans-serif';
  ctx.textAlign = 'center';
  ctx.fillText('Buret NaOH 0.1M → 25 mL HCl', leftBox.x + leftBox.w / 2, leftBox.y + 22);

  // Ống buret đứng
  const buretX = leftBox.x + leftBox.w / 2;
  const buretTop = leftBox.y + 42;
  const buretH = 128;
  const remainRatio = Math.max(0, 1 - vb / 50);

  ctx.fillStyle = 'rgba(56, 189, 248, 0.22)';
  ctx.fillRect(buretX - 10, buretTop + buretH * (1 - remainRatio), 20, buretH * remainRatio);
  ctx.strokeStyle = theme.axis;
  ctx.lineWidth = 1.6;
  ctx.strokeRect(buretX - 10, buretTop, 20, buretH);

  // Vòi khóa buret
  ctx.beginPath();
  ctx.moveTo(buretX - 4, buretTop + buretH);
  ctx.lineTo(buretX - 2, buretTop + buretH + 22);
  ctx.lineTo(buretX + 2, buretTop + buretH + 22);
  ctx.lineTo(buretX + 4, buretTop + buretH);
  ctx.stroke();

  // Giọt dung dịch rơi khi đang mở khóa (vb > 0)
  if (vb > 0) {
    const dropY = buretTop + buretH + 26 + state.dropPhase * 52;
    ctx.fillStyle = theme.primary;
    ctx.beginPath();
    ctx.arc(buretX, dropY, 3.2, 0, Math.PI * 2);
    ctx.fill();
  }

  // Bình tam giác Erlenmeyer
  const flaskTopY = leftBox.y + 224;
  const flaskBotY = leftBox.y + 328;
  const liqH = 38 + (vb / 50) * 32;
  const liqTopY = flaskBotY - liqH;
  const liqHalfW = 24 + ((flaskBotY - liqTopY) / (flaskBotY - flaskTopY)) * 34;

  // Dung dịch có màu theo chỉ thị pH
  ctx.fillStyle = getSolutionColor(m.ph_value, ind);
  ctx.beginPath();
  ctx.moveTo(buretX - liqHalfW + 8, liqTopY);
  ctx.lineTo(buretX + liqHalfW - 8, liqTopY);
  ctx.lineTo(buretX + 58, flaskBotY);
  ctx.lineTo(buretX - 58, flaskBotY);
  ctx.closePath();
  ctx.fill();

  // Viền thủy tinh bình tam giác
  ctx.strokeStyle = theme.axis;
  ctx.lineWidth = 1.8;
  ctx.beginPath();
  ctx.moveTo(buretX - 16, flaskTopY);
  ctx.lineTo(buretX - 16, flaskTopY + 26);
  ctx.lineTo(buretX - 58, flaskBotY);
  ctx.lineTo(buretX + 58, flaskBotY);
  ctx.lineTo(buretX + 16, flaskTopY + 26);
  ctx.lineTo(buretX + 16, flaskTopY);
  ctx.stroke();

  // Nhãn giá trị pH ngay dưới bình
  ctx.fillStyle = theme.text;
  ctx.font = 'bold 13px "JetBrains Mono", monospace';
  ctx.fillText(`pH = ${m.ph_value.toFixed(2)}`, buretX, flaskBotY + 20);

  // KHUNG PHẢI: Đường cong chuẩn độ pH theo thể tích NaOH (0..50 mL)
  const gx = 324;
  const gy = 54;
  const gw = w - gx - 28;
  const gh = h - 108;

  const toX = (ml) => gx + (ml / 50) * gw;
  const toY = (phVal) => gy + gh - (phVal / 14) * gh;

  ctx.textAlign = 'left';
  ctx.fillStyle = theme.text;
  ctx.font = 'bold 13px "Be Vietnam Pro", sans-serif';
  ctx.fillText(`Đường cong Chuẩn độ pH  ·  Điểm tương đương V_eq = ${m.v_eq_ml} mL`, gx, 32);

  // Lưới pH (0..14) và Thể tích (0..50 mL)
  ctx.strokeStyle = theme.grid;
  ctx.lineWidth = 1;
  ctx.font = '10px "JetBrains Mono", monospace';
  ctx.fillStyle = theme.muted;

  for (let p = 0; p <= 14; p += 2) {
    const py = toY(p);
    ctx.beginPath();
    ctx.moveTo(gx, py);
    ctx.lineTo(gx + gw, py);
    ctx.stroke();
    ctx.textAlign = 'right';
    ctx.fillText(String(p), gx - 8, py + 3);
  }
  for (let v = 0; v <= 50; v += 10) {
    const px = toX(v);
    ctx.beginPath();
    ctx.moveTo(px, gy);
    ctx.lineTo(px, gy + gh);
    ctx.stroke();
    ctx.textAlign = 'center';
    ctx.fillText(`${v} mL`, px, gy + gh + 18);
  }

  // Trục đồ thị
  ctx.strokeStyle = theme.axis;
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.moveTo(gx, gy);
  ctx.lineTo(gx, gy + gh);
  ctx.lineTo(gx + gw, gy + gh);
  ctx.stroke();

  // Đường trung tính pH = 7 và vạch điểm tương đương V_eq
  ctx.save();
  ctx.setLineDash([4, 4]);
  ctx.strokeStyle = theme.success;
  ctx.lineWidth = 1.2;
  ctx.beginPath();
  ctx.moveTo(gx, toY(7));
  ctx.lineTo(gx + gw, toY(7));
  ctx.stroke();

  if (m.v_eq_ml <= 50) {
    const eqX = toX(m.v_eq_ml);
    ctx.strokeStyle = theme.amber;
    ctx.beginPath();
    ctx.moveTo(eqX, gy);
    ctx.lineTo(eqX, gy + gh);
    ctx.stroke();
  }
  ctx.restore();

  // Vẽ đường cong pH mịn (lấy mẫu dày quanh bước nhảy điểm tương đương)
  ctx.strokeStyle = theme.primary;
  ctx.lineWidth = 2.6;
  ctx.beginPath();
  const samples = [];
  for (let v = 0; v <= 50; v += 0.5) samples.push(v);
  if (m.v_eq_ml > 0 && m.v_eq_ml < 50) {
    samples.push(m.v_eq_ml - 0.15, m.v_eq_ml - 0.03, m.v_eq_ml, m.v_eq_ml + 0.03, m.v_eq_ml + 0.15);
  }
  samples.sort((a, b) => a - b);
  samples.forEach((v, idx) => {
    const { ph } = calculatePh(v, ca);
    const sx = toX(v);
    const sy = toY(ph);
    if (idx === 0) ctx.moveTo(sx, sy);
    else ctx.lineTo(sx, sy);
  });
  ctx.stroke();

  // Điểm đo hiện tại trên đường cong
  const curX = toX(vb);
  const curY = toY(m.ph_value);
  ctx.fillStyle = theme.danger;
  ctx.beginPath();
  ctx.arc(curX, curY, 6, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = theme.bg;
  ctx.lineWidth = 2;
  ctx.stroke();

  ctx.font = 'bold 11px "JetBrains Mono", monospace';
  ctx.fillStyle = theme.text;
  ctx.textAlign = curX > gx + gw - 120 ? 'right' : 'left';
  ctx.fillText(
    `(${vb.toFixed(1)} mL; pH ${m.ph_value.toFixed(2)})`,
    curX + (curX > gx + gw - 120 ? -10 : 10),
    Math.max(gy + 14, curY - 10)
  );
}
