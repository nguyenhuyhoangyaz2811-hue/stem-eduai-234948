/**
 * Engine 7 (ENG): Cổng Logic Số & Bảng Chân trị (LOGIC_CIRCUIT)
 * Hỗ trợ đầy đủ 6 cổng chuẩn kỹ thuật số: AND, OR, XOR, NOT, NAND, NOR.
 * Cho phép nhấp trực tiếp lên công tắc A, B ngay trên Canvas hoặc thanh điều khiển.
 */

export function evalGate(gate, a, b) {
  const g = String(gate || 'AND').toUpperCase();
  const ba = a ? 1 : 0;
  const bb = b ? 1 : 0;
  switch (g) {
    case 'OR':
      return ba | bb;
    case 'XOR':
      return ba ^ bb;
    case 'NOT':
      return ba ? 0 : 1;
    case 'NAND':
      return ba & bb ? 0 : 1;
    case 'NOR':
      return ba | bb ? 0 : 1;
    case 'AND':
    default:
      return ba & bb;
  }
}

const GATE_FORMULAS = {
  AND: 'Y = A · B',
  OR: 'Y = A + B',
  XOR: 'Y = A ⊕ B',
  NOT: 'Y = Ā',
  NAND: 'Y = ¬(A · B)',
  NOR: 'Y = ¬(A + B)',
};

export function createInitialState() {
  return { pulse: 0 };
}

export function step(state, _params, dt) {
  state.pulse = (state.pulse + dt * 2.2) % 1;
  return {};
}

export function onAction(action, state) {
  if (action === 'reset') state.pulse = 0;
}

export function onPointerDown(pos, _state, params, setParams) {
  // Nhấp trực tiếp lên nút công tắc A hoặc B trên Canvas
  const dA = Math.hypot(pos.x - 86, pos.y - 160);
  if (dA <= 28) {
    setParams((prev) => ({ ...prev, input_a: prev.input_a ? 0 : 1 }));
    return;
  }
  if (String(params.gate || 'AND').toUpperCase() !== 'NOT') {
    const dB = Math.hypot(pos.x - 86, pos.y - 252);
    if (dB <= 28) {
      setParams((prev) => ({ ...prev, input_b: prev.input_b ? 0 : 1 }));
    }
  }
}

export function computeMetrics(params) {
  const gate = String(params.gate || 'AND').toUpperCase();
  const a = Number(params.input_a ?? 1) ? 1 : 0;
  const b = Number(params.input_b ?? 0) ? 1 : 0;
  const y = evalGate(gate, a, b);
  return {
    gate,
    input_a: a,
    input_b: b,
    led_output: y,
    formula: GATE_FORMULAS[gate] || 'Y = A · B',
  };
}

function drawGateSymbol(ctx, gate, cx, cy, theme) {
  ctx.save();
  ctx.fillStyle = theme.surface;
  ctx.strokeStyle = theme.text;
  ctx.lineWidth = 2.4;

  const isNegated = gate === 'NOT' || gate === 'NAND' || gate === 'NOR';
  ctx.beginPath();

  if (gate === 'NOT') {
    ctx.moveTo(cx - 40, cy - 36);
    ctx.lineTo(cx + 32, cy);
    ctx.lineTo(cx - 40, cy + 36);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
  } else if (gate === 'AND' || gate === 'NAND') {
    ctx.moveTo(cx - 46, cy - 40);
    ctx.lineTo(cx - 4, cy - 40);
    ctx.arc(cx - 4, cy, 40, -Math.PI / 2, Math.PI / 2);
    ctx.lineTo(cx - 46, cy + 40);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
  } else {
    // OR / NOR / XOR
    ctx.moveTo(cx - 46, cy - 40);
    ctx.quadraticCurveTo(cx + 8, cy - 38, cx + 38, cy);
    ctx.quadraticCurveTo(cx + 8, cy + 38, cx - 46, cy + 40);
    ctx.quadraticCurveTo(cx - 24, cy, cx - 46, cy - 40);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    if (gate === 'XOR') {
      ctx.beginPath();
      ctx.moveTo(cx - 56, cy - 38);
      ctx.quadraticCurveTo(cx - 34, cy, cx - 56, cy + 38);
      ctx.stroke();
    }
  }

  if (isNegated) {
    ctx.fillStyle = theme.bg;
    ctx.beginPath();
    ctx.arc(cx + 42, cy, 7, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  }

  ctx.fillStyle = theme.text;
  ctx.font = 'bold 13px "JetBrains Mono", monospace';
  ctx.textAlign = 'center';
  ctx.fillText(gate, cx - 8, cy + 5);
  ctx.restore();
}

export function draw(ctx, w, h, params, state, theme) {
  ctx.fillStyle = theme.bg;
  ctx.fillRect(0, 0, w, h);

  const m = computeMetrics(params);
  const isUnary = m.gate === 'NOT';
  const gateX = 248;
  const gateY = 206;

  // Tiêu đề công thức Boole
  ctx.fillStyle = theme.text;
  ctx.font = 'bold 14px "Be Vietnam Pro", sans-serif';
  ctx.textAlign = 'left';
  ctx.fillText(`Cổng ${m.gate}  ·  ${m.formula}`, 28, 36);
  ctx.fillStyle = theme.muted;
  ctx.font = '11px "Be Vietnam Pro", sans-serif';
  ctx.fillText('Nhấp trực tiếp nút A / B trên mạch hoặc dùng bảng điều khiển bên phải', 28, 56);

  const wireColor = (bit) => (bit ? theme.accent : theme.border);

  // Dây ngõ vào A
  ctx.strokeStyle = wireColor(m.input_a);
  ctx.lineWidth = m.input_a ? 3.5 : 2;
  ctx.beginPath();
  ctx.moveTo(114, isUnary ? gateY : 160);
  ctx.lineTo(166, isUnary ? gateY : 160);
  ctx.lineTo(166, isUnary ? gateY : gateY - 18);
  ctx.lineTo(gateX - 42, isUnary ? gateY : gateY - 18);
  ctx.stroke();

  // Dây ngõ vào B (ẩn với cổng NOT)
  if (!isUnary) {
    ctx.strokeStyle = wireColor(m.input_b);
    ctx.lineWidth = m.input_b ? 3.5 : 2;
    ctx.beginPath();
    ctx.moveTo(114, 252);
    ctx.lineTo(166, 252);
    ctx.lineTo(166, gateY + 18);
    ctx.lineTo(gateX - 42, gateY + 18);
    ctx.stroke();
  }

  // Dây ngõ ra Y
  const outStartX = m.gate === 'NOT' || m.gate === 'NAND' || m.gate === 'NOR' ? gateX + 49 : gateX + 38;
  ctx.strokeStyle = wireColor(m.led_output);
  ctx.lineWidth = m.led_output ? 3.8 : 2;
  ctx.beginPath();
  ctx.moveTo(outStartX, gateY);
  ctx.lineTo(392, gateY);
  ctx.stroke();

  // Hạt tín hiệu chạy trên dây mức HIGH (1)
  if (m.led_output) {
    const px = outStartX + state.pulse * (392 - outStartX - 18);
    ctx.fillStyle = theme.success;
    ctx.beginPath();
    ctx.arc(px, gateY, 4, 0, Math.PI * 2);
    ctx.fill();
  }

  // Công tắc A & B
  const drawSwitch = (label, val, cx, cy) => {
    ctx.fillStyle = val ? theme.accent : theme.surface;
    ctx.strokeStyle = val ? theme.accent : theme.border;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.roundRect(cx - 28, cy - 24, 56, 48, 8);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = val ? '#FFFFFF' : theme.text;
    ctx.font = 'bold 14px "JetBrains Mono", monospace';
    ctx.textAlign = 'center';
    ctx.fillText(`${label}=${val}`, cx, cy + 5);
  };

  drawSwitch('A', m.input_a, 86, isUnary ? gateY : 160);
  if (!isUnary) {
    drawSwitch('B', m.input_b, 86, 252);
  }

  // Ký hiệu cổng logic IEEE
  drawGateSymbol(ctx, m.gate, gateX, gateY, theme);

  // Đèn LED ngõ ra Y
  const ledX = 422;
  ctx.fillStyle = m.led_output ? theme.success : theme.surface;
  ctx.strokeStyle = m.led_output ? theme.success : theme.border;
  ctx.lineWidth = 2.4;
  ctx.beginPath();
  ctx.arc(ledX, gateY, 26, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = m.led_output ? '#FFFFFF' : theme.muted;
  ctx.font = 'bold 14px "JetBrains Mono", monospace';
  ctx.textAlign = 'center';
  ctx.fillText(`Y=${m.led_output}`, ledX, gateY + 5);

  ctx.fillStyle = m.led_output ? theme.success : theme.muted;
  ctx.font = '11px "Be Vietnam Pro", sans-serif';
  ctx.fillText(m.led_output ? 'Mức CAO (1)' : 'Mức THẤP (0)', ledX, gateY + 46);

  // Bảng chân trị trực quan bên phải
  const tblX = 492;
  const tblY = 74;
  const tblW = w - tblX - 24;
  const rows = isUnary
    ? [
        [0, '-', evalGate(m.gate, 0, 0)],
        [1, '-', evalGate(m.gate, 1, 0)],
      ]
    : [
        [0, 0, evalGate(m.gate, 0, 0)],
        [0, 1, evalGate(m.gate, 0, 1)],
        [1, 0, evalGate(m.gate, 1, 0)],
        [1, 1, evalGate(m.gate, 1, 1)],
      ];

  const rowH = 38;
  const tblH = 56 + rows.length * rowH + 14;
  ctx.fillStyle = theme.surface;
  ctx.strokeStyle = theme.border;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.roundRect(tblX, tblY, tblW, tblH, 8);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = theme.text;
  ctx.font = 'bold 12px "Be Vietnam Pro", sans-serif';
  ctx.textAlign = 'left';
  ctx.fillText('Bảng chân trị (Truth Table)', tblX + 14, tblY + 24);

  const colXs = [tblX + 42, tblX + 114, tblX + 190];
  ctx.fillStyle = theme.muted;
  ctx.font = 'bold 11px "JetBrains Mono", monospace';
  ctx.textAlign = 'center';
  ctx.fillText('A', colXs[0], tblY + 46);
  ctx.fillText('B', colXs[1], tblY + 46);
  ctx.fillText('Y', colXs[2], tblY + 46);

  rows.forEach((r, idx) => {
    const ry = tblY + 56 + idx * rowH;
    const isActive = isUnary
      ? r[0] === m.input_a
      : r[0] === m.input_a && r[1] === m.input_b;

    if (isActive) {
      ctx.fillStyle = theme.isDark ? 'rgba(45, 212, 191, 0.16)' : 'rgba(13, 122, 111, 0.12)';
      ctx.beginPath();
      ctx.roundRect(tblX + 10, ry + 4, tblW - 20, rowH - 6, 5);
      ctx.fill();
    }

    ctx.font = `${isActive ? 'bold ' : ''}13px "JetBrains Mono", monospace`;
    ctx.fillStyle = isActive ? theme.accent : theme.text;
    ctx.fillText(String(r[0]), colXs[0], ry + 25);
    ctx.fillText(String(r[1]), colXs[1], ry + 25);
    ctx.fillStyle = r[2] === 1 ? theme.success : theme.muted;
    ctx.fillText(String(r[2]), colXs[2], ry + 25);
  });
}
