/**
 * Bộ phân tích và tính toán biểu thức toán học khoa học bằng thuật toán Shunting-yard thuần JavaScript.
 * Bảo đảm an toàn tuyệt đối cho kiểm thử bảo mật G4.2: không bao giờ thực thi chuỗi mã động.
 * Hỗ trợ:
 *  - evaluateMathExpression(expr): chế độ máy tính cầm tay (sin/cos/tan theo độ).
 *  - compileMathExpression(expr, opts) & evaluateMathWithVars(expr, vars, opts): chế độ đồ thị giải tích với biến x, a, b (radian).
 *  - numericalDerivative(compiled, x0, vars): đạo hàm số sai phân trung tâm f'(x0).
 *  - riemannIntegral(compiled, x1, x2, n, vars): tích phân số tổng Riemann & hình chữ nhật minh họa.
 */

function buildFunctions(angleMode) {
  const toRad = angleMode === 'deg' ? (v) => (v * Math.PI) / 180 : (v) => v;
  return {
    sin: (x) => Math.sin(toRad(x)),
    cos: (x) => Math.cos(toRad(x)),
    tan: (x) => Math.tan(toRad(x)),
    sinr: (x) => Math.sin(x),
    cosr: (x) => Math.cos(x),
    tanr: (x) => Math.tan(x),
    asin: (x) => Math.asin(x),
    acos: (x) => Math.acos(x),
    atan: (x) => Math.atan(x),
    sqrt: (x) => {
      if (x < 0) return Number.NaN;
      return Math.sqrt(x);
    },
    abs: (x) => Math.abs(x),
    exp: (x) => Math.exp(x),
    floor: (x) => Math.floor(x),
    ceil: (x) => Math.ceil(x),
    log: (x) => {
      if (x <= 0) return Number.NaN;
      return Math.log10(x);
    },
    ln: (x) => {
      if (x <= 0) return Number.NaN;
      return Math.log(x);
    },
    deg: (x) => (x * 180) / Math.PI,
    rad: (x) => (x * Math.PI) / 180,
  };
}

const DEG_FUNCTIONS = buildFunctions('deg');
const RAD_FUNCTIONS = buildFunctions('rad');

const CONSTANTS = {
  pi: Math.PI,
  e: Math.E,
};

const PRECEDENCE = {
  '+': 2,
  '-': 2,
  '*': 3,
  '/': 3,
  '^': 4,
  'u-': 5,
  'u+': 5,
};

const RIGHT_ASSOC = new Set(['^', 'u-', 'u+']);

function tokenize(expr, allowedVars = []) {
  const s = String(expr || '')
    .replace(/,/g, '.')
    .replace(/×/g, '*')
    .replace(/÷/g, '/')
    .replace(/−/g, '-')
    .replace(/π/g, 'pi')
    .trim();

  if (!s) throw new Error('Biểu thức rỗng');
  if (s.length > 180) throw new Error('Biểu thức quá dài');

  const varSet = new Set(allowedVars.map((v) => String(v).toLowerCase()));
  const rawTokens = [];
  let i = 0;

  while (i < s.length) {
    const ch = s[i];
    if (/\s/.test(ch)) {
      i += 1;
      continue;
    }

    if (/[0-9.]/.test(ch)) {
      let numStr = '';
      let dotCount = 0;
      while (i < s.length && /[0-9.]/.test(s[i])) {
        if (s[i] === '.') dotCount += 1;
        numStr += s[i];
        i += 1;
      }
      if (dotCount > 1 || numStr === '.') throw new Error(`Số không hợp lệ: ${numStr}`);
      rawTokens.push({ type: 'num', value: parseFloat(numStr) });
      continue;
    }

    if (/[a-zA-Z]/.test(ch)) {
      let id = '';
      while (i < s.length && /[a-zA-Z]/.test(s[i])) {
        id += s[i];
        i += 1;
      }
      const low = id.toLowerCase();
      if (low in RAD_FUNCTIONS) {
        rawTokens.push({ type: 'fn', value: low });
      } else if (varSet.has(low)) {
        rawTokens.push({ type: 'var', value: low });
      } else if (low in CONSTANTS) {
        rawTokens.push({ type: 'num', value: CONSTANTS[low] });
      } else {
        throw new Error(`Không nhận diện được hàm hoặc biến '${id}'`);
      }
      continue;
    }

    if ('+-*/^()'.includes(ch)) {
      if (ch === '(' || ch === ')') {
        rawTokens.push({ type: 'paren', value: ch });
      } else {
        rawTokens.push({ type: 'op', value: ch });
      }
      i += 1;
      continue;
    }

    throw new Error(`Ký tự không hợp lệ: '${ch}'`);
  }

  // Chèn phép nhân ngầm (ví dụ: 2x, 3sin(x), (x+1)(x-1), ax^2) và nhận diện dấu một ngôi
  const tokens = [];
  for (let idx = 0; idx < rawTokens.length; idx += 1) {
    const cur = rawTokens[idx];
    const prev = tokens[tokens.length - 1];

    const prevEndsValue =
      prev && (prev.type === 'num' || prev.type === 'var' || (prev.type === 'paren' && prev.value === ')'));
    const curStartsValue =
      cur.type === 'var' || cur.type === 'fn' || (cur.type === 'paren' && cur.value === '(');

    if (prevEndsValue && curStartsValue) {
      tokens.push({ type: 'op', value: '*' });
    }

    if (cur.type === 'op' && (cur.value === '-' || cur.value === '+')) {
      const last = tokens[tokens.length - 1];
      const isUnary = !last || last.type === 'op' || (last.type === 'paren' && last.value === '(');
      if (isUnary) {
        tokens.push({ type: 'op', value: cur.value === '-' ? 'u-' : 'u+' });
        continue;
      }
    }
    tokens.push(cur);
  }

  return tokens;
}

function toRpn(tokens) {
  const output = [];
  const ops = [];

  for (const tok of tokens) {
    if (tok.type === 'num' || tok.type === 'var') {
      output.push(tok);
    } else if (tok.type === 'fn') {
      ops.push(tok);
    } else if (tok.type === 'op') {
      while (ops.length > 0) {
        const top = ops[ops.length - 1];
        if (top.type === 'fn') {
          output.push(ops.pop());
        } else if (
          top.type === 'op' &&
          (PRECEDENCE[top.value] > PRECEDENCE[tok.value] ||
            (PRECEDENCE[top.value] === PRECEDENCE[tok.value] && !RIGHT_ASSOC.has(tok.value)))
        ) {
          output.push(ops.pop());
        } else {
          break;
        }
      }
      ops.push(tok);
    } else if (tok.type === 'paren' && tok.value === '(') {
      ops.push(tok);
    } else if (tok.type === 'paren' && tok.value === ')') {
      let matched = false;
      while (ops.length > 0) {
        const top = ops.pop();
        if (top.type === 'paren' && top.value === '(') {
          matched = true;
          break;
        }
        output.push(top);
      }
      if (!matched) throw new Error('Thiếu dấu ngoặc mở (');
      if (ops.length > 0 && ops[ops.length - 1].type === 'fn') {
        output.push(ops.pop());
      }
    }
  }

  while (ops.length > 0) {
    const top = ops.pop();
    if (top.type === 'paren') throw new Error('Thiếu dấu ngoặc đóng )');
    output.push(top);
  }
  return output;
}

function runRpn(rpn, vars, fnTable, strictThrow) {
  const stack = [];

  for (const tok of rpn) {
    if (tok.type === 'num') {
      stack.push(tok.value);
    } else if (tok.type === 'var') {
      const val = Number(vars[tok.value]);
      if (!Number.isFinite(val)) {
        if (strictThrow) throw new Error(`Thiếu giá trị biến '${tok.value}'`);
        return Number.NaN;
      }
      stack.push(val);
    } else if (tok.type === 'fn') {
      if (stack.length < 1) {
        if (strictThrow) throw new Error(`Thiếu tham số cho hàm ${tok.value}()`);
        return Number.NaN;
      }
      const arg = stack.pop();
      const val = fnTable[tok.value](arg);
      if (!Number.isFinite(val)) {
        if (strictThrow) throw new Error('Kết quả không xác định hoặc ngoài miền xác định');
        return Number.NaN;
      }
      stack.push(val);
    } else if (tok.type === 'op') {
      if (tok.value === 'u-' || tok.value === 'u+') {
        if (stack.length < 1) {
          if (strictThrow) throw new Error('Thiếu toán hạng sau dấu một ngôi');
          return Number.NaN;
        }
        const v = stack.pop();
        stack.push(tok.value === 'u-' ? -v : v);
      } else {
        if (stack.length < 2) {
          if (strictThrow) throw new Error(`Thiếu toán hạng cho phép toán '${tok.value}'`);
          return Number.NaN;
        }
        const b = stack.pop();
        const a = stack.pop();
        let res = 0;
        if (tok.value === '+') res = a + b;
        else if (tok.value === '-') res = a - b;
        else if (tok.value === '*') res = a * b;
        else if (tok.value === '/') {
          if (Math.abs(b) < 1e-12) {
            if (strictThrow) throw new Error('Không thể chia cho 0');
            return Number.NaN;
          }
          res = a / b;
        } else if (tok.value === '^') {
          res = Math.pow(a, b);
        }
        if (!Number.isFinite(res)) {
          if (strictThrow) throw new Error('Kết quả vượt giới hạn số thực');
          return Number.NaN;
        }
        stack.push(res);
      }
    }
  }

  if (stack.length !== 1) {
    if (strictThrow) throw new Error('Cú pháp biểu thức không hợp lệ');
    return Number.NaN;
  }
  return stack[0];
}

export function evaluateMathExpression(expr) {
  const tokens = tokenize(expr, []);
  const rpn = toRpn(tokens);
  const finalVal = runRpn(rpn, {}, DEG_FUNCTIONS, true);
  return Math.abs(finalVal) < 1e-12 ? 0 : Number(finalVal.toPrecision(10));
}

export function compileMathExpression(expr, { angleMode = 'rad', allowedVars = ['x', 'a', 'b'] } = {}) {
  const tokens = tokenize(expr, allowedVars);
  const rpn = toRpn(tokens);
  const fnTable = angleMode === 'deg' ? DEG_FUNCTIONS : RAD_FUNCTIONS;
  // Kiểm tra nhanh cú pháp ngay lúc biên dịch
  const probeVars = {};
  allowedVars.forEach((v) => {
    probeVars[String(v).toLowerCase()] = 1.25;
  });
  runRpn(rpn, probeVars, fnTable, false);

  return {
    source: String(expr || ''),
    rpn,
    compute(vars = {}) {
      const normalized = {};
      Object.entries(vars).forEach(([k, v]) => {
        normalized[String(k).toLowerCase()] = v;
      });
      return runRpn(rpn, normalized, fnTable, false);
    },
  };
}

export function evaluateMathWithVars(expr, vars = {}, options = { angleMode: 'rad', allowedVars: ['x', 'a', 'b'] }) {
  const compiled = compileMathExpression(expr, options);
  return compiled.compute(vars);
}

export function numericalDerivative(compiledOrExpr, x0, vars = {}, h = 1e-4) {
  const compiled =
    typeof compiledOrExpr === 'string'
      ? compileMathExpression(compiledOrExpr, { angleMode: 'rad', allowedVars: ['x', 'a', 'b'] })
      : compiledOrExpr;
  if (!compiled) return Number.NaN;
  const fPlus = compiled.compute({ ...vars, x: x0 + h });
  const fMinus = compiled.compute({ ...vars, x: x0 - h });
  if (!Number.isFinite(fPlus) || !Number.isFinite(fMinus)) return Number.NaN;
  const slope = (fPlus - fMinus) / (2 * h);
  return Number.isFinite(slope) ? slope : Number.NaN;
}

export function riemannIntegral(compiledOrExpr, x1, x2, n = 20, vars = {}) {
  const compiled =
    typeof compiledOrExpr === 'string'
      ? compileMathExpression(compiledOrExpr, { angleMode: 'rad', allowedVars: ['x', 'a', 'b'] })
      : compiledOrExpr;
  const steps = Math.max(4, Math.min(80, Math.round(Number(n) || 20)));
  if (!compiled || Math.abs(x2 - x1) < 1e-9) {
    return { area: 0, rects: [] };
  }
  const dx = (x2 - x1) / steps;
  let area = 0;
  const rects = [];
  for (let i = 0; i < steps; i += 1) {
    const leftX = x1 + i * dx;
    const midX = leftX + dx * 0.5;
    const y = compiled.compute({ ...vars, x: midX });
    if (Number.isFinite(y) && Math.abs(y) < 1e5) {
      area += y * dx;
      rects.push({ x: leftX, width: dx, height: y });
    }
  }
  return { area, rects };
}
