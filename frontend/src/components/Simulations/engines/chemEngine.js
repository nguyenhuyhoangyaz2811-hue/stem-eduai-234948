/**
 * Engine 3 (SCI): Động học Hóa học & Va chạm Phân tử (CHEM_REACTION)
 * Áp dụng quy tắc Van't Hoff + Thuyết va chạm hiệu quả + Xúc tác hạ năng lượng hoạt hóa Ea.
 */

const CHAMBER = { x: 24, y: 36, w: 430, h: 350 };

function createParticles(count) {
  const arr = [];
  for (let i = 0; i < count; i += 1) {
    const angle = (i * 2.39996) % (Math.PI * 2);
    const speed = 55 + ((i * 37) % 50);
    arr.push({
      x: CHAMBER.x + 24 + ((i * 73) % (CHAMBER.w - 48)),
      y: CHAMBER.y + 24 + ((i * 53) % (CHAMBER.h - 48)),
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed,
      kind: i % 2 === 0 ? 'A' : 'B',
    });
  }
  return arr;
}

export function createInitialState(params) {
  const conc = Number(params.conc_m ?? 1.0);
  const targetCount = Math.max(12, Math.min(72, Math.round(conc * 14)));
  return {
    particles: createParticles(targetCount),
    flashes: [],
    effectiveCount: 0,
    totalCollisions: 0,
  };
}

export function onAction(action, state, params) {
  if (action === 'reset') {
    const conc = Number(params.conc_m ?? 1.0);
    const targetCount = Math.max(12, Math.min(72, Math.round(conc * 14)));
    state.particles = createParticles(targetCount);
    state.flashes = [];
    state.effectiveCount = 0;
    state.totalCollisions = 0;
  }
}

export function computeMetrics(params) {
  const temp = Number(params.temp_c ?? 25);
  const conc = Number(params.conc_m ?? 1.0);
  const cat = Number(params.catalyst ?? 0) >= 0.5 ? 1 : 0;

  // Hệ số nhiệt độ Van't Hoff γ = 2.0 + hiệu ứng xúc tác hạ Ea từ 65 kJ/mol xuống 38 kJ/mol
  const eaKj = cat ? 38 : 65;
  const vanthoff = Math.pow(2, (temp - 25) / 10);
  const catFactor = cat ? 2.4 : 1.0;
  const rateRel = vanthoff * conc * catFactor;

  const rawEff = 14 + (temp - 10) * 0.55 + conc * 6.5 + (cat ? 20 : 0);
  const effPct = Math.max(8, Math.min(98, rawEff));

  return {
    rate_rel: Number(rateRel.toFixed(2)),
    effective_collisions_pct: Number(effPct.toFixed(1)),
    ea_kj_mol: eaKj,
    catalyst_active: cat,
  };
}

export function step(state, params, dt) {
  const conc = Number(params.conc_m ?? 1.0);
  const temp = Number(params.temp_c ?? 25);
  const cat = Number(params.catalyst ?? 0) >= 0.5 ? 1 : 0;
  const targetCount = Math.max(12, Math.min(72, Math.round(conc * 14)));

  if (state.particles.length < targetCount) {
    const extra = createParticles(targetCount - state.particles.length);
    state.particles.push(...extra);
  } else if (state.particles.length > targetCount) {
    state.particles.length = targetCount;
  }

  // Tốc độ nhiệt tỉ lệ căn bậc hai nhiệt độ tuyệt đối
  const speedScale = Math.sqrt((temp + 273.15) / 298.15) * (0.7 + (temp - 10) / 90);
  const r = 6;
  const clampedDt = Math.min(dt, 0.04);

  for (const p of state.particles) {
    p.x += p.vx * speedScale * clampedDt;
    p.y += p.vy * speedScale * clampedDt;

    if (p.x - r < CHAMBER.x) {
      p.x = CHAMBER.x + r;
      p.vx = Math.abs(p.vx);
    } else if (p.x + r > CHAMBER.x + CHAMBER.w) {
      p.x = CHAMBER.x + CHAMBER.w - r;
      p.vx = -Math.abs(p.vx);
    }
    if (p.y - r < CHAMBER.y) {
      p.y = CHAMBER.y + r;
      p.vy = Math.abs(p.vy);
    } else if (p.y + r > CHAMBER.y + CHAMBER.h) {
      p.y = CHAMBER.y + CHAMBER.h - r;
      p.vy = -Math.abs(p.vy);
    }
  }

  // Kiểm tra va chạm cặp phân tử A-B
  const effProb = computeMetrics(params).effective_collisions_pct / 100;
  for (let i = 0; i < state.particles.length; i += 1) {
    for (let j = i + 1; j < state.particles.length; j += 1) {
      const a = state.particles[i];
      const b = state.particles[j];
      const dx = b.x - a.x;
      const dy = b.y - a.y;
      const distSq = dx * dx + dy * dy;
      const minD = r * 2;
      if (distSq > 0 && distSq < minD * minD) {
        const tmpVx = a.vx;
        const tmpVy = a.vy;
        a.vx = b.vx;
        a.vy = b.vy;
        b.vx = tmpVx;
        b.vy = tmpVy;

        const dist = Math.sqrt(distSq);
        const overlap = (minD - dist) * 0.55;
        const nx = dx / dist;
        const ny = dy / dist;
        a.x -= nx * overlap;
        a.y -= ny * overlap;
        b.x += nx * overlap;
        b.y += ny * overlap;

        state.totalCollisions += 1;
        if (a.kind !== b.kind && ((i + j + state.totalCollisions) % 100) / 100 < effProb) {
          state.effectiveCount += 1;
          state.flashes.push({
            x: (a.x + b.x) / 2,
            y: (a.y + b.y) / 2,
            life: 0.45,
            isCatalyzed: cat === 1,
          });
        }
      }
    }
  }

  state.flashes = state.flashes
    .map((f) => ({ ...f, life: f.life - clampedDt }))
    .filter((f) => f.life > 0)
    .slice(-24);
  return {};
}

export function draw(ctx, w, h, params, state, theme) {
  ctx.fillStyle = theme.bg;
  ctx.fillRect(0, 0, w, h);

  const metrics = computeMetrics(params);
  const cat = metrics.catalyst_active === 1;

  // Bình phản ứng
  ctx.fillStyle = theme.surface;
  ctx.strokeStyle = theme.border;
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.roundRect(CHAMBER.x, CHAMBER.y, CHAMBER.w, CHAMBER.h, 8);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = theme.text;
  ctx.font = 'bold 12px "Be Vietnam Pro", sans-serif';
  ctx.textAlign = 'left';
  ctx.fillText('Bình phản ứng: A + B → Sản phẩm', CHAMBER.x, CHAMBER.y - 10);

  // Vòng sáng va chạm hiệu quả
  for (const f of state.flashes) {
    const progress = 1 - f.life / 0.45;
    ctx.strokeStyle = f.isCatalyzed ? theme.success : theme.amber;
    ctx.globalAlpha = Math.max(0, f.life / 0.45);
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(f.x, f.y, 7 + progress * 14, 0, Math.PI * 2);
    ctx.stroke();
    ctx.globalAlpha = 1;
  }

  // Các phân tử chất phản ứng
  for (const p of state.particles) {
    ctx.fillStyle = p.kind === 'A' ? theme.accent : theme.amber;
    ctx.beginPath();
    ctx.arc(p.x, p.y, 6, 0, Math.PI * 2);
    ctx.fill();
  }

  // Giản đồ năng lượng hoạt hóa Ea ở cột phải
  const diagX = 474;
  const diagY = 36;
  const diagW = w - diagX - 20;
  const diagH = 350;

  ctx.fillStyle = theme.surface;
  ctx.strokeStyle = theme.border;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.roundRect(diagX, diagY, diagW, diagH, 8);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = theme.text;
  ctx.font = 'bold 12px "Be Vietnam Pro", sans-serif';
  ctx.fillText('Năng lượng hoạt hóa (Ea)', diagX + 14, diagY + 24);

  const axX = diagX + 28;
  const axBaseY = diagY + 215;
  const axW = diagW - 46;
  ctx.strokeStyle = theme.axis;
  ctx.lineWidth = 1.2;
  ctx.beginPath();
  ctx.moveTo(axX, diagY + 48);
  ctx.lineTo(axX, axBaseY);
  ctx.lineTo(axX + axW, axBaseY);
  ctx.stroke();

  // Đường cong không xúc tác (65 kJ/mol)
  ctx.save();
  ctx.strokeStyle = cat ? theme.muted : theme.danger;
  ctx.lineWidth = cat ? 1.5 : 2.5;
  if (cat) ctx.setLineDash([5, 4]);
  ctx.beginPath();
  ctx.moveTo(axX + 8, axBaseY - 45);
  ctx.bezierCurveTo(
    axX + axW * 0.28, axBaseY - 45,
    axX + axW * 0.34, diagY + 56,
    axX + axW * 0.5, diagY + 56
  );
  ctx.bezierCurveTo(
    axX + axW * 0.66, diagY + 56,
    axX + axW * 0.72, axBaseY - 18,
    axX + axW - 8, axBaseY - 18
  );
  ctx.stroke();
  ctx.restore();

  // Đường cong có xúc tác (38 kJ/mol)
  if (cat) {
    ctx.strokeStyle = theme.success;
    ctx.lineWidth = 2.6;
    ctx.beginPath();
    ctx.moveTo(axX + 8, axBaseY - 45);
    ctx.bezierCurveTo(
      axX + axW * 0.28, axBaseY - 45,
      axX + axW * 0.35, diagY + 114,
      axX + axW * 0.5, diagY + 114
    );
    ctx.bezierCurveTo(
      axX + axW * 0.65, diagY + 114,
      axX + axW * 0.72, axBaseY - 18,
      axX + axW - 8, axBaseY - 18
    );
    ctx.stroke();
  }

  ctx.font = '11px "JetBrains Mono", monospace';
  ctx.fillStyle = cat ? theme.success : theme.danger;
  ctx.textAlign = 'center';
  ctx.fillText(
    cat ? 'Ea (Xúc tác) = 38 kJ/mol' : 'Ea = 65 kJ/mol',
    axX + axW * 0.5,
    cat ? diagY + 104 : diagY + 46
  );

  // Tóm tắt chỉ số động học
  const infoY = axBaseY + 26;
  ctx.textAlign = 'left';
  ctx.fillStyle = theme.muted;
  ctx.font = '11px "Be Vietnam Pro", sans-serif';
  ctx.fillText(`Số hạt trong bình: ${state.particles.length} (A + B)`, diagX + 14, infoY);
  ctx.fillText(`Tốc độ tương đối: ×${metrics.rate_rel}`, diagX + 14, infoY + 22);
  ctx.fillText(`Va chạm hiệu quả: ${metrics.effective_collisions_pct}%`, diagX + 14, infoY + 44);
  ctx.fillStyle = cat ? theme.success : theme.muted;
  ctx.fillText(
    cat ? 'Xúc tác: ĐANG BẬT (hạ rào thế Ea)' : 'Xúc tác: Tắt',
    diagX + 14,
    infoY + 66
  );
}
