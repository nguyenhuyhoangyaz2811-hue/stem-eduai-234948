/**
 * Engine 19 (APPLIED_MATH): Bảng Galton & Phân phối Chuẩn Gauss (PROBABILITY_GALTON)
 * Mô phỏng hàng trăm viên bi nảy qua lưới chốt tam giác và vẽ chồng đường cong lý thuyết Nhị thức B(n, p)
 * để trực quan hóa Định luật Số lớn & Định lý Giới hạn Trung tâm.
 */

function binomProb(n, k, p) {
  let coeff = 1;
  for (let i = 1; i <= k; i += 1) {
    coeff = (coeff * (n - i + 1)) / i;
  }
  return coeff * Math.pow(p, k) * Math.pow(1 - p, n - k);
}

export function createInitialState(params) {
  const rows = Math.max(6, Math.min(14, Math.round(Number(params.rows ?? 10))));
  return {
    rows,
    probRight: Number(params.prob_right ?? 0.5),
    bins: new Array(rows + 1).fill(0),
    balls: [],
    totalDropped: 0,
    spawnAccum: 0,
    rng: 1337,
  };
}

function nextRand(state) {
  state.rng = (state.rng * 1664525 + 1013904223) % 4294967296;
  return state.rng / 4294967296;
}

function resetBoard(state, params) {
  const rows = Math.max(6, Math.min(14, Math.round(Number(params.rows ?? 10))));
  state.rows = rows;
  state.probRight = Number(params.prob_right ?? 0.5);
  state.bins = new Array(rows + 1).fill(0);
  state.balls = [];
  state.totalDropped = 0;
  state.spawnAccum = 0;
}

export function onAction(action, state, params) {
  if (action === 'reset' || action === 'clear_bins') {
    resetBoard(state, params);
  } else if (action === 'drop_burst') {
    // Thả nhanh 60 viên bi tức thì để học sinh thấy nhanh đường cong hình chuông
    const p = Number(params.prob_right ?? 0.5);
    for (let i = 0; i < 60; i += 1) {
      let col = 0;
      for (let r = 0; r < state.rows; r += 1) {
        if (nextRand(state) < p) col += 1;
      }
      state.bins[col] += 1;
      state.totalDropped += 1;
    }
  }
}

export function step(state, params, dt) {
  const rows = Math.max(6, Math.min(14, Math.round(Number(params.rows ?? 10))));
  const p = Number(params.prob_right ?? 0.5);
  const rate = Math.max(1, Math.min(10, Number(params.drop_rate ?? 6)));

  if (rows !== state.rows || Math.abs(p - state.probRight) > 0.005) {
    resetBoard(state, params);
  }

  // Sinh bi mới rơi vào đỉnh lưới chốt
  state.spawnAccum += dt * rate * 3.5;
  while (state.spawnAccum >= 1 && state.balls.length < 48) {
    state.spawnAccum -= 1;
    state.balls.push({
      row: 0,
      col: 0,
      prog: 0,
      nextDir: nextRand(state) < p ? 1 : 0,
    });
  }

  // Cập nhật từng viên bi trượt qua các tầng chốt
  const speed = 3.2 + rate * 0.45;
  const remaining = [];
  for (const b of state.balls) {
    b.prog += dt * speed;
    if (b.prog >= 1) {
      b.prog -= 1;
      b.col += b.nextDir;
      b.row += 1;
      if (b.row >= state.rows) {
        state.bins[Math.min(state.rows, Math.max(0, b.col))] += 1;
        state.totalDropped += 1;
        continue;
      }
      b.nextDir = nextRand(state) < p ? 1 : 0;
    }
    remaining.push(b);
  }
  state.balls = remaining;
  return {};
}

export function computeMetrics(params, state) {
  const n = Math.max(6, Math.min(14, Math.round(Number(params.rows ?? 10))));
  const p = Number(params.prob_right ?? 0.5);
  const meanTheo = n * p;
  const stdTheo = Math.sqrt(n * p * (1 - p));

  const total = state?.totalDropped || 0;
  let meanObs = meanTheo;
  if (total > 0 && state?.bins) {
    let weighted = 0;
    state.bins.forEach((cnt, idx) => {
      weighted += cnt * idx;
    });
    meanObs = weighted / total;
  }

  return {
    total_balls: total,
    mean_obs: Number(meanObs.toFixed(2)),
    mean_theo: Number(meanTheo.toFixed(2)),
    std_theo: Number(stdTheo.toFixed(2)),
  };
}

export function draw(ctx, w, h, params, state, theme) {
  ctx.fillStyle = theme.bg;
  ctx.fillRect(0, 0, w, h);

  const n = state.rows;
  const p = state.probRight;
  const m = computeMetrics(params, state);

  const cx = w / 2;
  const pegTopY = 50;
  const pegAreaH = 185;
  const rowStepY = pegAreaH / n;
  const colStepX = Math.min(38, (w - 150) / (n + 1));

  // Tiêu đề góc trên
  ctx.fillStyle = theme.text;
  ctx.font = 'bold 13px "Be Vietnam Pro", sans-serif';
  ctx.textAlign = 'left';
  ctx.fillText(`Bảng Galton (${n} hàng chốt · p = ${p}) — Tổng bi đã rơi: ${m.total_balls}`, 24, 28);
  ctx.textAlign = 'right';
  ctx.font = '11.5px "JetBrains Mono", monospace';
  ctx.fillStyle = theme.muted;
  ctx.fillText(`μ lý thuyết = ${m.mean_theo} · σ = ${m.std_theo}`, w - 24, 28);

  // Vẽ lưới chốt hình tam giác
  ctx.fillStyle = theme.axis;
  for (let r = 0; r < n; r += 1) {
    for (let c = 0; c <= r; c += 1) {
      const px = cx + (c - r / 2) * colStepX;
      const py = pegTopY + r * rowStepY;
      ctx.beginPath();
      ctx.arc(px, py, 3.2, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  // Vẽ các viên bi đang nảy rơi
  ctx.fillStyle = theme.amber;
  for (const b of state.balls) {
    const x0 = cx + (b.col - b.row / 2) * colStepX;
    const y0 = pegTopY + b.row * rowStepY;
    const x1 = cx + (b.col + b.nextDir - (b.row + 1) / 2) * colStepX;
    const y1 = pegTopY + (b.row + 1) * rowStepY;
    const bx = x0 + (x1 - x0) * b.prog;
    const by = y0 + (y1 - y0) * b.prog - Math.sin(b.prog * Math.PI) * 5;
    ctx.beginPath();
    ctx.arc(bx, by, 4.2, 0, Math.PI * 2);
    ctx.fill();
  }

  // Biểu đồ cột các ống nghiệm phía dưới + Đường cong lý thuyết Chuẩn Gauss
  const baseY = h - 34;
  const maxBarH = h - pegTopY - pegAreaH - 64;
  const total = Math.max(1, state.totalDropped);
  const maxBinRatio = Math.max(
    0.26,
    ...state.bins.map((cnt) => cnt / total),
    ...Array.from({ length: n + 1 }, (_, k) => binomProb(n, k, p))
  );

  const barW = Math.max(14, colStepX - 6);
  for (let k = 0; k <= n; k += 1) {
    const bx = cx + (k - n / 2) * colStepX - barW / 2;
    const ratio = state.totalDropped > 0 ? state.bins[k] / state.totalDropped : 0;
    const bh = (ratio / maxBinRatio) * maxBarH;

    // Ống nghiệm rỗng
    ctx.strokeStyle = theme.grid;
    ctx.lineWidth = 1;
    ctx.strokeRect(bx, baseY - maxBarH, barW, maxBarH);

    // Cột bi thực nghiệm
    if (bh > 1) {
      ctx.fillStyle = theme.primary;
      ctx.globalAlpha = 0.78;
      ctx.beginPath();
      ctx.roundRect(bx + 1, baseY - bh, barW - 2, bh, [3, 3, 0, 0]);
      ctx.fill();
      ctx.globalAlpha = 1;
    }

    ctx.fillStyle = theme.muted;
    ctx.font = '10px "JetBrains Mono", monospace';
    ctx.textAlign = 'center';
    ctx.fillText(String(k), bx + barW / 2, baseY + 14);
  }

  // Chồng đường cong phân phối lý thuyết Nhị thức / Chuẩn Gauss lên biểu đồ cột
  ctx.strokeStyle = theme.accent;
  ctx.lineWidth = 2.6;
  ctx.beginPath();
  for (let k = 0; k <= n; k += 1) {
    const prob = binomProb(n, k, p);
    const sx = cx + (k - n / 2) * colStepX;
    const sy = baseY - (prob / maxBinRatio) * maxBarH;
    if (k === 0) ctx.moveTo(sx, sy);
    else ctx.lineTo(sx, sy);
  }
  ctx.stroke();

  // Điểm lý thuyết
  ctx.fillStyle = theme.accent;
  for (let k = 0; k <= n; k += 1) {
    const prob = binomProb(n, k, p);
    const sx = cx + (k - n / 2) * colStepX;
    const sy = baseY - (prob / maxBinRatio) * maxBarH;
    ctx.beginPath();
    ctx.arc(sx, sy, 3.2, 0, Math.PI * 2);
    ctx.fill();
  }
}
