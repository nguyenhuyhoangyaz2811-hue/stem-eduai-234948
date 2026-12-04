/**
 * Trình mô phỏng từng bước (Safe Algorithm Stepper) thuần JavaScript — KHÔNG thực thi mã động.
 * Hỗ trợ 4 thuật toán kinh điển trong chương trình Tin học THPT & ĐH:
 *  1. binary_search: Tìm kiếm Nhị phân O(log n)
 *  2. factorial_rec: Đệ quy tính Giai thừa n! (hiển thị Call Stack đầy đủ)
 *  3. euclid_gcd: Thuật toán Euclid tìm Ước chung lớn nhất GCD(a, b)
 *  4. sieve_eratosthenes: Sàng Eratosthenes tìm số nguyên tố đến N
 */

export const ALGORITHM_PRESETS = [
  {
    id: 'binary_search',
    title: 'Tìm kiếm Nhị phân (Binary Search)',
    complexity: 'O(log n)',
    description: 'Thu hẹp một nửa mảng đã sắp xếp sau mỗi phép so sánh tại phần tử giữa mid.',
    defaultInputs: { arrayText: '4, 9, 15, 22, 31, 42, 55, 68, 79, 91', target: 42 },
  },
  {
    id: 'factorial_rec',
    title: 'Đệ quy tính Giai thừa (Call Stack)',
    complexity: 'O(n)',
    description: 'Quan sát ngăn xếp lời gọi hàm (Call Stack) đẩy vào rồi rút ngược trả giá trị n!.',
    defaultInputs: { n: 5 },
  },
  {
    id: 'euclid_gcd',
    title: 'Thuật toán Euclid — Ước chung lớn nhất',
    complexity: 'O(log min(a, b))',
    description: 'Lặp thay thế (a, b) ← (b, a mod b) cho tới khi số dư bằng 0.',
    defaultInputs: { a: 252, b: 105 },
  },
  {
    id: 'sieve_eratosthenes',
    title: 'Sàng Nguyên tố Eratosthenes',
    complexity: 'O(n log log n)',
    description: 'Đánh dấu hợp số là các bội số p², p²+p,... để lọc toàn bộ số nguyên tố ≤ N.',
    defaultInputs: { limit: 28 },
  },
];

function traceBinarySearch(inputs) {
  const codeLines = [
    '1: left ← 0;  right ← n - 1',
    '2: while left ≤ right do',
    '3:     mid ← floor((left + right) / 2)',
    '4:     if A[mid] == target then return mid',
    '5:     else if A[mid] < target then left ← mid + 1',
    '6:     else right ← mid - 1',
    '7: return -1  // Không tìm thấy',
  ];

  const parsed = String(inputs.arrayText || '4, 9, 15, 22, 31, 42, 55, 68, 79, 91')
    .split(/[,\s;]+/)
    .map((x) => Number(x.trim()))
    .filter((x) => Number.isFinite(x))
    .slice(0, 16)
    .sort((x, y) => x - y);

  const arr = parsed.length >= 3 ? parsed : [4, 9, 15, 22, 31, 42, 55, 68, 79, 91];
  const target = Number.isFinite(Number(inputs.target)) ? Number(inputs.target) : 42;
  const steps = [];
  let left = 0;
  let right = arr.length - 1;
  let comparisons = 0;

  const snap = (line, note, mid = null, found = null, output = '') => {
    steps.push({
      line,
      note,
      output,
      variables: {
        target,
        left,
        right,
        mid: mid === null ? '—' : mid,
        'A[mid]': mid === null ? '—' : arr[mid],
        so_sanh: comparisons,
      },
      stack: [`binarySearch(n=${arr.length}, target=${target})`],
      arrayVisual: {
        items: arr,
        left,
        right,
        mid,
        found,
      },
    });
  };

  snap(1, `Khởi tạo phạm vi tìm kiếm trên mảng ${arr.length} phần tử đã sắp xếp tăng dần.`);

  while (left <= right) {
    snap(2, `Kiểm tra điều kiện lặp: left (${left}) ≤ right (${right}) → đúng.`);
    const mid = Math.floor((left + right) / 2);
    comparisons += 1;
    snap(3, `Tính chỉ số giữa mid = floor((${left} + ${right}) / 2) = ${mid}, giá trị A[${mid}] = ${arr[mid]}.`, mid);

    if (arr[mid] === target) {
      snap(
        4,
        `Khớp! A[${mid}] == ${target}. Kết thúc sau ${comparisons} phép so sánh.`,
        mid,
        mid,
        `Tìm thấy ${target} tại chỉ số ${mid}`
      );
      return { codeLines, steps };
    }
    if (arr[mid] < target) {
      left = mid + 1;
      snap(5, `A[${mid}] = ${arr[mid]} < ${target} → loại bỏ nửa trái, dịch left ← ${left}.`, mid);
    } else {
      right = mid - 1;
      snap(6, `A[${mid}] = ${arr[mid]} > ${target} → loại bỏ nửa phải, dịch right ← ${right}.`, mid);
    }
  }

  snap(7, `left (${left}) > right (${right}) → dừng vòng lặp, không tồn tại ${target} trong mảng.`, null, -1, 'Kết quả: -1 (Không tìm thấy)');
  return { codeLines, steps };
}

function traceFactorialRec(inputs) {
  const codeLines = [
    '1: function fact(k):',
    '2:     if k ≤ 1 then',
    '3:         return 1',
    '4:     sub ← fact(k - 1)',
    '5:     return k × sub',
  ];

  const n = Math.max(1, Math.min(9, Math.round(Number(inputs.n) || 5)));
  const steps = [];
  const callStack = [];

  function run(k) {
    callStack.push(`fact(${k})`);
    steps.push({
      line: 1,
      note: `Đẩy khung lời gọi fact(${k}) vào Call Stack (độ sâu = ${callStack.length}).`,
      output: '',
      variables: { k, stack_depth: callStack.length, sub: '—', result: '—' },
      stack: [...callStack],
    });

    steps.push({
      line: 2,
      note: k <= 1 ? `k = ${k} ≤ 1 → chạm điều kiện cơ sở (Base Case).` : `k = ${k} > 1 → tiếp tục gọi đệ quy.`,
      output: '',
      variables: { k, stack_depth: callStack.length, sub: '—', result: '—' },
      stack: [...callStack],
    });

    if (k <= 1) {
      steps.push({
        line: 3,
        note: `Trả về giá trị cơ sở 1 từ fact(${k}) và rút khung khỏi Stack.`,
        output: `fact(${k}) → 1`,
        variables: { k, stack_depth: callStack.length, sub: '—', result: 1 },
        stack: [...callStack],
      });
      callStack.pop();
      return 1;
    }

    steps.push({
      line: 4,
      note: `Tạm dừng fact(${k}), chờ kết quả sub = fact(${k - 1}).`,
      output: '',
      variables: { k, stack_depth: callStack.length, sub: `chờ fact(${k - 1})`, result: '—' },
      stack: [...callStack],
    });

    const sub = run(k - 1);
    const res = k * sub;

    steps.push({
      line: 5,
      note: `Nhận sub = ${sub} → tính ${k} × ${sub} = ${res}, trả kết quả và rút fact(${k}).`,
      output: `fact(${k}) = ${res}`,
      variables: { k, stack_depth: callStack.length, sub, result: res },
      stack: [...callStack],
    });
    callStack.pop();
    return res;
  }

  const finalAns = run(n);
  steps.push({
    line: 5,
    note: `Hoàn tất đệ quy! Call Stack trống, kết quả cuối cùng ${n}! = ${finalAns}.`,
    output: `${n}! = ${finalAns}`,
    variables: { n, stack_depth: 0, result: finalAns },
    stack: [],
  });

  return { codeLines, steps };
}

function traceEuclidGcd(inputs) {
  const codeLines = [
    '1: nhập a, b (a ≥ 1, b ≥ 1)',
    '2: while b ≠ 0 do',
    '3:     r ← a mod b',
    '4:     a ← b;  b ← r',
    '5: return a  // Ước chung lớn nhất',
  ];

  let a = Math.max(1, Math.min(9999, Math.abs(Math.round(Number(inputs.a) || 252))));
  let b = Math.max(1, Math.min(9999, Math.abs(Math.round(Number(inputs.b) || 105))));
  const origA = a;
  const origB = b;
  const steps = [];
  let iter = 0;

  steps.push({
    line: 1,
    note: `Khởi tạo tìm ƯCLN(${origA}, ${origB}) theo định lý GCD(a, b) = GCD(b, a mod b).`,
    output: '',
    variables: { a, b, r: '—', buoc: iter },
    stack: [`euclidGCD(${origA}, ${origB})`],
  });

  while (b !== 0 && iter < 40) {
    steps.push({
      line: 2,
      note: `Kiểm tra b = ${b} ≠ 0 → tiếp tục chia lấy dư.`,
      output: '',
      variables: { a, b, r: '—', buoc: iter },
      stack: [`euclidGCD(${a}, ${b})`],
    });
    const r = a % b;
    const q = Math.floor(a / b);
    iter += 1;
    steps.push({
      line: 3,
      note: `${a} = ${b} × ${q} + ${r} → số dư r = ${r}.`,
      output: `${a} mod ${b} = ${r}`,
      variables: { a, b, thuong_q: q, r, buoc: iter },
      stack: [`euclidGCD(${a}, ${b})`],
    });
    a = b;
    b = r;
    steps.push({
      line: 4,
      note: `Cập nhật cặp mới: a ← ${a}, b ← ${b}.`,
      output: '',
      variables: { a, b, r, buoc: iter },
      stack: [`euclidGCD(${a}, ${b})`],
    });
  }

  steps.push({
    line: 5,
    note: `b = 0 → kết thúc sau ${iter} phép chia! ƯCLN(${origA}, ${origB}) = ${a}.`,
    output: `GCD(${origA}, ${origB}) = ${a}`,
    variables: { a, b: 0, ket_qua: a, buoc: iter },
    stack: [],
  });

  return { codeLines, steps };
}

function traceSieve(inputs) {
  const codeLines = [
    '1: khởi tạo isPrime[2..N] ← true',
    '2: for p ← 2 to floor(√N) do',
    '3:     if isPrime[p] == true then',
    '4:         for m ← p×p to N bước p do',
    '5:             isPrime[m] ← false  // Gạch hợp số',
    '6: xuất danh sách các số còn lại là số nguyên tố',
  ];

  const limit = Math.max(10, Math.min(50, Math.round(Number(inputs.limit) || 28)));
  const isPrime = new Array(limit + 1).fill(true);
  isPrime[0] = false;
  isPrime[1] = false;
  const steps = [];

  const snapSieve = (line, note, currentP = null, markedM = null, output = '') => {
    const primesNow = [];
    for (let i = 2; i <= limit; i += 1) {
      if (isPrime[i]) primesNow.push(i);
    }
    steps.push({
      line,
      note,
      output,
      variables: {
        N: limit,
        p: currentP ?? '—',
        boi_so_m: markedM ?? '—',
        so_nguyen_to: primesNow.length,
      },
      stack: [`sieveEratosthenes(N=${limit})`],
      sieveVisual: {
        limit,
        isPrime: [...isPrime],
        currentP,
        markedM,
      },
    });
  };

  snapSieve(1, `Giả sử mọi số từ 2 đến ${limit} ban đầu đều là số nguyên tố.`);

  const maxP = Math.floor(Math.sqrt(limit));
  for (let p = 2; p <= maxP; p += 1) {
    snapSieve(2, `Xét ứng viên p = ${p} (vì ${p} ≤ √${limit} ≈ ${Math.sqrt(limit).toFixed(1)}).`, p);
    if (!isPrime[p]) {
      snapSieve(3, `${p} đã bị gạch trước đó (là hợp số) → bỏ qua.`, p);
      continue;
    }
    snapSieve(3, `${p} là số nguyên tố! Bắt đầu gạch các bội từ p² = ${p * p}.`, p);
    for (let m = p * p; m <= limit; m += p) {
      if (isPrime[m]) {
        isPrime[m] = false;
        snapSieve(5, `Gạch hợp số m = ${m} (bội của ${p}).`, p, m);
      }
    }
  }

  const finalPrimes = [];
  for (let i = 2; i <= limit; i += 1) {
    if (isPrime[i]) finalPrimes.push(i);
  }
  snapSieve(
    6,
    `Hoàn tất sàng! Tìm được ${finalPrimes.length} số nguyên tố trong [2..${limit}].`,
    null,
    null,
    finalPrimes.join(', ')
  );
  return { codeLines, steps };
}

export function runAlgorithmTrace(algoId, inputs = {}) {
  if (algoId === 'factorial_rec') return traceFactorialRec(inputs);
  if (algoId === 'euclid_gcd') return traceEuclidGcd(inputs);
  if (algoId === 'sieve_eratosthenes') return traceSieve(inputs);
  return traceBinarySearch(inputs);
}
