/**
 * Engine 5 (TECH): Đấu trường Thuật toán Sắp xếp (SORTING_ALGO)
 * Hỗ trợ Bubble Sort (có cờ dừng sớm), Selection Sort và Insertion Sort.
 * Ghi nhận đầy đủ chuỗi bước so sánh & hoán vị để chạy 60 FPS hoặc bước từng bước.
 */

function generateArray(size, seed = 1) {
  const n = Math.max(6, Math.min(28, Math.round(size)));
  const arr = [];
  let x = (seed * 9301 + 49297) % 233280;
  for (let i = 0; i < n; i += 1) {
    x = (x * 9301 + 49297) % 233280;
    arr.push(12 + Math.floor((x / 233280) * 84));
  }
  return arr;
}

function buildSortFrames(initial, algo) {
  const a = [...initial];
  const n = a.length;
  const frames = [
    {
      arr: [...a],
      compare: [],
      swap: [],
      sorted: [],
      comparisons: 0,
      swaps: 0,
      note: 'Trạng thái mảng ban đầu',
    },
  ];
  let comparisons = 0;
  let swaps = 0;
  const sortedSet = new Set();

  const pushFrame = (compare, swap, note) => {
    frames.push({
      arr: [...a],
      compare,
      swap,
      sorted: Array.from(sortedSet),
      comparisons,
      swaps,
      note,
    });
  };

  if (algo === 'SELECTION') {
    for (let i = 0; i < n - 1; i += 1) {
      let minIdx = i;
      for (let j = i + 1; j < n; j += 1) {
        comparisons += 1;
        pushFrame([minIdx, j], [], `So sánh A[${minIdx}]=${a[minIdx]} với A[${j}]=${a[j]}`);
        if (a[j] < a[minIdx]) {
          minIdx = j;
        }
      }
      if (minIdx !== i) {
        [a[i], a[minIdx]] = [a[minIdx], a[i]];
        swaps += 1;
        pushFrame([], [i, minIdx], `Hoán vị phần tử nhỏ nhất A[${minIdx}] về vị trí ${i}`);
      }
      sortedSet.add(i);
    }
    sortedSet.add(n - 1);
  } else if (algo === 'INSERTION') {
    sortedSet.add(0);
    for (let i = 1; i < n; i += 1) {
      let j = i;
      while (j > 0) {
        comparisons += 1;
        pushFrame([j - 1, j], [], `So sánh chèn A[${j}]=${a[j]} với A[${j - 1}]=${a[j - 1]}`);
        if (a[j - 1] > a[j]) {
          [a[j - 1], a[j]] = [a[j], a[j - 1]];
          swaps += 1;
          pushFrame([], [j - 1, j], `Dịch chuyển A[${j - 1}] và A[${j}]`);
          j -= 1;
        } else {
          break;
        }
      }
      for (let k = 0; k <= i; k += 1) sortedSet.add(k);
    }
  } else {
    // BUBBLE SORT (có cờ dừng sớm)
    for (let i = 0; i < n - 1; i += 1) {
      let swapped = false;
      for (let j = 0; j < n - 1 - i; j += 1) {
        comparisons += 1;
        pushFrame([j, j + 1], [], `So sánh cặp kề A[${j}]=${a[j]} và A[${j + 1}]=${a[j + 1]}`);
        if (a[j] > a[j + 1]) {
          [a[j], a[j + 1]] = [a[j + 1], a[j]];
          swaps += 1;
          swapped = true;
          pushFrame([], [j, j + 1], `Hoán vị A[${j}] ↔ A[${j + 1}]`);
        }
      }
      sortedSet.add(n - 1 - i);
      if (!swapped) {
        for (let k = 0; k < n; k += 1) sortedSet.add(k);
        break;
      }
    }
    sortedSet.add(0);
  }

  for (let k = 0; k < n; k += 1) sortedSet.add(k);
  pushFrame([], [], 'Hoàn thành sắp xếp tăng dần');
  return frames;
}

export function createInitialState(params) {
  const size = Number(params.array_size ?? 14);
  const algo = String(params.algorithm || 'BUBBLE').toUpperCase();
  const seed = 7;
  const baseArr = generateArray(size, seed);
  return {
    seed,
    baseArr,
    frames: buildSortFrames(baseArr, algo),
    frameIdx: 0,
    accum: 0,
    lastSize: size,
    lastAlgo: algo,
  };
}

function syncIfChanged(state, params) {
  const size = Number(params.array_size ?? 14);
  const algo = String(params.algorithm || 'BUBBLE').toUpperCase();
  if (size !== state.lastSize) {
    state.baseArr = generateArray(size, state.seed);
    state.frames = buildSortFrames(state.baseArr, algo);
    state.frameIdx = 0;
    state.accum = 0;
    state.lastSize = size;
    state.lastAlgo = algo;
  } else if (algo !== state.lastAlgo) {
    state.frames = buildSortFrames(state.baseArr, algo);
    state.frameIdx = 0;
    state.accum = 0;
    state.lastAlgo = algo;
  }
}

export function onAction(action, state, params) {
  syncIfChanged(state, params);
  if (action === 'reset') {
    state.frameIdx = 0;
    state.accum = 0;
  } else if (action === 'randomize') {
    state.seed += 13;
    const size = Number(params.array_size ?? 14);
    const algo = String(params.algorithm || 'BUBBLE').toUpperCase();
    state.baseArr = generateArray(size, state.seed);
    state.frames = buildSortFrames(state.baseArr, algo);
    state.frameIdx = 0;
    state.accum = 0;
  } else if (action === 'step_once') {
    if (state.frameIdx < state.frames.length - 1) {
      state.frameIdx += 1;
    }
  }
}

export function step(state, params, dt) {
  syncIfChanged(state, params);
  const speed = Math.max(1, Math.min(10, Number(params.speed ?? 5)));
  const interval = Math.max(0.035, 0.55 / speed);
  state.accum += dt;
  while (state.accum >= interval) {
    state.accum -= interval;
    if (state.frameIdx < state.frames.length - 1) {
      state.frameIdx += 1;
    } else {
      return { finished: true };
    }
  }
  return {};
}

export function computeMetrics(params, state) {
  const algo = String(params.algorithm || 'BUBBLE').toUpperCase();
  const frame = state
    ? state.frames[Math.min(state.frameIdx, state.frames.length - 1)]
    : { comparisons: 0, swaps: 0, sorted: [], arr: [] };
  const totalFrames = state ? Math.max(1, state.frames.length - 1) : 1;
  const pct = state ? Math.round((state.frameIdx / totalFrames) * 100) : 0;

  return {
    algorithm: algo,
    comparisons: frame.comparisons,
    swaps: frame.swaps,
    progress_pct: pct,
    is_sorted: state ? state.frameIdx >= state.frames.length - 1 : false,
  };
}

export function draw(ctx, w, h, params, state, theme) {
  syncIfChanged(state, params);
  ctx.fillStyle = theme.bg;
  ctx.fillRect(0, 0, w, h);

  const frame = state.frames[Math.min(state.frameIdx, state.frames.length - 1)];
  const arr = frame.arr;
  const n = arr.length;
  const sortedSet = new Set(frame.sorted);
  const compareSet = new Set(frame.compare);
  const swapSet = new Set(frame.swap);

  // Thanh thông tin trên cùng
  ctx.fillStyle = theme.text;
  ctx.font = 'bold 13px "Be Vietnam Pro", sans-serif';
  ctx.textAlign = 'left';
  const algoNames = {
    BUBBLE: 'Bubble Sort (Nổi bọt)',
    SELECTION: 'Selection Sort (Chọn trực tiếp)',
    INSERTION: 'Insertion Sort (Chèn trực tiếp)',
  };
  ctx.fillText(algoNames[state.lastAlgo] || state.lastAlgo, 26, 30);

  ctx.font = '12px "JetBrains Mono", monospace';
  ctx.fillStyle = theme.muted;
  ctx.fillText(frame.note, 26, 50);

  ctx.textAlign = 'right';
  ctx.fillStyle = theme.text;
  ctx.fillText(
    `So sánh: ${frame.comparisons}   ·   Hoán vị: ${frame.swaps}`,
    w - 26,
    30
  );

  // Vẽ các cột thanh mảng
  const padX = 28;
  const baseY = h - 54;
  const maxBarH = h - 140;
  const gap = n > 20 ? 4 : 7;
  const barW = (w - padX * 2 - gap * (n - 1)) / n;

  for (let i = 0; i < n; i += 1) {
    const val = arr[i];
    const bh = (val / 100) * maxBarH;
    const x = padX + i * (barW + gap);
    const y = baseY - bh;

    let color = theme.primary;
    if (sortedSet.has(i)) color = theme.accent;
    if (compareSet.has(i)) color = theme.amber;
    if (swapSet.has(i)) color = theme.danger;

    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.roundRect(x, y, barW, bh, [4, 4, 0, 0]);
    ctx.fill();

    if (n <= 20) {
      ctx.fillStyle = theme.text;
      ctx.font = '10px "JetBrains Mono", monospace';
      ctx.textAlign = 'center';
      ctx.fillText(String(val), x + barW / 2, y - 6);
    }
    ctx.fillStyle = theme.muted;
    ctx.font = '9px "JetBrains Mono", monospace';
    ctx.textAlign = 'center';
    ctx.fillText(String(i), x + barW / 2, baseY + 14);
  }

  // Chú giải màu đáy
  const legends = [
    { label: 'Chưa sắp', color: theme.primary },
    { label: 'Đang so sánh', color: theme.amber },
    { label: 'Đang hoán vị', color: theme.danger },
    { label: 'Đúng vị trí', color: theme.accent },
  ];
  let lx = 28;
  const ly = h - 18;
  ctx.textAlign = 'left';
  ctx.font = '11px "Be Vietnam Pro", sans-serif';
  legends.forEach((lg) => {
    ctx.fillStyle = lg.color;
    ctx.fillRect(lx, ly - 9, 10, 10);
    ctx.fillStyle = theme.muted;
    ctx.fillText(lg.label, lx + 15, ly);
    lx += 112;
  });
}
