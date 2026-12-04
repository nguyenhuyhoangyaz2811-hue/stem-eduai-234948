/**
 * Engine 9 (ENG): Quang hình học — Thấu kính Hội tụ & Phân kỳ (OPTICS_LENS)
 * Áp dụng 1/f = 1/d + 1/d' và độ phóng đại k = -d'/d.
 * Bảo vệ tuyệt đối trường hợp d = f (ảnh ở vô cực) và f = 0, không bao giờ phát sinh NaN/Infinity.
 */

export function createInitialState() {
  return { rayPulse: 0 };
}

export function step(state, _params, dt) {
  state.rayPulse = (state.rayPulse + dt * 0.8) % 1;
  return {};
}

export function onAction(action, state) {
  if (action === 'reset') state.rayPulse = 0;
}

export function computeMetrics(params) {
  const fRaw = Number(params.focal_cm ?? 12);
  const f = Math.abs(fRaw) < 0.5 ? (fRaw >= 0 ? 1 : -1) : fRaw;
  const d = Math.max(5, Number(params.object_dist_cm ?? 24));
  const hObj = Math.max(1, Number(params.object_height_cm ?? 5));

  const lensKind = f > 0 ? 'Thấu kính hội tụ (f > 0)' : 'Thấu kính phân kỳ (f < 0)';
  if (Math.abs(d - f) < 0.08) {
    return {
      lens_kind: lensKind,
      d_prime_cm: 'Vô cực',
      magnification_k: '∞',
      image_height_cm: '∞',
      image_nature: 'Ảnh ở vô cực (d = f)',
      is_infinity: true,
    };
  }

  const dPrime = (d * f) / (d - f);
  const k = -dPrime / d;
  const hImg = k * hObj;

  let nature = 'Ảnh thật, ngược chiều';
  if (dPrime < 0) {
    nature = 'Ảnh ảo, cùng chiều';
  }
  if (Math.abs(Math.abs(k) - 1) < 0.03) {
    nature += ', cao bằng vật';
  } else if (Math.abs(k) > 1) {
    nature += ', lớn hơn vật';
  } else {
    nature += ', nhỏ hơn vật';
  }

  return {
    lens_kind: lensKind,
    d_prime_cm: Number(dPrime.toFixed(2)),
    magnification_k: Number(k.toFixed(2)),
    image_height_cm: Number(hImg.toFixed(2)),
    image_nature: nature,
    is_infinity: false,
  };
}

function drawArrow(ctx, x, yBase, yTip, color, label, dashed = false) {
  ctx.save();
  ctx.strokeStyle = color;
  ctx.fillStyle = color;
  ctx.lineWidth = 2.6;
  if (dashed) ctx.setLineDash([5, 4]);
  ctx.beginPath();
  ctx.moveTo(x, yBase);
  ctx.lineTo(x, yTip);
  ctx.stroke();
  ctx.setLineDash([]);

  const dir = yTip < yBase ? -1 : 1;
  ctx.beginPath();
  ctx.moveTo(x, yTip);
  ctx.lineTo(x - 5.5, yTip - dir * 10);
  ctx.lineTo(x + 5.5, yTip - dir * 10);
  ctx.closePath();
  ctx.fill();

  ctx.font = 'bold 11px "JetBrains Mono", monospace';
  ctx.textAlign = 'center';
  ctx.fillText(label, x, yTip + (dir < 0 ? -10 : 18));
  ctx.restore();
}

export function draw(ctx, w, h, params, _state, theme) {
  ctx.fillStyle = theme.bg;
  ctx.fillRect(0, 0, w, h);

  const fRaw = Number(params.focal_cm ?? 12);
  const f = Math.abs(fRaw) < 0.5 ? (fRaw >= 0 ? 1 : -1) : fRaw;
  const d = Math.max(5, Number(params.object_dist_cm ?? 24));
  const hObj = Math.max(1, Number(params.object_height_cm ?? 5));
  const m = computeMetrics(params);

  const cx = w * 0.5;
  const cy = h * 0.54;
  // Tỉ lệ 6 px/cm ngang (phủ ±62 cm), 12 px/cm dọc
  const pxPerCmX = 5.8;
  const pxPerCmY = 12.5;

  const toX = (cm) => cx + cm * pxPerCmX;
  const toY = (cm) => cy - cm * pxPerCmY;

  // Tiêu đề quang học
  ctx.fillStyle = theme.text;
  ctx.font = 'bold 13px "Be Vietnam Pro", sans-serif';
  ctx.textAlign = 'left';
  ctx.fillText(`${m.lens_kind}  ·  ${m.image_nature}`, 24, 30);

  ctx.font = '11px "JetBrains Mono", monospace';
  ctx.fillStyle = theme.muted;
  ctx.textAlign = 'right';
  ctx.fillText(`f = ${f} cm · d = ${d} cm · d' = ${m.d_prime_cm} cm · k = ${m.magnification_k}`, w - 24, 30);

  // Lưới thước ngang mờ
  ctx.strokeStyle = theme.grid;
  ctx.lineWidth = 1;
  for (let cm = -60; cm <= 60; cm += 10) {
    const gx = toX(cm);
    ctx.beginPath();
    ctx.moveTo(gx, 48);
    ctx.lineTo(gx, h - 32);
    ctx.stroke();
  }

  // Trục chính quang học
  ctx.strokeStyle = theme.axis;
  ctx.lineWidth = 1.6;
  ctx.beginPath();
  ctx.moveTo(20, cy);
  ctx.lineTo(w - 20, cy);
  ctx.stroke();

  // Vẽ hình thấu kính (Hội tụ lồi 2 mặt / Phân kỳ lõm 2 mặt)
  const lensTop = cy - 135;
  const lensBot = cy + 135;
  ctx.save();
  ctx.fillStyle = theme.isDark ? 'rgba(56, 189, 248, 0.14)' : 'rgba(2, 132, 199, 0.12)';
  ctx.strokeStyle = theme.primary;
  ctx.lineWidth = 2.2;
  ctx.beginPath();
  if (f > 0) {
    ctx.moveTo(cx, lensTop);
    ctx.quadraticCurveTo(cx + 20, cy, cx, lensBot);
    ctx.quadraticCurveTo(cx - 20, cy, cx, lensTop);
  } else {
    ctx.moveTo(cx - 14, lensTop);
    ctx.lineTo(cx + 14, lensTop);
    ctx.quadraticCurveTo(cx + 4, cy, cx + 14, lensBot);
    ctx.lineTo(cx - 14, lensBot);
    ctx.quadraticCurveTo(cx - 4, cy, cx - 14, lensTop);
  }
  ctx.fill();
  ctx.stroke();
  ctx.restore();

  // Đánh dấu Quang tâm O và tiêu điểm F, F', 2F, 2F'
  const marks = [
    { cm: -Math.abs(f), label: f > 0 ? 'F' : "F'" },
    { cm: Math.abs(f), label: f > 0 ? "F'" : 'F' },
    { cm: -2 * Math.abs(f), label: '2F' },
    { cm: 2 * Math.abs(f), label: "2F'" },
  ];
  marks.forEach((mk) => {
    const mx = toX(mk.cm);
    if (mx > 24 && mx < w - 24) {
      ctx.fillStyle = theme.amber;
      ctx.beginPath();
      ctx.arc(mx, cy, 4, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = theme.muted;
      ctx.font = 'bold 11px "JetBrains Mono", monospace';
      ctx.textAlign = 'center';
      ctx.fillText(mk.label, mx, cy + 18);
    }
  });

  ctx.fillStyle = theme.text;
  ctx.font = 'bold 11px "JetBrains Mono", monospace';
  ctx.textAlign = 'center';
  ctx.fillText('O', cx + 12, cy + 16);

  // Tọa độ vật sáng AB (đặt bên trái thấu kính tại x = -d)
  const objX = toX(-d);
  const objTipY = toY(hObj);

  // Vẽ 3 tia sáng đặc biệt xuất phát từ đỉnh B(-d, hObj)
  const drawRay = (x1, y1, x2, y2, color, dashed = false) => {
    ctx.save();
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.7;
    if (dashed) ctx.setLineDash([5, 4]);
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();
    ctx.restore();
  };

  // Tia 1: Song song trục chính -> đi qua tiêu điểm ảnh F' (hoặc đường kéo dài qua F' với TK phân kỳ)
  const hit1Y = objTipY;
  drawRay(objX, objTipY, cx, hit1Y, theme.amber);
  const fpX = toX(f); // f > 0: bên phải; f < 0: bên trái
  const slope1 = (cy - hit1Y) / (fpX - cx);
  const end1X = w - 20;
  const end1Y = hit1Y + slope1 * (end1X - cx);
  drawRay(cx, hit1Y, end1X, end1Y, theme.amber);
  if (f < 0 || (!m.is_infinity && m.d_prime_cm < 0)) {
    const backX = 24;
    const backY = hit1Y + slope1 * (backX - cx);
    drawRay(cx, hit1Y, backX, backY, theme.amber, true);
  }

  // Tia 2: Đi qua quang tâm O truyền thẳng
  const slope2 = (cy - objTipY) / (cx - objX);
  const end2X = w - 20;
  const end2Y = cy + slope2 * (end2X - cx);
  drawRay(objX, objTipY, end2X, end2Y, theme.accent);
  if (!m.is_infinity && m.d_prime_cm < 0) {
    const back2X = 24;
    const back2Y = cy + slope2 * (back2X - cx);
    drawRay(objX, objTipY, back2X, back2Y, theme.accent, true);
  }

  // Tia 3: Hướng qua tiêu điểm vật F -> ló ra song song trục chính
  if (!m.is_infinity && typeof m.image_height_cm === 'number') {
    const imgClampedH = Math.max(-13, Math.min(13, m.image_height_cm));
    const hit3Y = toY(imgClampedH);
    drawRay(objX, objTipY, cx, hit3Y, theme.primary);
    drawRay(cx, hit3Y, w - 20, hit3Y, theme.primary);
    if (m.d_prime_cm < 0) {
      drawRay(cx, hit3Y, 24, hit3Y, theme.primary, true);
    }
  }

  // Vật sáng AB
  drawArrow(ctx, objX, cy, objTipY, theme.accent, 'Vật AB', false);

  // Ảnh A'B' (nếu không ở vô cực và nằm trong khung hiển thị)
  if (!m.is_infinity && typeof m.d_prime_cm === 'number') {
    const imgX = toX(m.d_prime_cm);
    const imgTipY = toY(Math.max(-13, Math.min(13, m.image_height_cm)));
    if (imgX >= 20 && imgX <= w - 20) {
      const isVirtual = m.d_prime_cm < 0;
      drawArrow(
        ctx,
        imgX,
        cy,
        imgTipY,
        isVirtual ? theme.primary : theme.danger,
        isVirtual ? "Ảnh ảo A'B'" : "Ảnh thật A'B'",
        isVirtual
      );
    } else {
      ctx.fillStyle = theme.muted;
      ctx.font = '11px "JetBrains Mono", monospace';
      ctx.textAlign = 'center';
      ctx.fillText(`Ảnh ở ngoài khung nhìn (d' = ${m.d_prime_cm} cm)`, w / 2, h - 14);
    }
  } else {
    ctx.fillStyle = theme.amber;
    ctx.font = 'bold 12px "Be Vietnam Pro", sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('Các tia ló song song nhau → Ảnh hiện ở vô cực (d = f)', w / 2, h - 14);
  }
}
