/**
 * Engine 18 (BIOLOGY): Phiên mã DNA → mRNA & Dịch mã Protein (DNA_TRANSCRIPTION)
 * Bảng mã di truyền chuẩn 64 bộ ba Codon, phát hiện trực tiếp đột biến đồng nghĩa / sai nghĩa / vô nghĩa.
 */

const CODON_TABLE = {
  UUU: 'Phe', UUC: 'Phe', UUA: 'Leu', UUG: 'Leu',
  CUU: 'Leu', CUC: 'Leu', CUA: 'Leu', CUG: 'Leu',
  AUU: 'Ile', AUC: 'Ile', AUA: 'Ile', AUG: 'Met',
  GUU: 'Val', GUC: 'Val', GUA: 'Val', GUG: 'Val',
  UCU: 'Ser', UCC: 'Ser', UCA: 'Ser', UCG: 'Ser',
  CCU: 'Pro', CCC: 'Pro', CCA: 'Pro', CCG: 'Pro',
  ACU: 'Thr', ACC: 'Thr', ACA: 'Thr', ACG: 'Thr',
  GCU: 'Ala', GCC: 'Ala', GCA: 'Ala', GCG: 'Ala',
  UAU: 'Tyr', UAC: 'Tyr', UAA: 'STOP', UAG: 'STOP',
  CAU: 'His', CAC: 'His', CAA: 'Gln', CAG: 'Gln',
  AAU: 'Asn', AAC: 'Asn', AAA: 'Lys', AAG: 'Lys',
  GAU: 'Asp', GAC: 'Asp', GAA: 'Glu', GAG: 'Glu',
  UGU: 'Cys', UGC: 'Cys', UGA: 'STOP', UGG: 'Trp',
  CGU: 'Arg', CGC: 'Arg', CGA: 'Arg', CGG: 'Arg',
  AGU: 'Ser', AGC: 'Ser', AGA: 'Arg', AGG: 'Arg',
  GGU: 'Gly', GGC: 'Gly', GGA: 'Gly', GGG: 'Gly',
};

const COMP_RNA = { A: 'U', T: 'A', G: 'C', C: 'G' };

const BASE_COLORS = {
  A: '#059669',
  T: '#DC2626',
  U: '#EA580C',
  G: '#1D4ED8',
  C: '#D97706',
};

function sanitizeDna(raw) {
  const clean = String(raw || 'TACGGCATGTTAACT')
    .toUpperCase()
    .replace(/[^ATGC]/g, '');
  if (clean.length < 12) return 'TACGGCATGTTAACT';
  return clean.slice(0, 24);
}

function transcribeAndTranslate(dna) {
  const mrna = dna
    .split('')
    .map((b) => COMP_RNA[b] || 'A')
    .join('');
  const codons = [];
  const aminos = [];
  for (let i = 0; i + 2 < mrna.length; i += 3) {
    const c = mrna.slice(i, i + 3);
    codons.push(c);
    aminos.push(CODON_TABLE[c] || '???');
  }
  return { mrna, codons, aminos };
}

function analyzeDna(params) {
  const wildDna = sanitizeDna(params.dna_template);
  const mutPos = Math.max(0, Math.min(wildDna.length, Math.round(Number(params.mutation_pos ?? 0))));
  const mutBase = String(params.mutation_base || 'NONE').toUpperCase();

  let activeDna = wildDna;
  let mutatedIndex = -1;
  if (mutPos >= 1 && mutPos <= wildDna.length && 'ATGC'.includes(mutBase) && wildDna[mutPos - 1] !== mutBase) {
    mutatedIndex = mutPos - 1;
    activeDna = wildDna.slice(0, mutatedIndex) + mutBase + wildDna.slice(mutatedIndex + 1);
  }

  const wild = transcribeAndTranslate(wildDna);
  const curr = transcribeAndTranslate(activeDna);

  let mutationType = 'Không đột biến (Mạch chuẩn)';
  let changedCodonIdx = -1;
  if (mutatedIndex >= 0) {
    const cIdx = Math.floor(mutatedIndex / 3);
    if (cIdx < curr.aminos.length) {
      changedCodonIdx = cIdx;
      const oldAA = wild.aminos[cIdx];
      const newAA = curr.aminos[cIdx];
      if (oldAA === newAA) {
        mutationType = 'Đột biến đồng nghĩa (Silent)';
      } else if (newAA === 'STOP') {
        mutationType = 'Đột biến vô nghĩa (STOP sớm)';
      } else {
        mutationType = `Đột biến sai nghĩa (${oldAA} → ${newAA})`;
      }
    }
  }

  return { wildDna, activeDna, mutatedIndex, changedCodonIdx, wild, curr, mutationType };
}

export function createInitialState() {
  return { scanPhase: 0 };
}

export function step(state, _params, dt) {
  state.scanPhase = (state.scanPhase + dt * 0.4) % 1;
  return {};
}

export function onAction(action, state) {
  if (action === 'reset') state.scanPhase = 0;
}

export function computeMetrics(params) {
  const res = analyzeDna(params);
  const stopIdx = res.curr.aminos.indexOf('STOP');
  const activeChain = stopIdx >= 0 ? res.curr.aminos.slice(0, stopIdx) : res.curr.aminos;
  return {
    dna_length: res.activeDna.length,
    codon_count: res.curr.codons.length,
    protein_chain: activeChain.join('-') || 'Không dịch mã',
    mutation_type: res.mutationType,
    has_mutation: res.mutatedIndex >= 0,
  };
}

export function draw(ctx, w, h, params, _state, theme) {
  ctx.fillStyle = theme.bg;
  ctx.fillRect(0, 0, w, h);

  const res = analyzeDna(params);
  const n = res.activeDna.length;
  const padX = 34;
  const availW = w - padX * 2;
  const stepX = availW / n;
  const boxW = Math.min(34, stepX - 4);

  // Tiêu đề trạng thái đột biến
  ctx.fillStyle = theme.text;
  ctx.font = 'bold 13px "Be Vietnam Pro", sans-serif';
  ctx.textAlign = 'left';
  ctx.fillText(`Phiên mã 3'→5' DNA sang 5'→3' mRNA (${n} bazơ · ${res.curr.codons.length} bộ ba Codon)`, padX, 28);

  ctx.textAlign = 'right';
  ctx.font = 'bold 12px "Be Vietnam Pro", sans-serif';
  ctx.fillStyle =
    res.mutationType.includes('sai nghĩa') || res.mutationType.includes('vô nghĩa')
      ? theme.danger
      : res.mutationType.includes('đồng nghĩa')
      ? theme.amber
      : theme.success;
  ctx.fillText(res.mutationType, w - padX, 28);

  const yDna = 92;
  const yRna = 186;
  const yProt = 296;

  // Nhãn 3 tầng sinh học phân tử
  ctx.textAlign = 'left';
  ctx.font = 'bold 11px "JetBrains Mono", monospace';
  ctx.fillStyle = theme.muted;
  ctx.fillText("Tầng 1 · Mạch gốc DNA (3' → 5')", padX, yDna - 22);
  ctx.fillText("Tầng 2 · Mạch mRNA phiên mã (5' → 3') chia theo bộ ba Codon", padX, yRna - 22);
  ctx.fillText('Tầng 3 · Chuỗi Polypeptide (Axit Amin dịch mã tại Ribosome)', padX, yProt - 24);

  // Vẽ từng cặp bazơ DNA – mRNA
  for (let i = 0; i < n; i += 1) {
    const cx = padX + (i + 0.5) * stepX;
    const dnaB = res.activeDna[i];
    const rnaB = res.curr.mrna[i];
    const isMut = i === res.mutatedIndex;

    // Đường nối liên kết hydro bổ sung
    ctx.strokeStyle = isMut ? theme.danger : theme.border;
    ctx.lineWidth = isMut ? 2.4 : 1.4;
    ctx.beginPath();
    ctx.moveTo(cx, yDna + 17);
    ctx.lineTo(cx, yRna - 17);
    ctx.stroke();

    // Ô bazơ DNA
    ctx.fillStyle = isMut ? theme.danger : BASE_COLORS[dnaB] || theme.primary;
    ctx.beginPath();
    ctx.roundRect(cx - boxW / 2, yDna - 16, boxW, 32, 6);
    ctx.fill();
    ctx.fillStyle = '#FFFFFF';
    ctx.font = 'bold 13px "JetBrains Mono", monospace';
    ctx.textAlign = 'center';
    ctx.fillText(dnaB, cx, yDna + 5);

    // Số thứ tự bazơ
    ctx.fillStyle = isMut ? theme.danger : theme.muted;
    ctx.font = '9.5px "JetBrains Mono", monospace';
    ctx.fillText(String(i + 1), cx, yDna - 20 > 60 ? yDna + 28 : yDna + 28);

    // Ô bazơ mRNA
    ctx.fillStyle = isMut ? theme.danger : BASE_COLORS[rnaB] || theme.accent;
    ctx.beginPath();
    ctx.roundRect(cx - boxW / 2, yRna - 16, boxW, 32, 6);
    ctx.fill();
    ctx.fillStyle = '#FFFFFF';
    ctx.font = 'bold 13px "JetBrains Mono", monospace';
    ctx.fillText(rnaB, cx, yRna + 5);
  }

  // Vẽ khung nhóm từng Codon (3 bazơ) và hộp Axit Amin tương ứng
  let hitStop = false;
  res.curr.codons.forEach((codon, cIdx) => {
    const xStart = padX + cIdx * 3 * stepX + 3;
    const cWidth = 3 * stepX - 6;
    const aa = res.curr.aminos[cIdx];
    const isChanged = cIdx === res.changedCodonIdx && res.wild.aminos[cIdx] !== aa;
    const isStop = aa === 'STOP';

    // Khung nét đứt gom 3 bazơ mRNA thành 1 Codon
    ctx.save();
    ctx.strokeStyle = isChanged ? theme.danger : theme.axis;
    ctx.lineWidth = isChanged ? 1.8 : 1.1;
    ctx.setLineDash([4, 3]);
    ctx.strokeRect(xStart, yRna - 21, cWidth, 42);
    ctx.restore();

    // Mũi tên xuống chuỗi Axit Amin
    const midX = xStart + cWidth / 2;
    ctx.strokeStyle = isChanged ? theme.danger : theme.border;
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.moveTo(midX, yRna + 24);
    ctx.lineTo(midX, yProt - 14);
    ctx.stroke();

    // Hộp Axit Amin
    let aaBg = theme.surface;
    let aaBorder = theme.primary;
    let aaText = theme.text;
    if (hitStop) {
      aaBg = theme.grid;
      aaBorder = theme.border;
      aaText = theme.muted;
    } else if (isStop) {
      aaBg = theme.isDark ? 'rgba(220, 38, 38, 0.25)' : '#FEE2E2';
      aaBorder = theme.danger;
      aaText = theme.danger;
      hitStop = true;
    } else if (isChanged) {
      aaBg = theme.isDark ? 'rgba(220, 38, 38, 0.25)' : '#FEE2E2';
      aaBorder = theme.danger;
      aaText = theme.danger;
    } else if (codon === 'AUG') {
      aaBg = theme.isDark ? 'rgba(5, 150, 105, 0.22)' : '#ECFDF5';
      aaBorder = theme.success;
      aaText = theme.success;
    }

    ctx.fillStyle = aaBg;
    ctx.strokeStyle = aaBorder;
    ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.roundRect(xStart + 2, yProt - 12, cWidth - 4, 48, 8);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = aaText;
    ctx.font = 'bold 13px "JetBrains Mono", monospace';
    ctx.textAlign = 'center';
    ctx.fillText(hitStop && !isStop ? '—' : aa, midX, yProt + 10);
    ctx.fillStyle = theme.muted;
    ctx.font = '10px "JetBrains Mono", monospace';
    ctx.fillText(codon, midX, yProt + 27);
  });

  // Thanh chú giải đáy
  ctx.textAlign = 'left';
  ctx.font = '11px "Be Vietnam Pro", sans-serif';
  ctx.fillStyle = theme.muted;
  ctx.fillText(
    'Gợi ý: Thử chỉnh vị trí đột biến (1..15) và bazơ thay thế để quan sát đột biến đồng nghĩa, sai nghĩa hoặc STOP sớm.',
    padX,
    h - 18
  );
}
