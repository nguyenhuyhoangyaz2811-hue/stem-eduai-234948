/**
 * Engine 4 (TECH): Trực quan hóa Tìm kiếm Nhị phân O(log n) (BINARY_SEARCH)
 * Hiển thị dãy đã sắp xếp tăng dần, con trỏ Left / Mid / Right, vùng bị loại bỏ
 * và so sánh trực tiếp số bước với Tìm kiếm tuần tự O(n).
 */

function buildSortedArray(size) {
  const n = Math.max(7, Math.min(31, Math.round(size)));
  const arr = [];
  for (let i = 0; i < n; i += 1) {
    const val = Math.round(4 + (i * 92) / (n - 1));
    arr.push(val);
  }
  return arr;
}

function buildSteps(arr, target) {
  const steps = [];
  let left = 0;
  let right = arr.length - 1;
  while (left <= right) {
    const mid = left + Math.floor((right - left) / 2);
    const cmp = arr[mid] === target ? 'FOUND' : arr[mid] < target ? 'GO_RIGHT' : 'GO_LEFT';
    steps.push({ left, right, mid, cmp, val: arr[mid] });
    if (cmp === 'FOUND') {
      return { steps, foundIndex: mid };
    }
    if (cmp === 'GO_RIGHT') left = mid + 1;
    else right = mid - 1;
  }
  steps.push({ left, right, mid: -1, cmp: 'NOT_FOUND', val: null });
  return { steps, foundIndex: -1 };
}

export function createInitialState(params) {
  const size = Number(params.array_size ?? 15);
  const target = Number(params.target ?? 42);
  const arr = buildSortedArray(size);
  const { steps, foundIndex } = buildSteps(arr, target);
  return {
    arr,
    steps,
    foundIndex,
    stepIdx: 0,
    accum: 0,
    lastKey: `${size}:${target}`,
  };
}

function syncIfChanged(state, params) {
  const size = Number(params.array_size ?? 15);
  const target = Number(params.target ?? 42);
  const key = `${size}:${target}`;
  if (state.lastKey !== key) {
    const arr = buildSortedArray(size);
    const { steps, foundIndex } = buildSteps(arr, target);
    state.arr = arr;
    state.steps = steps;
    state.foundIndex = foundIndex;
    state.stepIdx = 0;
    state.accum = 0;
    state.lastKey = key;
  }
}

export function onAction(action, state, params) {
  syncIfChanged(state, params);
  if (action === 'reset') {
    state.stepIdx = 0;
    state.accum = 0;
  } else if (action === 'step_once') {
    if (state.stepIdx < state.steps.length - 1) {
      state.stepIdx += 1;
    }
  }
}

export function step(state, params, dt) {
  syncIfChanged(state, params);
  state.accum += dt;
  if (state.accum >= 0.85) {
    state.accum = 0;
    if (state.stepIdx < state.steps.length - 1) {
      state.stepIdx += 1;
    } else {
      return { finished: true };
    }
  }
  return {};
}

export function computeMetrics(params, state) {
  const n = Math.max(7, Math.min(31, Math.round(Number(params.array_size ?? 15))));
  const target = Number(params.target ?? 42);
  const arr = state ? state.arr : buildSortedArray(n);
  const steps = state ? state.steps : buildSteps(arr, target).steps;
  const stepIdx = state ? Math.min(state.stepIdx, steps.length - 1) : 0;
  const cur = steps[stepIdx] || { cmp: 'NOT_FOUND' };

  const maxLog = Math.floor(Math.log2(n)) + 1;
  const linearIdx = arr.indexOf(target);
  const linearSteps = linearIdx >= 0 ? linearIdx + 1 : n;
  const actualSteps = cur.cmp === 'NOT_FOUND' ? steps.length - 1 : stepIdx + 1;

  let statusLabel = 'Đang thu hẹp khoảng';
  if (cur.cmp === 'FOUND') statusLabel = `Tìm thấy tại chỉ số [${cur.mid}]`;
  else if (cur.cmp === 'NOT_FOUND') statusLabel = 'Không tồn tại trong mảng';

  return {
    steps_taken: actualSteps,
    max_steps_log2: maxLog,
    linear_steps: linearSteps,
    found_index: cur.cmp === 'FOUND' ? cur.mid : -1,
    status_label: statusLabel,
  };
}

export function draw(ctx, w, h, params, state, theme) {
  syncIfChanged(state, params);
  ctx.fillStyle = theme.bg;
  ctx.fillRect(0, 0, w, h);

  const target = Number(params.target ?? 42);
  const arr = state.arr;
  const n = arr.length;
  const cur = state.steps[Math.min(state.stepIdx, state.steps.length - 1)];
  const metrics = computeMetrics(params, state);

  // Tiêu đề trạng thái bước hiện tại
  ctx.fillStyle = theme.text;
  ctx.font = 'bold 13px "Be Vietnam Pro", sans-serif';
  ctx.textAlign = 'left';
  ctx.fillText(`Khóa cần tìm K = ${target}  |  Bước ${metrics.steps_taken}/${metrics.max_steps_log2} (tối đa ⌊log₂n⌋ + 1)`, 28, 34);

  let actionDesc = '';
  if (cur.cmp === 'FOUND') {
    actionDesc = `A[${cur.mid}] = ${cur.val} == ${target} → TÌM THẤY!`;
  } else if (cur.cmp === 'GO_RIGHT') {
    actionDesc = `A[${cur.mid}] = ${cur.val} < ${target} → Loại nửa trái, đặt Left = ${cur.mid + 1}`;
  } else if (cur.cmp === 'GO_LEFT') {
    actionDesc = `A[${cur.mid}] = ${cur.val} > ${target} → Loại nửa phải, đặt Right = ${cur.mid - 1}`;
  } else {
    actionDesc = `Left (${cur.left}) > Right (${cur.right}) → Khóa ${target} không tồn tại trong dãy`;
  }

  ctx.font = '12px "JetBrains Mono", monospace';
  ctx.fillStyle = cur.cmp === 'FOUND' ? theme.success : cur.cmp === 'NOT_FOUND' ? theme.danger : theme.accent;
  ctx.fillText(actionDesc, 28, 56);

  // Vẽ các ô mảng
  const padX = 28;
  const availW = w - padX * 2;
  const gap = n > 20 ? 3 : 6;
  const cellW = Math.min(48, (availW - gap * (n - 1)) / n);
  const totalW = cellW * n + gap * (n - 1);
  const startX = (w - totalW) / 2;
  const baseY = 175;
  const cellH = 54;

  for (let i = 0; i < n; i += 1) {
    const x = startX + i * (cellW + gap);
    const inRange = i >= cur.left && i <= cur.right;
    const isMid = i === cur.mid;
    const isFound = cur.cmp === 'FOUND' && isMid;

    let fill = theme.surface;
    let stroke = theme.border;
    let textColor = theme.text;

    if (!inRange && cur.cmp !== 'FOUND') {
      fill = theme.grid;
      stroke = theme.grid;
      textColor = theme.muted;
    }
    if (isMid) {
      fill = isFound ? theme.success : theme.amber;
      stroke = fill;
      textColor = '#FFFFFF';
    }

    ctx.fillStyle = fill;
    ctx.strokeStyle = stroke;
    ctx.lineWidth = isMid ? 2 : 1.2;
    ctx.beginPath();
    ctx.roundRect(x, baseY, cellW, cellH, 6);
    ctx.fill();
    ctx.stroke();

    // Giá trị phần tử
    ctx.fillStyle = textColor;
    ctx.font = `${n > 22 ? '11px' : '13px'} "JetBrains Mono", monospace`;
    ctx.textAlign = 'center';
    ctx.fillText(String(arr[i]), x + cellW / 2, baseY + 32);

    // Chỉ số i bên trên
    ctx.fillStyle = theme.muted;
    ctx.font = '10px "JetBrains Mono", monospace';
    ctx.fillText(String(i), x + cellW / 2, baseY - 8);

    // Nhãn con trỏ L / M / R bên dưới
    const tags = [];
    if (i === cur.left) tags.push({ t: 'L', c: theme.primary });
    if (i === cur.mid) tags.push({ t: 'M', c: isFound ? theme.success : theme.amber });
    if (i === cur.right) tags.push({ t: 'R', c: theme.danger });

    tags.forEach((tag, idx) => {
      ctx.fillStyle = tag.c;
      ctx.font = 'bold 11px "JetBrains Mono", monospace';
      ctx.fillText(tag.t, x + cellW / 2, baseY + cellH + 18 + idx * 14);
    });
  }

  // Bảng so sánh hiệu năng O(log n) vs O(n) ở đáy
  const boxY = 296;
  const boxH = 92;
  ctx.fillStyle = theme.surface;
  ctx.strokeStyle = theme.border;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.roundRect(28, boxY, w - 56, boxH, 8);
  ctx.fill();
  ctx.stroke();

  const barX = 210;
  const maxBarW = w - 310;
  const binRatio = metrics.steps_taken / n;
  const linRatio = metrics.linear_steps / n;

  ctx.textAlign = 'left';
  ctx.font = '12px "Be Vietnam Pro", sans-serif';
  ctx.fillStyle = theme.text;
  ctx.fillText('Tìm kiếm nhị phân O(log n)', 44, boxY + 34);
  ctx.fillText('Tìm kiếm tuần tự O(n)', 44, boxY + 66);

  ctx.fillStyle = theme.accent;
  ctx.beginPath();
  ctx.roundRect(barX, boxY + 20, Math.max(12, binRatio * maxBarW), 18, 4);
  ctx.fill();

  ctx.fillStyle = theme.muted;
  ctx.beginPath();
  ctx.roundRect(barX, boxY + 52, Math.max(12, linRatio * maxBarW), 18, 4);
  ctx.fill();

  ctx.font = 'bold 12px "JetBrains Mono", monospace';
  ctx.fillStyle = theme.text;
  ctx.fillText(`${metrics.steps_taken} bước`, barX + Math.max(12, binRatio * maxBarW) + 10, boxY + 34);
  ctx.fillText(`${metrics.linear_steps} bước`, barX + Math.max(12, linRatio * maxBarW) + 10, boxY + 66);
}
