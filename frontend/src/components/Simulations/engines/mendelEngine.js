/**
 * Engine 13 (BIOLOGY): Thí nghiệm Di truyền Mendel & Bảng Punnett (MENDEL_GENETICS)
 * Trực quan hóa sơ đồ bảng Punnett 2×2, mô phỏng thụ phấn ngẫu nhiên N cá thể đời con
 * và so sánh tỷ lệ kiểu hình thực nghiệm với lý thuyết bằng kiểm định Chi-square χ².
 */

function gametesOf(geno) {
  const g = String(geno || 'Aa');
  if (g === 'AA') return ['A', 'A'];
  if (g === 'aa') return ['a', 'a'];
  return ['A', 'a'];
}

function combineAlleles(a, b) {
  if (a === 'A' && b === 'A') return 'AA';
  if (a === 'a' && b === 'a') return 'aa';
  return 'Aa';
}

function runSample(p1, p2, sampleSize, seed) {
  const g1 = gametesOf(p1);
  const g2 = gametesOf(p2);
  const outcomes = [
    combineAlleles(g1[0], g2[0]),
    combineAlleles(g1[0], g2[1]),
    combineAlleles(g1[1], g2[0]),
    combineAlleles(g1[1], g2[1]),
  ];

  // PRNG tuyến tính xác định giúp học sinh quan sát phân bố xác suất nhất quán
  let x = (seed * 1103515245 + 12345) % 2147483647;
  let dom = 0;
  let rec = 0;
  const counts = { AA: 0, Aa: 0, aa: 0 };
  const n = Math.max(20, Math.min(400, Math.round(sampleSize)));
  for (let i = 0; i < n; i += 1) {
    x = (x * 1103515245 + 12345) % 2147483647;
    const pick = outcomes[Math.floor((x / 2147483647) * 4) % 4];
    counts[pick] += 1;
    if (pick === 'aa') rec += 1;
    else dom += 1;
  }

  return { outcomes, counts, dom, rec, n };
}

export function createInitialState(params) {
  const p1 = String(params.parent1_geno || 'Aa');
  const p2 = String(params.parent2_geno || 'Aa');
  const size = Number(params.sample_size ?? 120);
  const seed = 42;
  const sim = runSample(p1, p2, size, seed);
  return {
    seed,
    ...sim,
    revealed: 0,
    lastKey: `${p1}:${p2}:${size}`,
  };
}

function syncIfChanged(state, params) {
  const p1 = String(params.parent1_geno || 'Aa');
  const p2 = String(params.parent2_geno || 'Aa');
  const size = Number(params.sample_size ?? 120);
  const key = `${p1}:${p2}:${size}`;
  if (state.lastKey !== key) {
    const sim = runSample(p1, p2, size, state.seed);
    Object.assign(state, sim, { revealed: 0, lastKey: key });
  }
}

export function onAction(action, state, params) {
  syncIfChanged(state, params);
  if (action === 'reset') {
    state.revealed = 0;
  } else if (action === 'resample') {
    state.seed += 17;
    const sim = runSample(
      String(params.parent1_geno || 'Aa'),
      String(params.parent2_geno || 'Aa'),
      Number(params.sample_size ?? 120),
      state.seed
    );
    Object.assign(state, sim, { revealed: 0 });
  }
}

export function step(state, params, dt) {
  syncIfChanged(state, params);
  if (state.revealed < state.n) {
    state.revealed = Math.min(state.n, state.revealed + Math.max(1, Math.round(dt * state.n * 1.1)));
    return {};
  }
  return { finished: true };
}

export function computeMetrics(params, state) {
  const p1 = String(params.parent1_geno || 'Aa');
  const p2 = String(params.parent2_geno || 'Aa');
  const n = Math.max(20, Math.min(400, Math.round(Number(params.sample_size ?? 120))));

  const g1 = gametesOf(p1);
  const g2 = gametesOf(p2);
  const cells = [
    combineAlleles(g1[0], g2[0]),
    combineAlleles(g1[0], g2[1]),
    combineAlleles(g1[1], g2[0]),
    combineAlleles(g1[1], g2[1]),
  ];
  const theoDomPct = (cells.filter((c) => c !== 'aa').length / 4) * 100;
  const theoRecPct = 100 - theoDomPct;

  const domObs = state ? state.dom : Math.round((theoDomPct / 100) * n);
  const recObs = state ? state.rec : n - domObs;
  const obsDomPct = (domObs / n) * 100;
  const obsRecPct = (recObs / n) * 100;

  const expDom = (theoDomPct / 100) * n;
  const expRec = (theoRecPct / 100) * n;
  let chiSq = 0;
  if (expDom > 0) chiSq += ((domObs - expDom) ** 2) / expDom;
  if (expRec > 0) chiSq += ((recObs - expRec) ** 2) / expRec;

  return {
    cross_label: `${p1} × ${p2}`,
    theo_dom_pct: Number(theoDomPct.toFixed(1)),
    obs_dom_pct: Number(obsDomPct.toFixed(1)),
    obs_rec_pct: Number(obsRecPct.toFixed(1)),
    chi_square: Number(chiSq.toFixed(3)),
    dominant_count: domObs,
    recessive_count: recObs,
  };
}

export function draw(ctx, w, h, params, state, theme) {
  syncIfChanged(state, params);
  ctx.fillStyle = theme.bg;
  ctx.fillRect(0, 0, w, h);

  const p1 = String(params.parent1_geno || 'Aa');
  const p2 = String(params.parent2_geno || 'Aa');
  const g1 = gametesOf(p1);
  const g2 = gametesOf(p2);
  const m = computeMetrics(params, state);

  // Tiêu đề trên cùng
  ctx.fillStyle = theme.text;
  ctx.font = 'bold 13px "Be Vietnam Pro", sans-serif';
  ctx.textAlign = 'left';
  ctx.fillText(`Phép lai Mendel: ${p1} (Bố) × ${p2} (Mẹ)  ·  Cỡ mẫu N = ${state.n} hạt đậu`, 24, 30);

  // Nửa trái: Bảng Punnett 2×2 sắc nét
  const px = 48;
  const py = 72;
  const cell = 112;

  ctx.fillStyle = theme.muted;
  ctx.font = 'bold 12px "JetBrains Mono", monospace';
  ctx.textAlign = 'center';
  ctx.fillText(`Giao tử Mẹ (${p2})`, px + 44 + cell, py - 24);
  ctx.fillText(g2[0], px + 44 + cell * 0.5, py - 6);
  ctx.fillText(g2[1], px + 44 + cell * 1.5, py - 6);

  ctx.fillText(g1[0], px + 20, py + cell * 0.5 + 5);
  ctx.fillText(g1[1], px + 20, py + cell * 1.5 + 5);

  const domFill = theme.isDark ? 'rgba(234, 179, 8, 0.2)' : '#FEF9C3';
  const recFill = theme.isDark ? 'rgba(22, 163, 74, 0.22)' : '#DCFCE7';
  const domDot = '#CA8A04';
  const recDot = '#16A34A';

  for (let r = 0; r < 2; r += 1) {
    for (let c = 0; c < 2; c += 1) {
      const geno = combineAlleles(g1[r], g2[c]);
      const isDom = geno !== 'aa';
      const x = px + 44 + c * cell;
      const y = py + r * cell;

      ctx.fillStyle = isDom ? domFill : recFill;
      ctx.strokeStyle = theme.border;
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.roundRect(x + 3, y + 3, cell - 6, cell - 6, 8);
      ctx.fill();
      ctx.stroke();

      // Vẽ biểu tượng hạt đậu tròn
      ctx.fillStyle = isDom ? domDot : recDot;
      ctx.beginPath();
      ctx.arc(x + cell / 2, y + 40, 17, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = '#FFFFFF';
      ctx.font = 'bold 13px "JetBrains Mono", monospace';
      ctx.fillText(geno, x + cell / 2, y + 45);

      ctx.fillStyle = theme.text;
      ctx.font = '11px "Be Vietnam Pro", sans-serif';
      ctx.fillText(isDom ? 'Hạt vàng (Trội)' : 'Hạt xanh (Lặn)', x + cell / 2, y + 80);
      ctx.fillStyle = theme.muted;
      ctx.font = '10.5px "JetBrains Mono", monospace';
      ctx.fillText('25%', x + cell / 2, y + 97);
    }
  }

  // Tóm tắt tỷ lệ kiểu gen dưới bảng Punnett
  ctx.textAlign = 'left';
  ctx.fillStyle = theme.muted;
  ctx.font = '11.5px "JetBrains Mono", monospace';
  ctx.fillText(
    `Kiểu gen mẫu: AA=${state.counts.AA} · Aa=${state.counts.Aa} · aa=${state.counts.aa}`,
    px + 42,
    py + cell * 2 + 28
  );

  // Nửa phải: Biểu đồ so sánh Lý thuyết vs Thực nghiệm
  const rx = 344;
  const ry = 56;
  const rw = w - rx - 24;
  const rh = h - 84;

  ctx.fillStyle = theme.surface;
  ctx.strokeStyle = theme.border;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.roundRect(rx, ry, rw, rh, 10);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = theme.text;
  ctx.font = 'bold 12.5px "Be Vietnam Pro", sans-serif';
  ctx.fillText('So sánh Kiểu hình: Lý thuyết vs Thực nghiệm (%)', rx + 16, ry + 26);

  const ratio = state.n > 0 ? state.revealed / state.n : 1;
  const curDomPct = m.obs_dom_pct * ratio;
  const curRecPct = m.obs_rec_pct * ratio;

  const baseY = ry + rh - 68;
  const maxH = rh - 135;
  const bars = [
    { label: 'Trội (LT)', pct: m.theo_dom_pct, color: '#EAB308', dashed: true },
    { label: 'Trội (TN)', pct: curDomPct, color: '#CA8A04', dashed: false },
    { label: 'Lặn (LT)', pct: 100 - m.theo_dom_pct, color: '#4ADE80', dashed: true },
    { label: 'Lặn (TN)', pct: curRecPct, color: '#16A34A', dashed: false },
  ];

  const barW = 58;
  const gap = (rw - 36 - bars.length * barW) / (bars.length + 1);

  bars.forEach((b, idx) => {
    const bx = rx + 18 + gap + idx * (barW + gap);
    const bh = Math.max(3, (b.pct / 100) * maxH);
    ctx.fillStyle = b.color;
    ctx.globalAlpha = b.dashed ? 0.45 : 0.92;
    ctx.beginPath();
    ctx.roundRect(bx, baseY - bh, barW, bh, [5, 5, 0, 0]);
    ctx.fill();
    ctx.globalAlpha = 1;

    ctx.fillStyle = theme.text;
    ctx.font = 'bold 11px "JetBrains Mono", monospace';
    ctx.textAlign = 'center';
    ctx.fillText(`${b.pct.toFixed(1)}%`, bx + barW / 2, baseY - bh - 7);
    ctx.fillStyle = theme.muted;
    ctx.font = '10.5px "Be Vietnam Pro", sans-serif';
    ctx.fillText(b.label, bx + barW / 2, baseY + 18);
  });

  // Chỉ số Chi-square kiểm định thống kê
  ctx.textAlign = 'left';
  ctx.font = '11.5px "JetBrains Mono", monospace';
  ctx.fillStyle = m.chi_square <= 3.84 ? theme.success : theme.amber;
  ctx.fillText(
    `Kiểm định Chi-square χ² = ${m.chi_square}  (${m.chi_square <= 3.84 ? 'Phù hợp lý thuyết, p > 0.05' : 'Độ lệch lớn — thử tăng cỡ mẫu N'})`,
    rx + 16,
    ry + rh - 18
  );
}
