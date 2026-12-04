import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs) {
  return twMerge(clsx(inputs));
}

export const EXAM_TIME_WARNING_RATIO = 0.2;
export const TOAST_DURATION_MS = 3000;
export const GRADE_LEVELS = [6, 7, 8, 9, 10, 11, 12];

export const SUBJECT_META = {
  SCI: {
    code: 'SCI',
    shortLabel: 'S • Khoa học',
    name: 'Khoa học tự nhiên',
    accentVar: 'var(--stem-sci)',
    badgeClass:
      'bg-[#E6F4F1] text-[#0D7A6F] border-[#99D5CA] dark:bg-[#14B8A6]/15 dark:text-[#2DD4BF] dark:border-[#2DD4BF]/35',
  },
  TECH: {
    code: 'TECH',
    shortLabel: 'T • Công nghệ',
    name: 'Công nghệ & Tin học',
    accentVar: 'var(--stem-tech)',
    badgeClass:
      'bg-[#E0F2FE] text-[#0369A1] border-[#7DD3FC] dark:bg-[#38BDF8]/15 dark:text-[#38BDF8] dark:border-[#38BDF8]/35',
  },
  ENG: {
    code: 'ENG',
    shortLabel: 'E • Kỹ thuật',
    name: 'Kỹ thuật điện – số',
    accentVar: 'var(--stem-eng)',
    badgeClass:
      'bg-[#FEF3C7] text-[#B45309] border-[#FCD34D] dark:bg-[#F59E0B]/15 dark:text-[#FBBF24] dark:border-[#FBBF24]/35',
  },
  MATH: {
    code: 'MATH',
    shortLabel: 'M • Toán học',
    name: 'Toán học ứng dụng',
    accentVar: 'var(--stem-math)',
    badgeClass:
      'bg-[#FFE4E6] text-[#BE123C] border-[#FDA4AF] dark:bg-[#FB7185]/15 dark:text-[#FB7185] dark:border-[#FB7185]/35',
  },
};

export const QUESTION_TYPES = {
  MCQ: {
    code: 'MCQ',
    label: 'Trắc nghiệm 4 lựa chọn',
    shortLabel: 'Trắc nghiệm',
  },
  NUMERIC: {
    code: 'NUMERIC',
    label: 'Tính toán nhập đáp số',
    shortLabel: 'Nhập số',
  },
  FILL_BLANK: {
    code: 'FILL_BLANK',
    label: 'Điền khuyết khái niệm',
    shortLabel: 'Điền khuyết',
  },
  TRUE_FALSE: {
    code: 'TRUE_FALSE',
    label: 'Nhận định Đúng / Sai',
    shortLabel: 'Đúng / Sai',
  },
};

export const BLOOM_META = {
  REMEMBER: {
    code: 'REMEMBER',
    label: 'Nhận biết',
    shortLabel: 'Nhận biết',
    badgeClass:
      'bg-slate-100 text-slate-700 border-slate-300 dark:bg-slate-800/80 dark:text-slate-200 dark:border-slate-600',
    lightColor: '#475569',
    darkColor: '#94A3B8',
  },
  UNDERSTAND: {
    code: 'UNDERSTAND',
    label: 'Thông hiểu',
    shortLabel: 'Thông hiểu',
    badgeClass:
      'bg-[#E0F2FE] text-[#0369A1] border-[#7DD3FC] dark:bg-[#38BDF8]/15 dark:text-[#38BDF8] dark:border-[#38BDF8]/35',
    lightColor: '#0369A1',
    darkColor: '#38BDF8',
  },
  APPLY: {
    code: 'APPLY',
    label: 'Vận dụng',
    shortLabel: 'Vận dụng',
    badgeClass:
      'bg-[#E6F4F1] text-[#0D7A6F] border-[#99D5CA] dark:bg-[#14B8A6]/15 dark:text-[#2DD4BF] dark:border-[#2DD4BF]/35',
    lightColor: '#0D7A6F',
    darkColor: '#2DD4BF',
  },
  ANALYZE: {
    code: 'ANALYZE',
    label: 'Phân tích',
    shortLabel: 'Phân tích',
    badgeClass:
      'bg-[#FEF3C7] text-[#B45309] border-[#FCD34D] dark:bg-[#F59E0B]/15 dark:text-[#FBBF24] dark:border-[#FBBF24]/35',
    lightColor: '#B45309',
    darkColor: '#FBBF24',
  },
};

export const BLOOM_ORDER = ['REMEMBER', 'UNDERSTAND', 'APPLY', 'ANALYZE'];

export const ERROR_CATEGORY_META = {
  CONCEPT_GAP: {
    code: 'CONCEPT_GAP',
    label: 'Chưa nắm vững khái niệm',
    shortLabel: 'Hổng khái niệm',
    lightColor: '#BE123C',
    darkColor: '#FB7185',
  },
  FORMULA_ERROR: {
    code: 'FORMULA_ERROR',
    label: 'Nhầm công thức / phép biến đổi',
    shortLabel: 'Nhầm công thức',
    lightColor: '#B45309',
    darkColor: '#FBBF24',
  },
  UNIT_CALC_ERROR: {
    code: 'UNIT_CALC_ERROR',
    label: 'Sai tính toán / đổi đơn vị',
    shortLabel: 'Sai tính toán',
    lightColor: '#0369A1',
    darkColor: '#38BDF8',
  },
  MISREAD_PROMPT: {
    code: 'MISREAD_PROMPT',
    label: 'Đọc sót điều kiện đề bài',
    shortLabel: 'Đọc sót đề',
    lightColor: '#64748B',
    darkColor: '#94A3B8',
  },
};

export const FIVE_E_STAGES = [
  { id: 'engage', step: 1, key: 'Engage', label: '1. Khơi gợi' },
  { id: 'explore', step: 2, key: 'Explore', label: '2. Khám phá Lab' },
  { id: 'explain', step: 3, key: 'Explain', label: '3. Kiến tạo Lý thuyết' },
  { id: 'elaborate', step: 4, key: 'Elaborate', label: '4. Ghi chép Cornell' },
  { id: 'evaluate', step: 5, key: 'Evaluate', label: '5. Đánh giá' },
];

export const SM2_GRADE_META = [
  {
    quality: 'AGAIN',
    keyHint: '1',
    label: 'Quên',
    sublabel: 'Ôn lại sau 1 ngày',
    btnClass:
      'bg-danger-soft text-danger border-red-300 dark:border-red-800 hover:opacity-90',
  },
  {
    quality: 'HARD',
    keyHint: '2',
    label: 'Khó',
    sublabel: 'Ôn lại sau 3 ngày',
    btnClass:
      'bg-ai-soft text-ai border-amber-300 dark:border-amber-700/80 hover:opacity-90',
  },
  {
    quality: 'GOOD',
    keyHint: '3',
    label: 'Nhớ chắc',
    sublabel: 'Tăng chu kỳ SM-2',
    btnClass:
      'bg-success-soft text-success border-emerald-300 dark:border-emerald-800 hover:opacity-90',
  },
];

export const DIFFICULTY_META = {
  EASY: {
    label: 'Cơ bản',
    badgeClass:
      'bg-[#DCFCE7] text-[#15803D] border-[#86EFAC] dark:bg-[#22C55E]/15 dark:text-[#4ADE80] dark:border-[#4ADE80]/35',
  },
  MEDIUM: {
    label: 'Thông hiểu',
    badgeClass:
      'bg-[#E0F2FE] text-[#0369A1] border-[#7DD3FC] dark:bg-[#38BDF8]/15 dark:text-[#38BDF8] dark:border-[#38BDF8]/35',
  },
  HARD: {
    label: 'Vận dụng cao',
    badgeClass:
      'bg-[#FEF3C7] text-[#B45309] border-[#FCD34D] dark:bg-[#F59E0B]/15 dark:text-[#FBBF24] dark:border-[#FBBF24]/35',
  },
};

export const COMPETENCY_META = {
  EXCELLENT: {
    label: 'Xuất sắc',
    badgeClass:
      'bg-[#DCFCE7] text-[#15803D] border-[#86EFAC] dark:bg-[#22C55E]/15 dark:text-[#4ADE80] dark:border-[#4ADE80]/35',
    chartColor: '#15803D',
    lightChart: '#15803D',
    darkChart: '#4ADE80',
  },
  GOOD: {
    label: 'Khá tốt',
    badgeClass:
      'bg-[#E0F2FE] text-[#0369A1] border-[#7DD3FC] dark:bg-[#38BDF8]/15 dark:text-[#38BDF8] dark:border-[#38BDF8]/35',
    chartColor: '#0369A1',
    lightChart: '#0369A1',
    darkChart: '#38BDF8',
  },
  AVERAGE: {
    label: 'Trung bình',
    badgeClass:
      'bg-[#FEF3C7] text-[#B45309] border-[#FCD34D] dark:bg-[#F59E0B]/15 dark:text-[#FBBF24] dark:border-[#FBBF24]/35',
    chartColor: '#B45309',
    lightChart: '#B45309',
    darkChart: '#FBBF24',
  },
  NEEDS_SUPPORT: {
    label: 'Cần hỗ trợ',
    badgeClass:
      'bg-danger-soft text-danger border-red-300 dark:border-red-800',
    chartColor: '#B91C1C',
    lightChart: '#B91C1C',
    darkChart: '#F87171',
  },
  CHUA_CO: {
    label: 'Chưa đánh giá',
    badgeClass: 'bg-subtle text-ink-secondary border-borderline',
    chartColor: '#64748B',
    lightChart: '#64748B',
    darkChart: '#94A3B8',
  },
};

export function getChartPalette(isDark) {
  return {
    grid: isDark ? '#1D2A3B' : '#E2E8F0',
    border: isDark ? '#263549' : '#CBD5E1',
    axis: isDark ? '#94A3B8' : '#475569',
    axisText: isDark ? '#94A3B8' : '#475569',
    tooltipBg: isDark ? '#121B28' : '#FFFFFF',
    tooltipBorder: isDark ? '#263549' : '#CBD5E1',
    tooltipText: isDark ? '#F1F5F9' : '#0F172A',
    primary: isDark ? '#38BDF8' : '#163A5F',
    primaryBar: isDark ? '#38BDF8' : '#163A5F',
    accent: isDark ? '#2DD4BF' : '#0D7A6F',
    accentBar: isDark ? '#2DD4BF' : '#0D7A6F',
    amber: isDark ? '#FBBF24' : '#B45309',
    amberBar: isDark ? '#FBBF24' : '#B45309',
    danger: isDark ? '#F87171' : '#B91C1C',
    success: isDark ? '#4ADE80' : '#15803D',
  };
}

export const LAB_MISSIONS = {
  PROJECTILE_MOTION: [
    {
      id: 'proj_target_80',
      title: 'Bắn trúng bia mục tiêu 80 m (±3 m)',
      hint: 'Điều chỉnh vận tốc đầu v0 và góc ném alpha sao cho tầm xa L nằm trong khoảng [77 m, 83 m].',
      check: (_params, metrics) => metrics.range_m >= 77 && metrics.range_m <= 83,
    },
    {
      id: 'proj_optimal_angle',
      title: 'Kiểm chứng góc tầm xa cực đại trên Mặt Trăng',
      hint: 'Chỉnh trọng trường Mặt Trăng g = 1.6 m/s², đặt góc alpha = 45° và đạt tầm xa trên 200 m.',
      check: (params, metrics) =>
        Math.abs(params.g - 1.6) <= 0.05 && params.angle === 45 && metrics.range_m >= 200,
    },
  ],
  LOGIC_CIRCUIT: [
    {
      id: 'logic_xor_diff',
      title: 'Kích sáng đèn Y = 1 khi hai ngõ vào A = 1, B = 0',
      hint: 'Chọn cổng logic phù hợp (OR hoặc XOR) và đặt trạng thái công tắc A = 1, B = 0.',
      check: (params, metrics) => params.A === 1 && params.B === 0 && metrics.led_output === 1,
    },
    {
      id: 'logic_and_carry',
      title: 'Mô phỏng bit nhớ bộ cộng nửa (C_out = 1)',
      hint: 'Chọn cổng AND và bật cả hai ngõ vào A = 1, B = 1.',
      check: (params, metrics) =>
        params.gate === 'AND' && params.A === 1 && params.B === 1 && metrics.led_output === 1,
    },
  ],
  GRAPH_FUNCTION: [
    {
      id: 'graph_quadrant_1',
      title: 'Đặt đỉnh Parabol nằm trong góc phần tư thứ nhất',
      hint: 'Chọn hệ số a > 0 sao cho hoành độ đỉnh x_I > 0 và tung độ đỉnh y_I > 0.',
      check: (params, metrics) =>
        params.a > 0 && Array.isArray(metrics.vertex) && metrics.vertex[0] > 0 && metrics.vertex[1] > 0,
    },
    {
      id: 'graph_tangent_ox',
      title: 'Cấu hình Parabol tiếp xúc trục hoành Ox (Δ = 0)',
      hint: 'Điều chỉnh a, b, c sao cho biệt thức delta = b² - 4ac = 0 (ví dụ a = 1, b = -4, c = 4).',
      check: (params, metrics) => params.a !== 0 && Math.abs(metrics.delta) <= 0.01,
    },
  ],
  CHEM_REACTION: [
    {
      id: 'chem_high_yield',
      title: 'Đạt hiệu suất va chạm hiệu quả từ 75% trở lên',
      hint: 'Tăng đồng thời nhiệt độ dung dịch và nồng độ mol để vượt ngưỡng 75% va chạm hiệu quả.',
      check: (_params, metrics) => metrics.effective_collisions_pct >= 75,
    },
  ],
};

export function formatDateVN(raw) {
  if (!raw) return '—';
  const normalized = String(raw).includes('T') ? String(raw) : String(raw).replace(' ', 'T');
  const d = new Date(normalized);
  if (Number.isNaN(d.getTime())) return String(raw);
  const dd = String(d.getDate()).padStart(2, '0');
  const mm = String(d.getMonth() + 1).padStart(2, '0');
  const yyyy = d.getFullYear();
  return `${dd}/${mm}/${yyyy}`;
}

export function formatDateTimeVN(raw) {
  if (!raw) return '—';
  const normalized = String(raw).includes('T') ? String(raw) : String(raw).replace(' ', 'T');
  const d = new Date(normalized);
  if (Number.isNaN(d.getTime())) return String(raw);
  const dd = String(d.getDate()).padStart(2, '0');
  const mm = String(d.getMonth() + 1).padStart(2, '0');
  const yyyy = d.getFullYear();
  const hh = String(d.getHours()).padStart(2, '0');
  const mi = String(d.getMinutes()).padStart(2, '0');
  return `${dd}/${mm}/${yyyy} ${hh}:${mi}`;
}

export function getGreetingByHour() {
  const hour = new Date().getHours();
  if (hour < 12) return 'Chào buổi sáng';
  if (hour < 18) return 'Chào buổi chiều';
  return 'Chào buổi tối';
}
