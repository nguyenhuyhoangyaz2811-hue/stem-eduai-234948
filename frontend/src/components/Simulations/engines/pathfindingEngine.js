/**
 * Engine 6 (TECH): Tìm đường trên Đồ thị Lưới 2D (PATHFINDING_GRID)
 * Hỗ trợ vẽ tường vật cản trực tiếp bằng chuột/cảm ứng (Pointer Events)
 * và so sánh BFS (Queue), DFS (Stack), Dijkstra (Hàng đợi ưu tiên).
 */

const GRID_BOX = { x: 24, y: 46, w: 712, h: 332 };

function keyOf(r, c) {
  return `${r},${c}`;
}

function defaultStartEnd(rows, cols) {
  const sr = Math.floor(rows / 2);
  return {
    start: { r: sr, c: 1 },
    end: { r: sr, c: cols - 2 },
  };
}

function createSampleWalls(rows, cols, start, end) {
  const walls = new Set();
  const c1 = Math.floor(cols * 0.35);
  const c2 = Math.floor(cols * 0.65);
  for (let r = 1; r < rows - 1; r += 1) {
    if (r !== Math.floor(rows / 2) + 2) walls.add(keyOf(r, c1));
    if (r !== 2) walls.add(keyOf(r, c2));
  }
  walls.delete(keyOf(start.r, start.c));
  walls.delete(keyOf(end.r, end.c));
  return walls;
}

function computeSearchTrace(rows, cols, start, end, walls, algo) {
  const visitedOrder = [];
  const visitedSet = new Set();
  const parent = new Map();
  const dirs = [
    [-1, 0],
    [0, 1],
    [1, 0],
    [0, -1],
  ];

  const startKey = keyOf(start.r, start.c);
  const endKey = keyOf(end.r, end.c);
  let found = false;

  if (algo === 'DFS') {
    const stack = [start];
    while (stack.length > 0) {
      const cur = stack.pop();
      const ck = keyOf(cur.r, cur.c);
      if (visitedSet.has(ck)) continue;
      visitedSet.add(ck);
      visitedOrder.push(ck);
      if (ck === endKey) {
        found = true;
        break;
      }
      for (let i = dirs.length - 1; i >= 0; i -= 1) {
        const nr = cur.r + dirs[i][0];
        const nc = cur.c + dirs[i][1];
        const nk = keyOf(nr, nc);
        if (nr >= 0 && nr < rows && nc >= 0 && nc < cols && !walls.has(nk) && !visitedSet.has(nk)) {
          if (!parent.has(nk)) parent.set(nk, ck);
          stack.push({ r: nr, c: nc });
        }
      }
    }
  } else if (algo === 'DIJKSTRA') {
    // Dijkstra với hàng đợi ưu tiên dựa trên tổng chi phí g(u)
    const dist = new Map([[startKey, 0]]);
    const pq = [{ r: start.r, c: start.c, d: 0 }];
    while (pq.length > 0) {
      pq.sort((a, b) => a.d - b.d);
      const cur = pq.shift();
      const ck = keyOf(cur.r, cur.c);
      if (visitedSet.has(ck)) continue;
      visitedSet.add(ck);
      visitedOrder.push(ck);
      if (ck === endKey) {
        found = true;
        break;
      }
      for (const [dr, dc] of dirs) {
        const nr = cur.r + dr;
        const nc = cur.c + dc;
        const nk = keyOf(nr, nc);
        if (nr >= 0 && nr < rows && nc >= 0 && nc < cols && !walls.has(nk) && !visitedSet.has(nk)) {
          const nd = cur.d + 1;
          if (nd < (dist.get(nk) ?? Infinity)) {
            dist.set(nk, nd);
            parent.set(nk, ck);
            pq.push({ r: nr, c: nc, d: nd });
          }
        }
      }
    }
  } else {
    // BFS (Queue)
    const queue = [start];
    visitedSet.add(startKey);
    while (queue.length > 0) {
      const cur = queue.shift();
      const ck = keyOf(cur.r, cur.c);
      visitedOrder.push(ck);
      if (ck === endKey) {
        found = true;
        break;
      }
      for (const [dr, dc] of dirs) {
        const nr = cur.r + dr;
        const nc = cur.c + dc;
        const nk = keyOf(nr, nc);
        if (nr >= 0 && nr < rows && nc >= 0 && nc < cols && !walls.has(nk) && !visitedSet.has(nk)) {
          visitedSet.add(nk);
          parent.set(nk, ck);
          queue.push({ r: nr, c: nc });
        }
      }
    }
  }

  const path = [];
  if (found) {
    let curr = endKey;
    while (curr) {
      path.push(curr);
      if (curr === startKey) break;
      curr = parent.get(curr);
    }
    path.reverse();
  }

  return { visitedOrder, path, found };
}

export function createInitialState(params) {
  const cols = Math.max(10, Math.min(24, Math.round(Number(params.grid_cols ?? 16))));
  const rows = Math.max(8, Math.min(14, Math.round(Number(params.grid_rows ?? 10))));
  const algo = String(params.algorithm || 'BFS').toUpperCase();
  const { start, end } = defaultStartEnd(rows, cols);
  const walls = createSampleWalls(rows, cols, start, end);
  const trace = computeSearchTrace(rows, cols, start, end, walls, algo);
  return {
    rows,
    cols,
    start,
    end,
    walls,
    algo,
    visitedOrder: trace.visitedOrder,
    path: trace.path,
    found: trace.found,
    cursor: 0,
    accum: 0,
    paintingMode: null,
  };
}

function rebuildTrace(state, params) {
  const cols = Math.max(10, Math.min(24, Math.round(Number(params.grid_cols ?? 16))));
  const rows = Math.max(8, Math.min(14, Math.round(Number(params.grid_rows ?? 10))));
  const algo = String(params.algorithm || 'BFS').toUpperCase();

  if (rows !== state.rows || cols !== state.cols) {
    const { start, end } = defaultStartEnd(rows, cols);
    state.rows = rows;
    state.cols = cols;
    state.start = start;
    state.end = end;
    state.walls = createSampleWalls(rows, cols, start, end);
  }
  state.algo = algo;
  const trace = computeSearchTrace(state.rows, state.cols, state.start, state.end, state.walls, algo);
  state.visitedOrder = trace.visitedOrder;
  state.path = trace.path;
  state.found = trace.found;
  state.cursor = 0;
  state.accum = 0;
}

function syncIfChanged(state, params) {
  const cols = Math.max(10, Math.min(24, Math.round(Number(params.grid_cols ?? 16))));
  const rows = Math.max(8, Math.min(14, Math.round(Number(params.grid_rows ?? 10))));
  const algo = String(params.algorithm || 'BFS').toUpperCase();
  if (rows !== state.rows || cols !== state.cols || algo !== state.algo) {
    rebuildTrace(state, params);
  }
}

function posToCell(pos, state) {
  const cellW = GRID_BOX.w / state.cols;
  const cellH = GRID_BOX.h / state.rows;
  const c = Math.floor((pos.x - GRID_BOX.x) / cellW);
  const r = Math.floor((pos.y - GRID_BOX.y) / cellH);
  if (r < 0 || r >= state.rows || c < 0 || c >= state.cols) return null;
  return { r, c };
}

export function onPointerDown(pos, state, params) {
  syncIfChanged(state, params);
  const cell = posToCell(pos, state);
  if (!cell) return;
  const k = keyOf(cell.r, cell.c);
  if (k === keyOf(state.start.r, state.start.c) || k === keyOf(state.end.r, state.end.c)) return;
  if (state.walls.has(k)) {
    state.paintingMode = 'erase';
    state.walls.delete(k);
  } else {
    state.paintingMode = 'wall';
    state.walls.add(k);
  }
  rebuildTrace(state, params);
}

export function onPointerMove(pos, state, params) {
  if (!state.paintingMode) return;
  const cell = posToCell(pos, state);
  if (!cell) return;
  const k = keyOf(cell.r, cell.c);
  if (k === keyOf(state.start.r, state.start.c) || k === keyOf(state.end.r, state.end.c)) return;
  const changed =
    state.paintingMode === 'wall' ? !state.walls.has(k) : state.walls.has(k);
  if (!changed) return;
  if (state.paintingMode === 'wall') state.walls.add(k);
  else state.walls.delete(k);
  rebuildTrace(state, params);
}

export function onPointerUp(_pos, state) {
  state.paintingMode = null;
}

export function onAction(action, state, params) {
  syncIfChanged(state, params);
  if (action === 'reset') {
    state.cursor = 0;
    state.accum = 0;
  } else if (action === 'clear_walls') {
    state.walls = new Set();
    rebuildTrace(state, params);
  } else if (action === 'sample_maze') {
    state.walls = createSampleWalls(state.rows, state.cols, state.start, state.end);
    rebuildTrace(state, params);
  } else if (action === 'step_once') {
    if (state.cursor < state.visitedOrder.length) {
      state.cursor += 1;
    }
  }
}

export function step(state, params, dt) {
  syncIfChanged(state, params);
  state.accum += dt;
  const stepInterval = 0.04;
  while (state.accum >= stepInterval) {
    state.accum -= stepInterval;
    if (state.cursor < state.visitedOrder.length) {
      state.cursor += 1;
    } else {
      return { finished: true };
    }
  }
  return {};
}

export function computeMetrics(params, state) {
  const algo = String(params.algorithm || 'BFS').toUpperCase();
  const visitedNow = state ? state.cursor : 0;
  const done = state ? state.cursor >= state.visitedOrder.length : false;
  const pathLen = state && state.found ? Math.max(0, state.path.length - 1) : 0;

  return {
    algorithm: algo,
    visited_count: visitedNow,
    total_visited: state ? state.visitedOrder.length : 0,
    path_length: done && state.found ? pathLen : 0,
    wall_count: state ? state.walls.size : 0,
    reachable: state ? (state.found ? 'Tìm thấy đường' : 'Bị tường chặn kín') : 'Sẵn sàng',
  };
}

export function draw(ctx, w, h, params, state, theme) {
  syncIfChanged(state, params);
  ctx.fillStyle = theme.bg;
  ctx.fillRect(0, 0, w, h);

  const cellW = GRID_BOX.w / state.cols;
  const cellH = GRID_BOX.h / state.rows;
  const visitedShown = new Set(state.visitedOrder.slice(0, state.cursor));
  const done = state.cursor >= state.visitedOrder.length;
  const pathSet = done && state.found ? new Set(state.path) : new Set();

  // Hướng dẫn tương tác góc trên
  ctx.fillStyle = theme.text;
  ctx.font = 'bold 12px "Be Vietnam Pro", sans-serif';
  ctx.textAlign = 'left';
  ctx.fillText(
    `Thuật toán ${state.algo} — Kéo chuột lên lưới để vẽ/xóa tường vật cản`,
    GRID_BOX.x,
    28
  );

  ctx.textAlign = 'right';
  ctx.font = '12px "JetBrains Mono", monospace';
  ctx.fillStyle = done && !state.found ? theme.danger : theme.accent;
  const statusTxt = done
    ? state.found
      ? `Độ dài đường đi: ${Math.max(0, state.path.length - 1)} bước`
      : 'Không có đường đi'
    : `Đã duyệt: ${state.cursor}/${state.visitedOrder.length} ô`;
  ctx.fillText(statusTxt, GRID_BOX.x + GRID_BOX.w, 28);

  const startKey = keyOf(state.start.r, state.start.c);
  const endKey = keyOf(state.end.r, state.end.c);

  for (let r = 0; r < state.rows; r += 1) {
    for (let c = 0; c < state.cols; c += 1) {
      const k = keyOf(r, c);
      const x = GRID_BOX.x + c * cellW;
      const y = GRID_BOX.y + r * cellH;

      let fill = theme.surface;
      if (state.walls.has(k)) {
        fill = theme.isDark ? '#334155' : '#475569';
      } else if (pathSet.has(k)) {
        fill = theme.success;
      } else if (visitedShown.has(k)) {
        fill = theme.isDark ? 'rgba(56, 189, 248, 0.28)' : 'rgba(2, 132, 199, 0.18)';
      }
      if (k === startKey) fill = theme.accent;
      if (k === endKey) fill = theme.danger;

      ctx.fillStyle = fill;
      ctx.fillRect(x + 1, y + 1, cellW - 2, cellH - 2);
      ctx.strokeStyle = theme.grid;
      ctx.lineWidth = 1;
      ctx.strokeRect(x, y, cellW, cellH);

      if (k === startKey || k === endKey) {
        ctx.fillStyle = '#FFFFFF';
        ctx.font = 'bold 12px "JetBrains Mono", monospace';
        ctx.textAlign = 'center';
        ctx.fillText(k === startKey ? 'S' : 'E', x + cellW / 2, y + cellH / 2 + 4);
      }
    }
  }

  // Vẽ đường nối mượt cho đường đi tìm được
  if (done && state.found && state.path.length > 1) {
    ctx.strokeStyle = '#FFFFFF';
    ctx.lineWidth = 2.6;
    ctx.beginPath();
    state.path.forEach((pk, idx) => {
      const [pr, pc] = pk.split(',').map(Number);
      const cx = GRID_BOX.x + (pc + 0.5) * cellW;
      const cy = GRID_BOX.y + (pr + 0.5) * cellH;
      if (idx === 0) ctx.moveTo(cx, cy);
      else ctx.lineTo(cx, cy);
    });
    ctx.stroke();
  }

  // Chú giải đáy
  const legends = [
    { label: 'Xuất phát (S)', color: theme.accent },
    { label: 'Đích (E)', color: theme.danger },
    { label: 'Tường vật cản', color: theme.isDark ? '#334155' : '#475569' },
    { label: 'Ô đã duyệt', color: theme.primary },
    { label: 'Đường đi ngắn nhất', color: theme.success },
  ];
  let lx = GRID_BOX.x;
  const ly = h - 14;
  ctx.textAlign = 'left';
  ctx.font = '11px "Be Vietnam Pro", sans-serif';
  legends.forEach((lg) => {
    ctx.fillStyle = lg.color;
    ctx.fillRect(lx, ly - 9, 10, 10);
    ctx.fillStyle = theme.muted;
    ctx.fillText(lg.label, lx + 15, ly);
    lx += 136;
  });
}
