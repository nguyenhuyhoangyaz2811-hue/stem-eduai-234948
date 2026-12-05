import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs) {
  return twMerge(clsx(inputs));
}

export const APP_RELEASE_LABEL = 'V8.3';
export const EXAM_TIME_WARNING_RATIO = 0.2;
export const TOAST_DURATION_MS = 3000;
export const MIN_GRADE = 6;
export const MAX_GRADE = 12;
export const THCS_MAX_GRADE = 9;
export const GRADE_LEVELS = Array.from({ length: MAX_GRADE - MIN_GRADE + 1 }, (_, i) => MIN_GRADE + i);

/** Hai cấp học theo Chương trình GDPT 2018 dùng cho Modal chọn khối lớp */
export const GRADE_GROUPS = [
  {
    id: 'THCS',
    label: 'Cấp THCS',
    range: 'Khối 6 – 9',
    grades: [6, 7, 8, 9],
    description: 'Học môn tích hợp KHTN (Lý – Hóa – Sinh), Toán, Tin học, Công nghệ',
  },
  {
    id: 'THPT',
    label: 'Cấp THPT',
    range: 'Khối 10 – 12',
    grades: [10, 11, 12],
    description: 'Tách chuyên sâu Vật lý, Hóa học, Sinh học, Toán, Tin học, Công nghệ & Đề chuẩn 2025',
  },
];

export function getEducationLevel(grade) {
  const g = Number(grade);
  if (!g) return '';
  return g <= THCS_MAX_GRADE ? 'THCS' : 'THPT';
}

/** Mô tả chuyên ngành ngắn cho 8 môn học trên Góc học tập */
export const DISCIPLINE_BLURBS = {
  PHYSICS: 'Cơ học, Quang học, Sóng',
  CHEMISTRY: 'Phản ứng, Cân bằng, Điện hóa',
  BIOLOGY: 'Tế bào, Di truyền, Sinh thái',
  ASTRONOMY: 'Hệ Mặt Trời, Quỹ đạo, Kepler',
  COMPUTER_SCIENCE: 'Thuật toán, Đồ thị, Dữ liệu',
  ELECTRICAL_ENG: 'Mạch điện, Điện tử, Tín hiệu',
  MECHANICS_ROBOTICS: 'Cơ cấu, Robot, Điều khiển PID',
  APPLIED_MATH: 'Hàm số, Xác suất, Vectơ',
};

/** Các môn thuộc môn tích hợp KHTN ở cấp THCS (6–9) */
export const KHTN_DISCIPLINES = ['PHYSICS', 'CHEMISTRY', 'BIOLOGY', 'ASTRONOMY'];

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
    label: 'Trắc nghiệm 4 lựa chọn (Phần I)',
    shortLabel: 'Trắc nghiệm',
  },
  TRUE_FALSE_GROUP: {
    code: 'TRUE_FALSE_GROUP',
    label: 'Đúng/Sai chùm 4 ý a–d (Phần II · 2025)',
    shortLabel: 'Đúng/Sai 4 ý',
  },
  NUMERIC: {
    code: 'NUMERIC',
    label: 'Trả lời ngắn nhập số (Phần III)',
    shortLabel: 'Nhập số',
  },
  FILL_BLANK: {
    code: 'FILL_BLANK',
    label: 'Trả lời ngắn điền khuyết (Phần III)',
    shortLabel: 'Điền khuyết',
  },
  TRUE_FALSE: {
    code: 'TRUE_FALSE',
    label: 'Nhận định Đúng / Sai đơn',
    shortLabel: 'Đúng / Sai',
  },
};

export const BLOOM_META = {
  REMEMBER: {
    code: 'REMEMBER',
    label: 'Biết',
    shortLabel: 'Biết',
    badgeClass:
      'bg-slate-100 text-slate-700 border-slate-300 dark:bg-slate-800/80 dark:text-slate-200 dark:border-slate-600',
    lightColor: '#475569',
    darkColor: '#94A3B8',
  },
  UNDERSTAND: {
    code: 'UNDERSTAND',
    label: 'Hiểu',
    shortLabel: 'Hiểu',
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
    label: 'Vận dụng cao',
    shortLabel: 'VD cao',
    badgeClass:
      'bg-[#FEF3C7] text-[#B45309] border-[#FCD34D] dark:bg-[#F59E0B]/15 dark:text-[#FBBF24] dark:border-[#FBBF24]/35',
    lightColor: '#B45309',
    darkColor: '#FBBF24',
  },
};

export const BLOOM_ORDER = ['REMEMBER', 'UNDERSTAND', 'APPLY', 'ANALYZE'];

export const TEXTBOOKS = [
  { code: 'KNTT', shortLabel: 'KNTT', name: 'Kết nối tri thức với cuộc sống' },
  { code: 'CTST', shortLabel: 'CTST', name: 'Chân trời sáng tạo' },
  { code: 'CD', shortLabel: 'Cánh diều', name: 'Cánh diều' },
];

export const TEXTBOOK_CODES = TEXTBOOKS.map((tb) => tb.code);

export function getTextbookName(code) {
  return TEXTBOOKS.find((tb) => tb.code === code)?.name || TEXTBOOKS[0].name;
}

export const TEXTBOOK_STORAGE_KEY = 'stem_preferred_textbook';

export function getStoredTextbook() {
  if (typeof window === 'undefined') return 'KNTT';
  const saved = window.localStorage.getItem(TEXTBOOK_STORAGE_KEY);
  return TEXTBOOK_CODES.includes(saved) ? saved : 'KNTT';
}

export function setStoredTextbook(code) {
  if (typeof window === 'undefined') return;
  if (TEXTBOOK_CODES.includes(code)) {
    window.localStorage.setItem(TEXTBOOK_STORAGE_KEY, code);
  }
}

export const CURRICULUM_TRACK_META = {
  CORE: {
    code: 'CORE',
    label: 'Chính khóa',
    badgeClass:
      'bg-primary-soft text-primary border-blue-200 dark:border-blue-800',
  },
  ELECTIVE_TOPIC: {
    code: 'ELECTIVE_TOPIC',
    label: 'Chuyên đề học tập',
    badgeClass:
      'bg-ai-soft text-ai border-amber-300 dark:border-amber-700/80',
  },
  STEM_CLUB: {
    code: 'STEM_CLUB',
    label: 'CLB STEM (CV 3089)',
    badgeClass:
      'bg-accent-soft text-accent border-orange-300 dark:border-orange-800',
  },
};

export const ASSESSMENT_TYPE_META = {
  TX: {
    code: 'TX',
    label: 'Thường xuyên (×1)',
    shortLabel: 'ĐĐGtx ×1',
    coeff: 1,
    badgeClass: 'bg-subtle text-ink-secondary border-borderline',
  },
  GK: {
    code: 'GK',
    label: 'Giữa kỳ (×2)',
    shortLabel: 'ĐĐGgk ×2',
    coeff: 2,
    badgeClass: 'bg-primary-soft text-primary border-blue-200 dark:border-blue-800',
  },
  CK: {
    code: 'CK',
    label: 'Cuối kỳ (×3)',
    shortLabel: 'ĐĐGck ×3',
    coeff: 3,
    badgeClass: 'bg-accent-soft text-accent border-orange-300 dark:border-orange-800',
  },
  PRACTICE: {
    code: 'PRACTICE',
    label: 'Luyện tập tự do',
    shortLabel: 'Luyện tập',
    coeff: 0,
    badgeClass: 'bg-subtle text-ink-muted border-borderline',
  },
};

export const TT22_RANK_META = {
  TOT: {
    code: 'TOT',
    label: 'Tốt',
    range: '≥ 8.0',
    colorVar: 'var(--tt22-tot)',
    chartColor: '#059669',
    badgeClass:
      'bg-emerald-50 text-[#059669] border-emerald-300 dark:bg-emerald-500/15 dark:text-[#34D399] dark:border-emerald-700',
  },
  KHA: {
    code: 'KHA',
    label: 'Khá',
    range: '6.5 – 7.9',
    colorVar: 'var(--tt22-kha)',
    chartColor: '#1D4ED8',
    badgeClass:
      'bg-blue-50 text-[#1D4ED8] border-blue-300 dark:bg-blue-500/15 dark:text-[#60A5FA] dark:border-blue-700',
  },
  DAT: {
    code: 'DAT',
    label: 'Đạt',
    range: '5.0 – 6.4',
    colorVar: 'var(--tt22-dat)',
    chartColor: '#D97706',
    badgeClass:
      'bg-amber-50 text-[#D97706] border-amber-300 dark:bg-amber-500/15 dark:text-[#FBBF24] dark:border-amber-700',
  },
  CHUA_DAT: {
    code: 'CHUA_DAT',
    label: 'Chưa đạt',
    range: '< 5.0',
    colorVar: 'var(--tt22-chuadat)',
    chartColor: '#DC2626',
    badgeClass:
      'bg-red-50 text-[#DC2626] border-red-300 dark:bg-red-500/15 dark:text-[#F87171] dark:border-red-700',
  },
  CHUA_CO: {
    code: 'CHUA_CO',
    label: 'Chưa xếp loại',
    range: '—',
    colorVar: 'var(--text-muted)',
    chartColor: '#71717A',
    badgeClass: 'bg-subtle text-ink-muted border-borderline',
  },
};

export const EXAM_PART_META = {
  1: {
    part: 1,
    shortTitle: 'Phần I · Trắc nghiệm A/B/C/D',
    title: 'Phần I — Trắc nghiệm nhiều phương án lựa chọn',
  },
  2: {
    part: 2,
    shortTitle: 'Phần II · Đúng/Sai chùm 4 ý',
    title: 'Phần II — Trắc nghiệm Đúng/Sai chùm 4 ý (a, b, c, d)',
  },
  3: {
    part: 3,
    shortTitle: 'Phần III · Trả lời ngắn',
    title: 'Phần III — Trắc nghiệm Trả lời ngắn',
  },
};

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
  { id: 'engage', step: 1, key: 'CV 3089 • Engage', label: '1. Xác định vấn đề' },
  { id: 'explore', step: 2, key: 'CV 3089 • Explore', label: '2. Khám phá thực nghiệm' },
  { id: 'explain', step: 3, key: 'CV 3089 • Explain', label: '3. Nghiên cứu kiến thức nền' },
  { id: 'elaborate', step: 4, key: 'CV 3089 • Elaborate', label: '4. Vận dụng & Cornell' },
  { id: 'evaluate', step: 5, key: 'CV 3089 • Evaluate', label: '5. Kiểm tra đánh giá' },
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
    grid: isDark ? '#2B354C' : '#E8E3D8',
    border: isDark ? '#2B354C' : '#E4DFD3',
    axis: isDark ? '#A6B0C7' : '#535A6E',
    axisText: isDark ? '#A6B0C7' : '#535A6E',
    tooltipBg: isDark ? '#1A2030' : '#FFFFFF',
    tooltipBorder: isDark ? '#394663' : '#D2CBB9',
    tooltipText: isDark ? '#F4F6FB' : '#1A1D26',
    primary: isDark ? '#3B82F6' : '#2563EB',
    primaryBar: isDark ? '#60A5FA' : '#2563EB',
    accent: isDark ? '#34D399' : '#10B981',
    accentBar: isDark ? '#34D399' : '#10B981',
    amber: isDark ? '#FB923C' : '#F97316',
    amberBar: isDark ? '#FB923C' : '#F97316',
    danger: isDark ? '#F87171' : '#EF4444',
    success: isDark ? '#34D399' : '#10B981',
  };
}

/** Kích hoạt hiệu ứng ăn mừng pháo giấy nhẹ toàn cục (ConfettiBurst trong AppShell) */
export function triggerCelebration() {
  if (typeof window !== 'undefined') {
    window.dispatchEvent(new CustomEvent('stem:celebrate'));
  }
}

export const DISCIPLINE_META = {
  PHYSICS: {
    code: 'PHYSICS',
    name: 'Vật lý',
    shortName: 'Vật lý',
    subjectCode: 'SCI',
    color: '#0284C7',
    darkColor: '#38BDF8',
    lipLight: '#0369A1',
    lipDark: '#0284C7',
    softBg: 'bg-sky-50 dark:bg-sky-500/20',
    iconBadgeClass:
      'bg-sky-100/90 border-sky-400/90 dark:bg-sky-500/25 dark:border-sky-400/75',
  },
  CHEMISTRY: {
    code: 'CHEMISTRY',
    name: 'Hóa học',
    shortName: 'Hóa học',
    subjectCode: 'SCI',
    color: '#059669',
    darkColor: '#34D399',
    lipLight: '#047857',
    lipDark: '#059669',
    softBg: 'bg-emerald-50 dark:bg-emerald-500/20',
    iconBadgeClass:
      'bg-emerald-100/90 border-emerald-400/90 dark:bg-emerald-500/25 dark:border-emerald-400/75',
  },
  BIOLOGY: {
    code: 'BIOLOGY',
    name: 'Sinh học',
    shortName: 'Sinh học',
    subjectCode: 'SCI',
    color: '#16A34A',
    darkColor: '#4ADE80',
    lipLight: '#15803D',
    lipDark: '#16A34A',
    softBg: 'bg-green-50 dark:bg-green-500/20',
    iconBadgeClass:
      'bg-green-100/90 border-green-400/90 dark:bg-green-500/25 dark:border-green-400/75',
  },
  ASTRONOMY: {
    code: 'ASTRONOMY',
    name: 'Thiên văn & KHTĐ',
    shortName: 'Thiên văn',
    subjectCode: 'SCI',
    color: '#4338CA',
    darkColor: '#818CF8',
    lipLight: '#3730A3',
    lipDark: '#4F46E5',
    softBg: 'bg-indigo-50 dark:bg-indigo-500/25',
    iconBadgeClass:
      'bg-indigo-100/90 border-indigo-400/90 dark:bg-indigo-500/25 dark:border-indigo-400/75',
  },
  COMPUTER_SCIENCE: {
    code: 'COMPUTER_SCIENCE',
    name: 'Tin học & Thuật toán',
    shortName: 'Tin học',
    subjectCode: 'TECH',
    color: '#0F766E',
    darkColor: '#2DD4BF',
    lipLight: '#115E59',
    lipDark: '#0D9488',
    softBg: 'bg-teal-50 dark:bg-teal-500/20',
    iconBadgeClass:
      'bg-teal-100/90 border-teal-400/90 dark:bg-teal-500/25 dark:border-teal-400/75',
  },
  ELECTRICAL_ENG: {
    code: 'ELECTRICAL_ENG',
    name: 'Kỹ thuật Điện – Điện tử',
    shortName: 'Điện – Điện tử',
    subjectCode: 'ENG',
    color: '#D97706',
    darkColor: '#FBBF24',
    lipLight: '#B45309',
    lipDark: '#D97706',
    softBg: 'bg-amber-50 dark:bg-amber-500/20',
    iconBadgeClass:
      'bg-amber-100/90 border-amber-400/90 dark:bg-amber-500/25 dark:border-amber-400/75',
  },
  MECHANICS_ROBOTICS: {
    code: 'MECHANICS_ROBOTICS',
    name: 'Cơ khí & Robotics',
    shortName: 'Robotics',
    subjectCode: 'ENG',
    color: '#EA580C',
    darkColor: '#FB923C',
    lipLight: '#C2410C',
    lipDark: '#EA580C',
    softBg: 'bg-orange-50 dark:bg-orange-500/20',
    iconBadgeClass:
      'bg-orange-100/90 border-orange-400/90 dark:bg-orange-500/25 dark:border-orange-400/75',
  },
  APPLIED_MATH: {
    code: 'APPLIED_MATH',
    name: 'Toán học Ứng dụng',
    shortName: 'Toán học',
    subjectCode: 'MATH',
    color: '#BE123C',
    darkColor: '#FB7185',
    lipLight: '#9F1239',
    lipDark: '#E11D48',
    softBg: 'bg-rose-50 dark:bg-rose-500/20',
    iconBadgeClass:
      'bg-rose-100/90 border-rose-400/90 dark:bg-rose-500/25 dark:border-rose-400/75',
  },
};

/** Trả về màu nhấn chuẩn tương phản cao theo chế độ Sáng (Playful Daylight) / Tối (Cozy Midnight) */
export function getDisciplineColor(code, isDark = false, fallbackColor = '#2563EB') {
  const meta = DISCIPLINE_META[code];
  if (meta) {
    return isDark ? meta.darkColor : meta.color;
  }
  return fallbackColor || (isDark ? '#60A5FA' : '#2563EB');
}

export const SCIENTIFIC_CONSTANTS = [
  { symbol: 'g', name: 'Gia tốc trọng trường chuẩn', value: '9.80665', unit: 'm/s²' },
  { symbol: 'c', name: 'Tốc độ ánh sáng trong chân không', value: '2.99792458e8', unit: 'm/s' },
  { symbol: 'h', name: 'Hằng số Planck', value: '6.62607e-34', unit: 'J·s' },
  { symbol: 'N_A', name: 'Số Avogadro', value: '6.02214e23', unit: 'mol⁻¹' },
  { symbol: 'R', name: 'Hằng số khí lý tưởng', value: '8.31446', unit: 'J/(mol·K)' },
  { symbol: 'k_e', name: 'Hằng số tĩnh điện Coulomb', value: '8.98755e9', unit: 'N·m²/C²' },
  { symbol: '1 AU', name: 'Đơn vị thiên văn Trái Đất–Mặt Trời', value: '1.49598e8', unit: 'km' },
];

export const PERIODIC_ELEMENTS_20 = [
  { z: 1, sym: 'H', name: 'Hydro', mass: '1.008', cfg: '1s¹', group: 'Phi kim' },
  { z: 2, sym: 'He', name: 'Heli', mass: '4.003', cfg: '1s²', group: 'Khí hiếm' },
  { z: 3, sym: 'Li', name: 'Liti', mass: '6.941', cfg: '[He] 2s¹', group: 'Kim loại kiềm' },
  { z: 4, sym: 'Be', name: 'Beri', mass: '9.012', cfg: '[He] 2s²', group: 'Kiềm thổ' },
  { z: 5, sym: 'B', name: 'Bo', mass: '10.81', cfg: '[He] 2s² 2p¹', group: 'Á kim' },
  { z: 6, sym: 'C', name: 'Cacbon', mass: '12.01', cfg: '[He] 2s² 2p²', group: 'Phi kim' },
  { z: 7, sym: 'N', name: 'Nitơ', mass: '14.01', cfg: '[He] 2s² 2p³', group: 'Phi kim' },
  { z: 8, sym: 'O', name: 'Oxi', mass: '16.00', cfg: '[He] 2s² 2p⁴', group: 'Phi kim' },
  { z: 9, sym: 'F', name: 'Flo', mass: '19.00', cfg: '[He] 2s² 2p⁵', group: 'Halogen' },
  { z: 10, sym: 'Ne', name: 'Neon', mass: '20.18', cfg: '[He] 2s² 2p⁶', group: 'Khí hiếm' },
  { z: 11, sym: 'Na', name: 'Natri', mass: '22.99', cfg: '[Ne] 3s¹', group: 'Kim loại kiềm' },
  { z: 12, sym: 'Mg', name: 'Magie', mass: '24.31', cfg: '[Ne] 3s²', group: 'Kiềm thổ' },
  { z: 13, sym: 'Al', name: 'Nhôm', mass: '26.98', cfg: '[Ne] 3s² 3p¹', group: 'Kim loại' },
  { z: 14, sym: 'Si', name: 'Silic', mass: '28.09', cfg: '[Ne] 3s² 3p²', group: 'Á kim' },
  { z: 15, sym: 'P', name: 'Photpho', mass: '30.97', cfg: '[Ne] 3s² 3p³', group: 'Phi kim' },
  { z: 16, sym: 'S', name: 'Lưu huỳnh', mass: '32.06', cfg: '[Ne] 3s² 3p⁴', group: 'Phi kim' },
  { z: 17, sym: 'Cl', name: 'Clo', mass: '35.45', cfg: '[Ne] 3s² 3p⁵', group: 'Halogen' },
  { z: 18, sym: 'Ar', name: 'Argon', mass: '39.95', cfg: '[Ne] 3s² 3p⁶', group: 'Khí hiếm' },
  { z: 19, sym: 'K', name: 'Kali', mass: '39.10', cfg: '[Ar] 4s¹', group: 'Kim loại kiềm' },
  { z: 20, sym: 'Ca', name: 'Canxi', mass: '40.08', cfg: '[Ar] 4s²', group: 'Kiềm thổ' },
];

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
