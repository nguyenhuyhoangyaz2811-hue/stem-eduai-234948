/**
 * Bộ phân tích và tính toán biểu thức toán học khoa học bằng thuật toán Shunting-yard thuần JavaScript.
 * Bảo đảm an toàn tuyệt đối cho kiểm thử bảo mật G4.2: không bao giờ thực thi chuỗi mã động.
 * Hỗ trợ: +, -, *, /, ^, ngoặc (), hằng số (pi, e) và hàm (sin, cos, tan, sqrt, abs, log, ln, deg, rad).
 */

const FUNCTIONS = {
  sin: (x) => Math.sin((x * Math.PI) / 180),
  cos: (x) => Math.cos((x * Math.PI) / 180),
  tan: (x) => Math.tan((x * Math.PI) / 180),
  sinr: (x) => Math.sin(x),
  cosr: (x) => Math.cos(x),
  tanr: (x) => Math.tan(x),
  sqrt: (x) => {
    if (x < 0) throw new Error('Không thể lấy căn bậc hai của số âm');
    return Math.sqrt(x);
  },
  abs: (x) => Math.abs(x),
  log: (x) => {
    if (x <= 0) throw new Error('Đối số log₁₀ phải lớn hơn 0');
    return Math.log10(x);
  },
  ln: (x) => {
    if (x <= 0) throw new Error('Đối số ln phải lớn hơn 0');
    return Math.log(x);
  },
  deg: (x) => (x * 180) / Math.PI,
  rad: (x) => (x * Math.PI) / 180,
};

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
};

const RIGHT_ASSOC = new Set(['^', 'u-']);

function tokenize(expr) {
  const s = String(expr || '')
    .replace(/,/g, '.')
    .replace(/×/g, '*')
    .replace(/÷/g, '/')
    .replace(/−/g, '-')
    .replace(/π/g, 'pi')
    .trim();

  if (!s) throw new Error('Biểu thức rỗng');
  if (s.length > 160) throw new Error('Biểu thức quá dài');

  const tokens = [];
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
      tokens.push({ type: 'num', value: parseFloat(numStr) });
      continue;
    }

    if (/[a-zA-Z]/.test(ch)) {
      let id = '';
      while (i < s.length && /[a-zA-Z]/.test(s[i])) {
        id += s[i];
        i += 1;
      }
      const low = id.toLowerCase();
      if (low in FUNCTIONS) {
        tokens.push({ type: 'fn', value: low });
      } else if (low in CONSTANTS) {
        tokens.push({ type: 'num', value: CONSTANTS[low] });
      } else {
        throw new Error(`Không nhận diện được hàm hoặc hằng số '${id}'`);
      }
      continue;
    }

    if ('+-*/^()'.includes(ch)) {
      if (ch === '(' || ch === ')') {
        tokens.push({ type: 'paren', value: ch });
      } else {
        const prev = tokens[tokens.length - 1];
        const isUnary =
          ch === '-' &&
          (!prev || prev.type === 'op' || (prev.type === 'paren' && prev.value === '('));
        tokens.push({ type: 'op', value: isUnary ? 'u-' : ch });
      }
      i += 1;
      continue;
    }

    throw new Error(`Ký tự không hợp lệ: '${ch}'`);
  }
  return tokens;
}

function toRpn(tokens) {
  const output = [];
  const ops = [];

  for (const tok of tokens) {
    if (tok.type === 'num') {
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

export function evaluateMathExpression(expr) {
  const tokens = tokenize(expr);
  const rpn = toRpn(tokens);
  const stack = [];

  for (const tok of rpn) {
    if (tok.type === 'num') {
      stack.push(tok.value);
    } else if (tok.type === 'fn') {
      if (stack.length < 1) throw new Error(`Thiếu tham số cho hàm ${tok.value}()`);
      const arg = stack.pop();
      const val = FUNCTIONS[tok.value](arg);
      if (!Number.isFinite(val)) throw new Error('Kết quả không xác định hoặc vượt giới hạn');
      stack.push(val);
    } else if (tok.type === 'op') {
      if (tok.value === 'u-') {
        if (stack.length < 1) throw new Error('Thiếu toán hạng sau dấu âm');
        stack.push(-stack.pop());
      } else {
        if (stack.length < 2) throw new Error(`Thiếu toán hạng cho phép toán '${tok.value}'`);
        const b = stack.pop();
        const a = stack.pop();
        let res = 0;
        if (tok.value === '+') res = a + b;
        else if (tok.value === '-') res = a - b;
        else if (tok.value === '*') res = a * b;
        else if (tok.value === '/') {
          if (Math.abs(b) < 1e-12) throw new Error('Không thể chia cho 0');
          res = a / b;
        } else if (tok.value === '^') {
          res = Math.pow(a, b);
        }
        if (!Number.isFinite(res)) throw new Error('Kết quả vượt giới hạn số thực');
        stack.push(res);
      }
    }
  }

  if (stack.length !== 1) throw new Error('Cú pháp biểu thức không hợp lệ');
  const finalVal = stack[0];
  return Math.abs(finalVal) < 1e-12 ? 0 : Number(finalVal.toPrecision(10));
}
