/**
 * Trung tâm đăng ký (Registry) cho toàn bộ 20 phòng mô phỏng HTML5 Canvas 2D của STEM-EduAI V5.0.
 * Mỗi sim_type khai báo: engine Canvas, tham số mặc định BVA, mô tả bộ điều khiển,
 * danh sách chỉ số Telemetry (tabular-nums), trục đồ thị bảng số liệu và các Nhiệm vụ Lab.
 */

import * as projectileEngine from './engines/projectileEngine';
import * as pendulumEngine from './engines/pendulumEngine';
import * as chemEngine from './engines/chemEngine';
import * as binarySearchEngine from './engines/binarySearchEngine';
import * as sortingEngine from './engines/sortingEngine';
import * as pathfindingEngine from './engines/pathfindingEngine';
import * as logicCircuitEngine from './engines/logicCircuitEngine';
import * as ohmCircuitEngine from './engines/ohmCircuitEngine';
import * as opticsLensEngine from './engines/opticsLensEngine';
import * as parabolaEngine from './engines/parabolaEngine';
import * as trigCircleEngine from './engines/trigCircleEngine';
import * as vector2dEngine from './engines/vector2dEngine';
import * as mendelEngine from './engines/mendelEngine';
import * as keplerEngine from './engines/keplerEngine';
import * as titrationEngine from './engines/titrationEngine';
import * as robotArmEngine from './engines/robotArmEngine';
import * as waveInterferenceEngine from './engines/waveInterferenceEngine';
import * as dnaTranscriptionEngine from './engines/dnaTranscriptionEngine';
import * as galtonBoardEngine from './engines/galtonBoardEngine';
import * as pidControllerEngine from './engines/pidControllerEngine';

export const SIMULATION_REGISTRY = {
  PROJECTILE_MOTION: {
    simType: 'PROJECTILE_MOTION',
    subjectCode: 'SCI',
    shortName: 'Ném xiên 2D & Parabol',
    tagline: 'Khảo sát tầm xa L, độ cao cực đại H và hai góc phụ nhau.',
    engine: projectileEngine,
    animated: true,
    supportsGhost: true,
    defaultParams: { v0: 30, angle: 45, g: 9.8 },
    controls: [
      { key: 'v0', label: 'Vận tốc đầu v₀', unit: 'm/s', type: 'range', min: 5, max: 100, step: 1 },
      { key: 'angle', label: 'Góc ném α', unit: '°', type: 'range', min: 0, max: 90, step: 1 },
      {
        key: 'g',
        label: 'Trọng trường g',
        unit: 'm/s²',
        type: 'range',
        min: 1.6,
        max: 24.8,
        step: 0.1,
        presets: [
          { label: 'Mặt Trăng (1.6)', value: 1.6 },
          { label: 'Trái Đất (9.8)', value: 9.8 },
          { label: 'Sao Mộc (24.8)', value: 24.8 },
        ],
      },
    ],
    telemetry: [
      { key: 'range_m', label: 'Tầm xa L', unit: 'm' },
      { key: 'max_height_m', label: 'Độ cao H', unit: 'm' },
      { key: 'flight_time_s', label: 'Thời gian T', unit: 's' },
      { key: 'vx_ms', label: 'Vận tốc vx', unit: 'm/s' },
    ],
    chartSpec: { xKey: 'angle', xLabel: 'Góc α (°)', yKey: 'range_m', yLabel: 'Tầm xa L (m)' },
    missions: [
      {
        id: 'proj_target_80',
        title: 'Bắn trúng bia mục tiêu 80 m (±3 m)',
        hint: 'Chỉnh v₀ và góc α sao cho tầm xa L ∈ [77 m; 83 m].',
        check: (_p, m) => m.range_m >= 77 && m.range_m <= 83,
      },
      {
        id: 'proj_moon_45',
        title: 'Kiểm chứng tầm xa cực đại trên Mặt Trăng',
        hint: 'Chọn trọng trường Mặt Trăng g = 1.6 m/s², đặt góc α = 45° và đạt L ≥ 200 m.',
        check: (p, m) => Math.abs(Number(p.g) - 1.6) <= 0.05 && Number(p.angle) === 45 && m.range_m >= 200,
      },
    ],
  },

  PENDULUM_ENERGY: {
    simType: 'PENDULUM_ENERGY',
    subjectCode: 'SCI',
    shortName: 'Con lắc đơn & Cơ năng',
    tagline: 'Tích phân RK4 kiểm chứng định luật bảo toàn cơ năng Wđ + Wt.',
    engine: pendulumEngine,
    animated: true,
    defaultParams: { length_m: 2.0, angle_deg: 35, gravity: 9.8, mass_kg: 1.0, damping: 0.0 },
    controls: [
      { key: 'length_m', label: 'Chiều dài dây L', unit: 'm', type: 'range', min: 0.5, max: 4.0, step: 0.1 },
      { key: 'angle_deg', label: 'Góc lệch đầu θ₀', unit: '°', type: 'range', min: 5, max: 75, step: 1 },
      {
        key: 'gravity',
        label: 'Gia tốc trọng trường g',
        unit: 'm/s²',
        type: 'range',
        min: 1.6,
        max: 24.8,
        step: 0.1,
        presets: [
          { label: 'Mặt Trăng (1.6)', value: 1.6 },
          { label: 'Trái Đất (9.8)', value: 9.8 },
        ],
      },
      { key: 'mass_kg', label: 'Khối lượng quả nặng m', unit: 'kg', type: 'range', min: 0.5, max: 5.0, step: 0.5 },
      { key: 'damping', label: 'Hệ số ma sát b', unit: '', type: 'range', min: 0.0, max: 0.15, step: 0.01 },
    ],
    telemetry: [
      { key: 'period_s', label: 'Chu kỳ T', unit: 's' },
      { key: 'v_max_ms', label: 'Vận tốc v_max', unit: 'm/s' },
      { key: 'kinetic_j', label: 'Động năng Wđ', unit: 'J' },
      { key: 'total_energy_j', label: 'Cơ năng W', unit: 'J' },
    ],
    chartSpec: { xKey: 'length_m', xLabel: 'Chiều dài L (m)', yKey: 'period_s', yLabel: 'Chu kỳ T (s)' },
    missions: [
      {
        id: 'pend_period_2s',
        title: 'Chế tạo con lắc đồng hồ có chu kỳ T ≈ 2,0 s',
        hint: 'Trên Trái Đất (g = 9.8), chọn chiều dài dây L ≈ 1,0 m để T ∈ [1.95; 2.05] s.',
        check: (_p, m) => m.period_s >= 1.95 && m.period_s <= 2.05,
      },
      {
        id: 'pend_conserve',
        title: 'Kiểm chứng bảo toàn cơ năng với góc lớn ≥ 50°',
        hint: 'Đặt ma sát b = 0 và góc lệch ban đầu θ₀ ≥ 50° để quan sát W không đổi.',
        check: (p) => Number(p.damping) === 0 && Number(p.angle_deg) >= 50,
      },
    ],
  },

  CHEM_REACTION: {
    simType: 'CHEM_REACTION',
    subjectCode: 'SCI',
    shortName: 'Động học Hóa học & Va chạm',
    tagline: 'Quy tắc Van’t Hoff, nồng độ mol và tác động hạ Ea của chất xúc tác.',
    engine: chemEngine,
    animated: true,
    defaultParams: { temp_c: 25, conc_m: 1.0, catalyst: 0 },
    controls: [
      { key: 'temp_c', label: 'Nhiệt độ dung dịch T', unit: '°C', type: 'range', min: 10, max: 100, step: 1 },
      { key: 'conc_m', label: 'Nồng độ mol C', unit: 'M', type: 'range', min: 0.1, max: 5.0, step: 0.1 },
      {
        key: 'catalyst',
        label: 'Chất xúc tác (hạ năng lượng hoạt hóa Ea)',
        type: 'toggle',
        onLabel: 'Đang dùng xúc tác (Ea = 38 kJ/mol)',
        offLabel: 'Không xúc tác (Ea = 65 kJ/mol)',
      },
    ],
    telemetry: [
      { key: 'rate_rel', label: 'Tốc độ tương đối', unit: '×' },
      { key: 'effective_collisions_pct', label: 'Va chạm hiệu quả', unit: '%' },
      { key: 'ea_kj_mol', label: 'Năng lượng Ea', unit: 'kJ/mol' },
    ],
    chartSpec: { xKey: 'temp_c', xLabel: 'Nhiệt độ (°C)', yKey: 'rate_rel', yLabel: 'Tốc độ (×)' },
    missions: [
      {
        id: 'chem_eff_75',
        title: 'Đạt tỷ lệ va chạm hiệu quả từ 75% trở lên',
        hint: 'Tăng nhiệt độ, nồng độ hoặc bật chất xúc tác để vượt ngưỡng 75%.',
        check: (_p, m) => m.effective_collisions_pct >= 75,
      },
      {
        id: 'chem_cat_low_temp',
        title: 'Đạt tốc độ ≥ 8× ở nhiệt độ vừa phải (T ≤ 45°C)',
        hint: 'Bật chất xúc tác kết hợp nồng độ mol cao mà không cần đun sôi dung dịch.',
        check: (p, m) => Number(p.catalyst) === 1 && Number(p.temp_c) <= 45 && m.rate_rel >= 8,
      },
    ],
  },

  BINARY_SEARCH: {
    simType: 'BINARY_SEARCH',
    subjectCode: 'TECH',
    shortName: 'Tìm kiếm Nhị phân O(log n)',
    tagline: 'Quan sát con trỏ Left – Mid – Right thu hẹp một nửa không gian tìm kiếm.',
    engine: binarySearchEngine,
    animated: true,
    supportsStep: true,
    defaultParams: { array_size: 15, target: 42 },
    controls: [
      { key: 'array_size', label: 'Kích thước mảng n', unit: 'pt', type: 'range', min: 7, max: 31, step: 1 },
      { key: 'target', label: 'Khóa cần tìm K', unit: '', type: 'range', min: 1, max: 99, step: 1 },
    ],
    telemetry: [
      { key: 'steps_taken', label: 'Bước nhị phân', unit: '' },
      { key: 'max_steps_log2', label: 'Giới hạn log₂n+1', unit: '' },
      { key: 'linear_steps', label: 'Bước tuần tự O(n)', unit: '' },
      { key: 'status_label', label: 'Trạng thái', unit: '' },
    ],
    chartSpec: { xKey: 'array_size', xLabel: 'Kích thước n', yKey: 'max_steps_log2', yLabel: 'Bước tối đa' },
    missions: [
      {
        id: 'bs_large_array',
        title: 'Tìm kiếm trên mảng lớn n ≥ 25 với tối đa 5 bước',
        hint: 'Tăng kích thước mảng n ≥ 25 và quan sát giới hạn log₂n + 1 vẫn ≤ 5.',
        check: (p, m) => Number(p.array_size) >= 25 && m.max_steps_log2 <= 5,
      },
      {
        id: 'bs_found_item',
        title: 'Tìm thấy phần tử tồn tại nhanh hơn tìm tuần tự',
        hint: 'Chọn khóa K khớp một phần tử trong nửa phải mảng và chạy tới khi tìm thấy.',
        check: (_p, m) => m.found_index >= 0 && m.steps_taken < m.linear_steps,
      },
    ],
  },

  SORTING_ALGO: {
    simType: 'SORTING_ALGO',
    subjectCode: 'TECH',
    shortName: 'Đấu trường Thuật toán Sắp xếp',
    tagline: 'So sánh Bubble Sort, Selection Sort và Insertion Sort theo số phép so sánh & swap.',
    engine: sortingEngine,
    animated: true,
    supportsStep: true,
    extraActions: [{ id: 'randomize', label: 'Trộn mảng mới' }],
    defaultParams: { array_size: 14, speed: 5, algorithm: 'BUBBLE' },
    controls: [
      {
        key: 'algorithm',
        label: 'Thuật toán sắp xếp',
        type: 'enum',
        options: [
          { value: 'BUBBLE', label: 'Bubble Sort' },
          { value: 'SELECTION', label: 'Selection Sort' },
          { value: 'INSERTION', label: 'Insertion Sort' },
        ],
      },
      { key: 'array_size', label: 'Số phần tử mảng n', unit: 'pt', type: 'range', min: 6, max: 28, step: 1 },
      { key: 'speed', label: 'Tốc độ mô phỏng', unit: '×', type: 'range', min: 1, max: 10, step: 1 },
    ],
    telemetry: [
      { key: 'algorithm', label: 'Thuật toán', unit: '' },
      { key: 'comparisons', label: 'Phép so sánh', unit: '' },
      { key: 'swaps', label: 'Phép hoán vị', unit: '' },
      { key: 'progress_pct', label: 'Tiến độ', unit: '%' },
    ],
    chartSpec: { xKey: 'array_size', xLabel: 'Số phần tử n', yKey: 'comparisons', yLabel: 'Phép so sánh' },
    missions: [
      {
        id: 'sort_selection_swaps',
        title: 'Chứng minh Selection Sort hoán vị ≤ n - 1 lần',
        hint: 'Chọn Selection Sort và chạy hoàn tất 100% để kiểm chứng số lần hoán vị.',
        check: (p, m) => p.algorithm === 'SELECTION' && m.is_sorted && m.swaps <= Number(p.array_size) - 1,
      },
      {
        id: 'sort_complete_20',
        title: 'Hoàn tất sắp xếp mảng kích thước lớn (n ≥ 18)',
        hint: 'Tăng n ≥ 18, tăng tốc độ và chờ thuật toán sắp xong 100%.',
        check: (p, m) => Number(p.array_size) >= 18 && m.is_sorted,
      },
    ],
  },

  PATHFINDING_GRID: {
    simType: 'PATHFINDING_GRID',
    subjectCode: 'TECH',
    shortName: 'Tìm đường Đồ thị Lưới 2D',
    tagline: 'Vẽ tường trực tiếp bằng chuột để so sánh BFS, DFS và Dijkstra.',
    engine: pathfindingEngine,
    animated: true,
    supportsStep: true,
    extraActions: [
      { id: 'sample_maze', label: 'Mê cung mẫu' },
      { id: 'clear_walls', label: 'Xóa tường' },
    ],
    defaultParams: { grid_cols: 16, grid_rows: 10, algorithm: 'BFS' },
    controls: [
      {
        key: 'algorithm',
        label: 'Thuật toán duyệt đồ thị',
        type: 'enum',
        options: [
          { value: 'BFS', label: 'BFS (Rộng)' },
          { value: 'DFS', label: 'DFS (Sâu)' },
          { value: 'DIJKSTRA', label: 'Dijkstra' },
        ],
      },
      { key: 'grid_cols', label: 'Số cột bản đồ', unit: 'cột', type: 'range', min: 10, max: 24, step: 1 },
      { key: 'grid_rows', label: 'Số hàng bản đồ', unit: 'hàng', type: 'range', min: 8, max: 14, step: 1 },
    ],
    telemetry: [
      { key: 'algorithm', label: 'Thuật toán', unit: '' },
      { key: 'visited_count', label: 'Ô đã duyệt', unit: '' },
      { key: 'path_length', label: 'Độ dài đường', unit: 'bước' },
      { key: 'reachable', label: 'Kết quả', unit: '' },
    ],
    chartSpec: { xKey: 'visited_count', xLabel: 'Số ô đã duyệt', yKey: 'path_length', yLabel: 'Độ dài đường đi' },
    missions: [
      {
        id: 'path_bfs_found',
        title: 'Tìm đường ngắn nhất qua mê cung bằng BFS',
        hint: 'Chọn BFS, giữ mê cung mẫu (hoặc tự vẽ tường) và chạy đến khi hoàn tất.',
        check: (p, m) => p.algorithm === 'BFS' && m.path_length > 0 && m.wall_count >= 4,
      },
      {
        id: 'path_compare_dfs',
        title: 'So sánh đường đi của DFS hoặc Dijkstra trên bản đồ có vật cản',
        hint: 'Chuyển sang DFS hoặc Dijkstra và quan sát số ô đã duyệt cùng độ dài đường đi.',
        check: (p, m) => (p.algorithm === 'DFS' || p.algorithm === 'DIJKSTRA') && m.path_length > 0,
      },
    ],
  },

  LOGIC_CIRCUIT: {
    simType: 'LOGIC_CIRCUIT',
    subjectCode: 'ENG',
    shortName: 'Cổng Logic Số & Bảng Chân trị',
    tagline: 'Thực hành 6 cổng AND, OR, XOR, NOT, NAND, NOR với bảng chân trị động.',
    engine: logicCircuitEngine,
    animated: true,
    defaultParams: { gate: 'AND', input_a: 1, input_b: 0 },
    controls: [
      {
        key: 'gate',
        label: 'Loại cổng logic',
        type: 'enum',
        options: [
          { value: 'AND', label: 'AND' },
          { value: 'OR', label: 'OR' },
          { value: 'XOR', label: 'XOR' },
          { value: 'NOT', label: 'NOT' },
          { value: 'NAND', label: 'NAND' },
          { value: 'NOR', label: 'NOR' },
        ],
      },
      { key: 'input_a', label: 'Ngõ vào bit A', type: 'toggle', onLabel: 'A = 1 (HIGH)', offLabel: 'A = 0 (LOW)' },
      { key: 'input_b', label: 'Ngõ vào bit B', type: 'toggle', onLabel: 'B = 1 (HIGH)', offLabel: 'B = 0 (LOW)' },
    ],
    telemetry: [
      { key: 'gate', label: 'Cổng đang chọn', unit: '' },
      { key: 'formula', label: 'Biểu thức Boole', unit: '' },
      { key: 'led_output', label: 'Ngõ ra LED Y', unit: '' },
    ],
    chartSpec: { xKey: 'input_a', xLabel: 'Bit A', yKey: 'led_output', yLabel: 'Ngõ ra Y' },
    missions: [
      {
        id: 'logic_xor_diff',
        title: 'Kích sáng LED Y = 1 khi A = 1, B = 0 với cổng XOR',
        hint: 'Chọn cổng XOR và bật công tắc A = 1, B = 0.',
        check: (p, m) => p.gate === 'XOR' && Number(p.input_a) === 1 && Number(p.input_b) === 0 && m.led_output === 1,
      },
      {
        id: 'logic_nand_low',
        title: 'Tìm trạng thái duy nhất làm cổng NAND xuất mức 0',
        hint: 'Chọn cổng NAND và thử các tổ hợp (A, B) để LED tắt (Y = 0).',
        check: (p, m) => p.gate === 'NAND' && m.led_output === 0,
      },
    ],
  },

  OHM_CIRCUIT: {
    simType: 'OHM_CIRCUIT',
    subjectCode: 'ENG',
    shortName: 'Mạch Định luật Ohm & Phân áp',
    tagline: 'Khảo sát dòng điện I, điện áp cầu phân áp U_out và công suất tỏa nhiệt P.',
    engine: ohmCircuitEngine,
    animated: true,
    defaultParams: { voltage_v: 12, r1_ohm: 100, r2_ohm: 200, circuit_mode: 'SERIES' },
    controls: [
      {
        key: 'circuit_mode',
        label: 'Kiểu mắc mạch',
        type: 'enum',
        options: [
          { value: 'SERIES', label: 'Nối tiếp (Phân áp)' },
          { value: 'PARALLEL', label: 'Song song' },
        ],
      },
      { key: 'voltage_v', label: 'Điện áp nguồn U', unit: 'V', type: 'range', min: 1, max: 24, step: 0.5 },
      { key: 'r1_ohm', label: 'Điện trở R₁', unit: 'Ω', type: 'range', min: 10, max: 1000, step: 10 },
      { key: 'r2_ohm', label: 'Điện trở cảm biến R₂', unit: 'Ω', type: 'range', min: 10, max: 1000, step: 10 },
    ],
    telemetry: [
      { key: 'r_eq_ohm', label: 'R tương đương', unit: 'Ω' },
      { key: 'current_ma', label: 'Cường độ I', unit: 'mA' },
      { key: 'u2_v', label: 'Điện áp U₂', unit: 'V' },
      { key: 'power_w', label: 'Công suất P', unit: 'W' },
    ],
    chartSpec: { xKey: 'voltage_v', xLabel: 'Điện áp U (V)', yKey: 'current_ma', yLabel: 'Dòng điện I (mA)' },
    missions: [
      {
        id: 'ohm_divider_half',
        title: 'Thiết kế cầu phân áp giảm đúng một nửa điện áp nguồn',
        hint: 'Chọn mạch Nối tiếp và chỉnh R₁ = R₂ sao cho U₂ = U / 2 (±0.1 V).',
        check: (p, m) => p.circuit_mode === 'SERIES' && Math.abs(m.u2_v - Number(p.voltage_v) / 2) <= 0.1,
      },
      {
        id: 'ohm_parallel_req',
        title: 'Chứng minh R tương đương mắc song song luôn nhỏ hơn min(R₁, R₂)',
        hint: 'Chuyển sang chế độ Song song và kiểm tra R_eq < min(R₁, R₂).',
        check: (p, m) => p.circuit_mode === 'PARALLEL' && m.r_eq_ohm < Math.min(Number(p.r1_ohm), Number(p.r2_ohm)),
      },
    ],
  },

  OPTICS_LENS: {
    simType: 'OPTICS_LENS',
    subjectCode: 'ENG',
    shortName: 'Thấu kính Hội tụ & Phân kỳ',
    tagline: 'Dựng 3 tia sáng đặc biệt và khảo sát tính chất ảnh thật, ảnh ảo, độ phóng đại k.',
    engine: opticsLensEngine,
    animated: false,
    defaultParams: { focal_cm: 12, object_dist_cm: 24, object_height_cm: 5 },
    controls: [
      {
        key: 'focal_cm',
        label: 'Tiêu cự f (f > 0 hội tụ, f < 0 phân kỳ)',
        unit: 'cm',
        type: 'range',
        min: -30,
        max: 30,
        step: 1,
        skipZero: true,
        presets: [
          { label: 'Phân kỳ (-15)', value: -15 },
          { label: 'Hội tụ (+12)', value: 12 },
          { label: 'Hội tụ (+20)', value: 20 },
        ],
      },
      { key: 'object_dist_cm', label: 'Khoảng cách vật d', unit: 'cm', type: 'range', min: 5, max: 50, step: 1 },
      { key: 'object_height_cm', label: 'Chiều cao vật h', unit: 'cm', type: 'range', min: 1, max: 10, step: 0.5 },
    ],
    telemetry: [
      { key: 'd_prime_cm', label: "Khoảng cách ảnh d'", unit: 'cm' },
      { key: 'magnification_k', label: 'Độ phóng đại k', unit: '×' },
      { key: 'image_height_cm', label: "Chiều cao ảnh h'", unit: 'cm' },
      { key: 'image_nature', label: 'Tính chất ảnh', unit: '' },
    ],
    chartSpec: { xKey: 'object_dist_cm', xLabel: 'Khoảng cách vật d (cm)', yKey: 'd_prime_cm', yLabel: "Vị trí ảnh d' (cm)" },
    missions: [
      {
        id: 'optics_magnifier',
        title: 'Chế độ Kính lúp: tạo ảnh ảo phóng to lớn hơn vật',
        hint: 'Dùng thấu kính hội tụ (f > 0) và đưa vật vào trong tiêu cự (d < f).',
        check: (p, m) => Number(p.focal_cm) > 0 && !m.is_infinity && m.d_prime_cm < 0 && m.magnification_k > 1,
      },
      {
        id: 'optics_2f_equal',
        title: 'Tạo ảnh thật ngược chiều cao bằng vật (d = 2f)',
        hint: 'Chọn f > 0 và đặt d = 2f sao cho độ phóng đại k ≈ -1.',
        check: (p, m) => Number(p.focal_cm) > 0 && !m.is_infinity && Math.abs(m.magnification_k + 1) <= 0.05,
      },
    ],
  },

  GRAPH_FUNCTION: {
    simType: 'GRAPH_FUNCTION',
    subjectCode: 'MATH',
    shortName: 'Khảo sát Hàm bậc hai Parabol',
    tagline: 'Phân tích đỉnh I, trục đối xứng, biệt thức Δ và chốt đồ thị so sánh.',
    engine: parabolaEngine,
    animated: false,
    supportsGhost: true,
    defaultParams: { a: 1, b: -2, c: -3 },
    controls: [
      { key: 'a', label: 'Hệ số bậc hai a', unit: '', type: 'range', min: -5, max: 5, step: 0.5 },
      { key: 'b', label: 'Hệ số bậc nhất b', unit: '', type: 'range', min: -10, max: 10, step: 0.5 },
      { key: 'c', label: 'Hệ số tự do c', unit: '', type: 'range', min: -10, max: 10, step: 0.5 },
    ],
    telemetry: [
      { key: 'vertex_label', label: 'Tọa độ đỉnh', unit: '' },
      { key: 'delta', label: 'Biệt thức Δ', unit: '' },
      { key: 'roots_label', label: 'Giao trục Ox', unit: '' },
      { key: 'concavity', label: 'Dạng đồ thị', unit: '' },
    ],
    chartSpec: { xKey: 'b', xLabel: 'Hệ số b', yKey: 'delta', yLabel: 'Biệt thức Δ' },
    missions: [
      {
        id: 'graph_quad1',
        title: 'Đặt đỉnh Parabol nằm trong góc phần tư thứ I (x_I > 0, y_I > 0)',
        hint: 'Chọn a > 0, b < 0 và điều chỉnh c sao cho tung độ đỉnh dương.',
        check: (p, m) => Number(p.a) > 0 && Array.isArray(m.vertex) && m.vertex[0] > 0 && m.vertex[1] > 0,
      },
      {
        id: 'graph_tangent',
        title: 'Cấu hình Parabol tiếp xúc trục hoành Ox (Δ = 0)',
        hint: 'Chỉnh a, b, c sao cho Δ = b² - 4ac = 0 (ví dụ a = 1, b = -4, c = 4).',
        check: (p, m) => Math.abs(Number(p.a)) > 0.01 && Math.abs(m.delta) <= 0.01,
      },
    ],
  },

  TRIG_UNIT_CIRCLE: {
    simType: 'TRIG_UNIT_CIRCLE',
    subjectCode: 'MATH',
    shortName: 'Vòng tròn Lượng giác & Sóng Sin',
    tagline: 'Liên kết điểm quay trên đường tròn đơn vị với đồ thị sin(θ), cos(θ) và tan(θ).',
    engine: trigCircleEngine,
    animated: true,
    defaultParams: { angle_deg: 45, amplitude: 1.0, omega: 1.0 },
    controls: [
      {
        key: 'angle_deg',
        label: 'Góc pha θ',
        unit: '°',
        type: 'range',
        min: 0,
        max: 360,
        step: 1,
        presets: [
          { label: '30°', value: 30 },
          { label: '45°', value: 45 },
          { label: '90°', value: 90 },
          { label: '180°', value: 180 },
        ],
      },
      { key: 'amplitude', label: 'Biên độ sóng A', unit: '', type: 'range', min: 0.5, max: 3.0, step: 0.1 },
      { key: 'omega', label: 'Tần số góc ω', unit: 'rad/s', type: 'range', min: 0.5, max: 4.0, step: 0.5 },
    ],
    telemetry: [
      { key: 'angle_deg', label: 'Góc θ', unit: '°' },
      { key: 'sin_val', label: 'sin(θ)', unit: '' },
      { key: 'cos_val', label: 'cos(θ)', unit: '' },
      { key: 'tan_val', label: 'tan(θ)', unit: '' },
    ],
    chartSpec: { xKey: 'angle_deg', xLabel: 'Góc θ (°)', yKey: 'sin_val', yLabel: 'Giá trị sin(θ)' },
    missions: [
      {
        id: 'trig_sin_eq_cos',
        title: 'Tìm góc phần tư I có sin(θ) ≈ cos(θ) (θ ≈ 45°)',
        hint: 'Đặt góc θ = 45° (hoặc tạm dừng gần 45°) để thấy hai cạnh góc vuông bằng nhau.',
        check: (_p, m) => Math.abs(m.sin_val - m.cos_val) <= 0.04 && m.sin_val > 0.5,
      },
      {
        id: 'trig_asymptote',
        title: 'Quan sát điểm gián đoạn tan(θ) tại góc vuông 90° hoặc 270°',
        hint: 'Đặt góc θ = 90° (tạm dừng quay) để thấy cos(θ) = 0 khiến tan(θ) không xác định.',
        check: (_p, m) => m.tan_val === 'Không xác định',
      },
    ],
  },

  VECTOR_2D: {
    simType: 'VECTOR_2D',
    subjectCode: 'MATH',
    shortName: 'Vectơ 2D & Tích vô hướng',
    tagline: 'Kéo thả đầu mũi tên u, v kiểm chứng quy tắc hình bình hành và góc kẹp θ.',
    engine: vector2dEngine,
    animated: false,
    defaultParams: { ax: 4, ay: 2, bx: 1, by: 5, op_mode: 'ADD' },
    controls: [
      {
        key: 'op_mode',
        label: 'Phép toán vectơ',
        type: 'enum',
        options: [
          { value: 'ADD', label: 'Tổng u + v' },
          { value: 'SUB', label: 'Hiệu u - v' },
        ],
      },
      { key: 'ax', label: 'Hoành độ u (ax)', unit: '', type: 'range', min: -8, max: 8, step: 0.5 },
      { key: 'ay', label: 'Tung độ u (ay)', unit: '', type: 'range', min: -8, max: 8, step: 0.5 },
      { key: 'bx', label: 'Hoành độ v (bx)', unit: '', type: 'range', min: -8, max: 8, step: 0.5 },
      { key: 'by', label: 'Tung độ v (by)', unit: '', type: 'range', min: -8, max: 8, step: 0.5 },
    ],
    telemetry: [
      { key: 'result_coords', label: 'Vectơ kết quả', unit: '' },
      { key: 'mag_result', label: 'Độ lớn |kết quả|', unit: '' },
      { key: 'dot_product', label: 'Tích vô hướng u·v', unit: '' },
      { key: 'angle_label', label: 'Góc kẹp θ', unit: '' },
    ],
    chartSpec: { xKey: 'angle_deg', xLabel: 'Góc kẹp θ (°)', yKey: 'dot_product', yLabel: 'Tích vô hướng u·v' },
    missions: [
      {
        id: 'vec_orthogonal',
        title: 'Dựng hai vectơ vuông góc nhau (u · v = 0)',
        hint: 'Kéo hoặc chỉnh u(3; 4) và v(-4; 3) để tích vô hướng bằng 0 và góc θ = 90°.',
        check: (_p, m) => m.is_orthogonal,
      },
      {
        id: 'vec_cancel_zero',
        title: 'Tạo hai vectơ đối nhau triệt tiêu hoàn toàn (|u + v| = 0)',
        hint: 'Chọn chế độ Tổng u + v và đặt v = -u (với u ≠ 0).',
        check: (p, m) => p.op_mode === 'ADD' && m.mag_u > 0.5 && m.mag_result <= 0.01,
      },
    ],
  },

  MENDEL_GENETICS: {
    simType: 'MENDEL_GENETICS',
    subjectCode: 'SCI',
    disciplineCode: 'BIOLOGY',
    shortName: 'Di truyền Mendel & Punnett',
    tagline: 'Lập bảng Punnett, mô phỏng thụ phấn N hạt đậu và kiểm định Chi-square χ².',
    engine: mendelEngine,
    animated: true,
    extraActions: [{ id: 'resample', label: 'Lai mẫu mới' }],
    defaultParams: { parent1_geno: 'Aa', parent2_geno: 'Aa', sample_size: 120 },
    controls: [
      {
        key: 'parent1_geno',
        label: 'Kiểu gen Bố (P₁)',
        type: 'enum',
        options: [
          { value: 'AA', label: 'AA (Thuần trội)' },
          { value: 'Aa', label: 'Aa (Dị hợp)' },
          { value: 'aa', label: 'aa (Lặn)' },
        ],
      },
      {
        key: 'parent2_geno',
        label: 'Kiểu gen Mẹ (P₂)',
        type: 'enum',
        options: [
          { value: 'AA', label: 'AA (Thuần trội)' },
          { value: 'Aa', label: 'Aa (Dị hợp)' },
          { value: 'aa', label: 'aa (Lặn)' },
        ],
      },
      { key: 'sample_size', label: 'Số cá thể đời con N', unit: 'hạt', type: 'range', min: 20, max: 400, step: 20 },
    ],
    telemetry: [
      { key: 'cross_label', label: 'Phép lai', unit: '' },
      { key: 'theo_dom_pct', label: 'Trội lý thuyết', unit: '%' },
      { key: 'obs_dom_pct', label: 'Trội thực nghiệm', unit: '%' },
      { key: 'chi_square', label: 'Chi-square χ²', unit: '' },
    ],
    chartSpec: { xKey: 'sample_size', xLabel: 'Cỡ mẫu N', yKey: 'obs_dom_pct', yLabel: 'Tỷ lệ trội (%)' },
    missions: [
      {
        id: 'mendel_3_1',
        title: 'Kiểm chứng tỷ lệ phân ly 3 : 1 với cỡ mẫu lớn (N ≥ 200)',
        hint: 'Chọn phép lai Aa × Aa, tăng cỡ mẫu N ≥ 200 và quan sát χ² < 3.84.',
        check: (p, m) => p.parent1_geno === 'Aa' && p.parent2_geno === 'Aa' && Number(p.sample_size) >= 200 && m.chi_square < 3.84,
      },
      {
        id: 'mendel_testcross',
        title: 'Thực hiện phép lai phân tích cho tỷ lệ 1 : 1 (50% trội)',
        hint: 'Chọn phép lai giữa một cá thể dị hợp Aa và một cá thể đồng hợp lặn aa.',
        check: (_p, m) => Math.abs(m.theo_dom_pct - 50) < 0.1,
      },
    ],
  },

  KEPLER_ORBIT: {
    simType: 'KEPLER_ORBIT',
    subjectCode: 'SCI',
    disciplineCode: 'ASTRONOMY',
    shortName: 'Quỹ đạo Hành tinh Kepler',
    tagline: 'Chứng minh định luật diện tích (tăng tốc cận nhật) và hệ thức T² = a³.',
    engine: keplerEngine,
    animated: true,
    defaultParams: { semi_major_au: 1.5, eccentricity: 0.45, time_scale: 1.5 },
    controls: [
      {
        key: 'semi_major_au',
        label: 'Bán trục lớn a',
        unit: 'AU',
        type: 'range',
        min: 0.4,
        max: 5.2,
        step: 0.1,
        presets: [
          { label: 'Trái Đất (1.0)', value: 1.0 },
          { label: 'Sao Hỏa (1.5)', value: 1.5 },
          { label: 'Sao Mộc (5.2)', value: 5.2 },
        ],
      },
      { key: 'eccentricity', label: 'Độ lệch tâm e', unit: '', type: 'range', min: 0.0, max: 0.75, step: 0.05 },
      { key: 'time_scale', label: 'Tốc độ thời gian', unit: '×', type: 'range', min: 0.5, max: 4.0, step: 0.5 },
    ],
    telemetry: [
      { key: 'period_yr', label: 'Chu kỳ T', unit: 'năm' },
      { key: 'radius_au', label: 'Khoảng cách r', unit: 'AU' },
      { key: 'velocity_kms', label: 'Vận tốc v', unit: 'km/s' },
      { key: 'perihelion_au', label: 'Cận nhật', unit: 'AU' },
    ],
    chartSpec: { xKey: 'semi_major_au', xLabel: 'Bán trục lớn a (AU)', yKey: 'period_yr', yLabel: 'Chu kỳ T (năm)' },
    missions: [
      {
        id: 'kepler_circle',
        title: 'Thiết lập quỹ đạo tròn hoàn hảo quanh Mặt Trời (e = 0)',
        hint: 'Đưa độ lệch tâm e = 0.0 để thấy khoảng cách r và vận tốc v không đổi.',
        check: (p) => Number(p.eccentricity) <= 0.01,
      },
      {
        id: 'kepler_period_8',
        title: 'Kiểm chứng Định luật III: đạt chu kỳ T ≈ 8,0 năm (a = 4,0 AU)',
        hint: 'Chỉnh bán trục lớn a = 4.0 AU để kiểm tra T = 4^(3/2) = 8.00 năm.',
        check: (_p, m) => Math.abs(m.period_yr - 8.0) <= 0.15,
      },
    ],
  },

  PH_TITRATION: {
    simType: 'PH_TITRATION',
    subjectCode: 'SCI',
    disciplineCode: 'CHEMISTRY',
    shortName: 'Chuẩn độ Axit – Bazơ & pH',
    tagline: 'Buret nhỏ giọt NaOH vào HCl kèm đổi màu chỉ thị và đường cong pH trực tiếp.',
    engine: titrationEngine,
    animated: true,
    defaultParams: { naoh_ml: 0.0, acid_molarity: 0.1, indicator: 'PHENOLPHTHALEIN' },
    controls: [
      {
        key: 'indicator',
        label: 'Chất chỉ thị màu pH',
        type: 'enum',
        options: [
          { value: 'PHENOLPHTHALEIN', label: 'Phenolphtalein' },
          { value: 'LITMUS', label: 'Quỳ tím' },
          { value: 'UNIVERSAL', label: 'Chỉ thị vạn năng' },
        ],
      },
      { key: 'naoh_ml', label: 'Thể tích NaOH 0.1M nhỏ vào', unit: 'mL', type: 'range', min: 0.0, max: 50.0, step: 0.5 },
      { key: 'acid_molarity', label: 'Nồng độ HCl ban đầu (25 mL)', unit: 'M', type: 'range', min: 0.05, max: 0.5, step: 0.05 },
    ],
    telemetry: [
      { key: 'ph_value', label: 'Giá trị pH', unit: '' },
      { key: 'v_eq_ml', label: 'Điểm tương đương', unit: 'mL' },
      { key: 'env_state', label: 'Môi trường', unit: '' },
    ],
    chartSpec: { xKey: 'naoh_ml', xLabel: 'Thể tích NaOH (mL)', yKey: 'ph_value', yLabel: 'Giá trị pH' },
    missions: [
      {
        id: 'titration_eq',
        title: 'Chạm chính xác điểm tương đương trung tính (pH = 7,00)',
        hint: 'Với HCl 0.1M (25 mL), nhỏ đúng V_NaOH = 25.0 mL để đạt pH = 7.00.',
        check: (_p, m) => Math.abs(m.ph_value - 7.0) <= 0.1,
      },
      {
        id: 'titration_base_pink',
        title: 'Quan sát phenolphtalein hóa hồng trong môi trường bazơ (pH ≥ 10)',
        hint: 'Chọn chỉ thị Phenolphtalein và nhỏ vượt quá điểm tương đương sao cho pH ≥ 10.',
        check: (p, m) => p.indicator === 'PHENOLPHTHALEIN' && m.ph_value >= 10.0,
      },
    ],
  },

  ROBOT_ARM_IK: {
    simType: 'ROBOT_ARM_IK',
    subjectCode: 'ENG',
    disciplineCode: 'MECHANICS_ROBOTICS',
    shortName: 'Cánh tay Robot 2-DOF (IK)',
    tagline: 'Click trực tiếp vùng làm việc để giải Động học ngược cho hai khớp servo.',
    engine: robotArmEngine,
    animated: false,
    defaultParams: { l1_cm: 90, l2_cm: 70, theta1_deg: 35, theta2_deg: 45 },
    controls: [
      { key: 'l1_cm', label: 'Chiều dài cánh tay L₁', unit: 'cm', type: 'range', min: 40, max: 120, step: 5 },
      { key: 'l2_cm', label: 'Chiều dài cánh tay L₂', unit: 'cm', type: 'range', min: 30, max: 100, step: 5 },
      { key: 'theta1_deg', label: 'Góc khớp vai θ₁', unit: '°', type: 'range', min: -150, max: 150, step: 1 },
      { key: 'theta2_deg', label: 'Góc khớp khuỷu θ₂', unit: '°', type: 'range', min: -150, max: 150, step: 1 },
    ],
    telemetry: [
      { key: 'end_coords', label: 'Tọa độ đầu gắp', unit: '' },
      { key: 'target_dist_cm', label: 'Cách mục tiêu', unit: 'cm' },
      { key: 'torque_nm', label: 'Mômen ước lượng', unit: 'N·m' },
      { key: 'workspace_status', label: 'Trạng thái', unit: '' },
    ],
    chartSpec: { xKey: 'theta1_deg', xLabel: 'Góc θ₁ (°)', yKey: 'torque_nm', yLabel: 'Mômen (N·m)' },
    missions: [
      {
        id: 'robot_hit_target',
        title: 'Giải Động học ngược chạm chính xác mục tiêu (sai số ≤ 3 cm)',
        hint: 'Nhấp chuột vào một điểm nằm trong hình vành khăn vùng làm việc để cánh tay tự vươn tới.',
        check: (_p, m) => m.reachable && m.target_dist_cm <= 3.0,
      },
      {
        id: 'robot_full_reach',
        title: 'Duỗi thẳng cánh tay đạt tầm với cực đại (θ₂ = 0°)',
        hint: 'Chỉnh góc khuỷu tay θ₂ = 0° và quan sát đầu gắp chạm đúng đường biên ngoài L₁ + L₂.',
        check: (p) => Math.abs(Number(p.theta2_deg)) <= 1,
      },
    ],
  },

  WAVE_INTERFERENCE: {
    simType: 'WAVE_INTERFERENCE',
    subjectCode: 'SCI',
    disciplineCode: 'PHYSICS',
    shortName: 'Giao thoa Sóng cơ 2 Nguồn',
    tagline: 'Kéo điểm đo M đọc hiệu đường đi d₂ − d₁, kiểm chứng vân cực đại và cực tiểu.',
    engine: waveInterferenceEngine,
    animated: true,
    defaultParams: { wavelength_cm: 3.0, source_dist_cm: 14.0, phase_diff_deg: 0 },
    controls: [
      { key: 'wavelength_cm', label: 'Bước sóng λ', unit: 'cm', type: 'range', min: 1.0, max: 6.0, step: 0.2 },
      { key: 'source_dist_cm', label: 'Khoảng cách 2 nguồn S₁S₂', unit: 'cm', type: 'range', min: 6.0, max: 24.0, step: 0.5 },
      {
        key: 'phase_diff_deg',
        label: 'Độ lệch pha Δφ',
        unit: '°',
        type: 'range',
        min: 0,
        max: 180,
        step: 15,
        presets: [
          { label: 'Đồng pha (0°)', value: 0 },
          { label: 'Vuông pha (90°)', value: 90 },
          { label: 'Ngược pha (180°)', value: 180 },
        ],
      },
    ],
    telemetry: [
      { key: 'delta_d_cm', label: 'Hiệu đường đi Δd', unit: 'cm' },
      { key: 'order_k', label: 'Tỷ số Δd/λ', unit: '' },
      { key: 'amplitude_rel', label: 'Biên độ tổng hợp', unit: 'A' },
      { key: 'node_type', label: 'Trạng thái điểm M', unit: '' },
    ],
    chartSpec: { xKey: 'wavelength_cm', xLabel: 'Bước sóng λ (cm)', yKey: 'max_lines_count', yLabel: 'Số vân cực đại' },
    missions: [
      {
        id: 'wave_find_node',
        title: 'Kéo điểm đo M trúng vân cực tiểu giao thoa (biên độ ≤ 0,25 A)',
        hint: 'Kéo chấm tròn M trên mặt nước đến vùng khe tối (hiệu đường đi bán nguyên lần λ khi đồng pha).',
        check: (_p, m) => m.amplitude_rel <= 0.25,
      },
      {
        id: 'wave_dense_fringes',
        title: 'Tăng mật độ vân giao thoa đạt tối thiểu 15 vân cực đại trên S₁S₂',
        hint: 'Giảm bước sóng λ ≤ 2.0 cm hoặc tăng khoảng cách S₁S₂ để xuất hiện nhiều vân cực đại hơn.',
        check: (_p, m) => m.max_lines_count >= 15,
      },
    ],
  },

  DNA_TRANSCRIPTION: {
    simType: 'DNA_TRANSCRIPTION',
    subjectCode: 'SCI',
    disciplineCode: 'BIOLOGY',
    shortName: 'Phiên mã DNA & Dịch mã Protein',
    tagline: 'Chuyển mạch khuôn DNA 3′→5′ sang mRNA, giải mã 64 bộ ba Codon và thử đột biến điểm.',
    engine: dnaTranscriptionEngine,
    animated: true,
    defaultParams: { dna_template: 'TACGGCATGTTAACT', mutation_pos: 0, mutation_base: 'NONE' },
    controls: [
      {
        key: 'dna_template',
        label: 'Mạch khuôn DNA 3′→5′ (12–24 ký tự A/T/G/C)',
        type: 'text',
        minLength: 12,
        maxLength: 24,
        placeholder: 'TACGGCATGTTAACT',
      },
      { key: 'mutation_pos', label: 'Vị trí đột biến thay thế (0 = tắt)', unit: '', type: 'range', min: 0, max: 24, step: 1 },
      {
        key: 'mutation_base',
        label: 'Nuclêôtit thay thế tại vị trí chọn',
        type: 'enum',
        options: [
          { value: 'NONE', label: 'Không đổi' },
          { value: 'A', label: 'A (Adenin)' },
          { value: 'T', label: 'T (Timin)' },
          { value: 'G', label: 'G (Guanin)' },
          { value: 'C', label: 'C (Xitôzin)' },
        ],
      },
    ],
    telemetry: [
      { key: 'dna_length', label: 'Chiều dài DNA', unit: 'nu' },
      { key: 'codon_count', label: 'Số bộ ba Codon', unit: '' },
      { key: 'protein_chain', label: 'Chuỗi Axit Amin', unit: '' },
      { key: 'mutation_type', label: 'Phân loại đột biến', unit: '' },
    ],
    chartSpec: { xKey: 'mutation_pos', xLabel: 'Vị trí đột biến', yKey: 'codon_count', yLabel: 'Số bộ ba' },
    missions: [
      {
        id: 'dna_silent_mutation',
        title: 'Tạo một đột biến đồng nghĩa (Silent) không làm đổi axit amin',
        hint: 'Thử thay đổi nuclêôtit thứ 3 của một bộ ba (ví dụ vị trí 6 hoặc 12) để thấy tính thoái hóa của mã di truyền.',
        check: (_p, m) => String(m.mutation_type || '').includes('đồng nghĩa'),
      },
      {
        id: 'dna_nonsense_stop',
        title: 'Tạo đột biến vô nghĩa xuất hiện bộ ba kết thúc (STOP) sớm',
        hint: 'Thay một nuclêôtit sao cho mRNA tạo ra UAA, UAG hoặc UGA (ví dụ trên mạch mặc định đổi vị trí 10 hoặc 11 sang A/T).',
        check: (_p, m) => String(m.mutation_type || '').includes('vô nghĩa'),
      },
    ],
  },

  PROBABILITY_GALTON: {
    simType: 'PROBABILITY_GALTON',
    subjectCode: 'MATH',
    disciplineCode: 'APPLIED_MATH',
    shortName: 'Bảng Galton & Phân phối Gauss',
    tagline: 'Thả hàng trăm viên bi kiểm chứng Định luật Số lớn và phân phối Nhị thức B(n, p).',
    engine: galtonBoardEngine,
    animated: true,
    extraActions: [
      { id: 'drop_burst', label: 'Thả nhanh +60 bi' },
      { id: 'clear_bins', label: 'Đổ rỗng khay' },
    ],
    defaultParams: { rows: 10, prob_right: 0.5, drop_rate: 6 },
    controls: [
      { key: 'rows', label: 'Số tầng chốt tam giác n', unit: 'tầng', type: 'range', min: 6, max: 14, step: 1 },
      {
        key: 'prob_right',
        label: 'Xác suất nảy sang phải p',
        unit: '',
        type: 'range',
        min: 0.2,
        max: 0.8,
        step: 0.05,
        presets: [
          { label: 'Lệch trái (0.3)', value: 0.3 },
          { label: 'Cân bằng (0.5)', value: 0.5 },
          { label: 'Lệch phải (0.7)', value: 0.7 },
        ],
      },
      { key: 'drop_rate', label: 'Tốc độ thả bi', unit: '×', type: 'range', min: 1, max: 10, step: 1 },
    ],
    telemetry: [
      { key: 'total_balls', label: 'Tổng bi đã rơi', unit: 'bi' },
      { key: 'mean_obs', label: 'Trung bình thực nghiệm', unit: '' },
      { key: 'mean_theo', label: 'Kỳ vọng lý thuyết np', unit: '' },
      { key: 'std_theo', label: 'Độ lệch chuẩn σ', unit: '' },
    ],
    chartSpec: { xKey: 'total_balls', xLabel: 'Tổng số bi', yKey: 'mean_obs', yLabel: 'Trung bình thực nghiệm' },
    missions: [
      {
        id: 'galton_lln_120',
        title: 'Kiểm chứng Định luật Số lớn với ≥ 120 viên bi (|x̄ − np| ≤ 0,45)',
        hint: 'Nhấn "Thả nhanh +60 bi" hai lần và đối chiếu trung bình thực nghiệm với kỳ vọng np.',
        check: (_p, m) => m.total_balls >= 120 && Math.abs(m.mean_obs - m.mean_theo) <= 0.45,
      },
      {
        id: 'galton_skew_right',
        title: 'Khảo sát phân phối lệch phải (p ≥ 0,70 với ≥ 60 viên bi)',
        hint: 'Chọn xác suất nảy phải p ≥ 0.70 và thả ít nhất 60 viên bi.',
        check: (p, m) => Number(p.prob_right) >= 0.7 && m.total_balls >= 60,
      },
    ],
  },

  PID_CONTROLLER: {
    simType: 'PID_CONTROLLER',
    subjectCode: 'ENG',
    disciplineCode: 'MECHANICS_ROBOTICS',
    shortName: 'Điều khiển PID — Drone Giữ Độ cao',
    tagline: 'Chỉnh hệ số Kp, Ki, Kd, kích nhiễu gió đột ngột và đọc độ vọt lố Overshoot %.',
    engine: pidControllerEngine,
    animated: true,
    extraActions: [{ id: 'wind_gust', label: 'Tạo nhiễu gió' }],
    defaultParams: { kp: 3.2, ki: 0.9, kd: 1.6, setpoint: 55 },
    controls: [
      { key: 'kp', label: 'Hệ số Tỷ lệ Kp', unit: '', type: 'range', min: 0.0, max: 10.0, step: 0.2 },
      { key: 'ki', label: 'Hệ số Tích phân Ki', unit: '', type: 'range', min: 0.0, max: 5.0, step: 0.1 },
      { key: 'kd', label: 'Hệ số Vi phân Kd', unit: '', type: 'range', min: 0.0, max: 5.0, step: 0.1 },
      { key: 'setpoint', label: 'Độ cao mục tiêu (Setpoint)', unit: 'm', type: 'range', min: 20, max: 85, step: 5 },
    ],
    telemetry: [
      { key: 'altitude_m', label: 'Độ cao Drone', unit: 'm' },
      { key: 'steady_error_m', label: 'Sai số xác lập', unit: 'm' },
      { key: 'overshoot_pct', label: 'Độ vọt lố', unit: '%' },
      { key: 'settling_time_s', label: 'Thời gian ổn định', unit: '' },
    ],
    chartSpec: { xKey: 'kp', xLabel: 'Hệ số Kp', yKey: 'overshoot_pct', yLabel: 'Độ vọt lố (%)' },
    missions: [
      {
        id: 'pid_stable_flight',
        title: 'Hiệu chỉnh PID ổn định cao độ (|sai số| ≤ 1,5 m và vọt lố < 15%)',
        hint: 'Phối hợp Kp vừa phải (2.5–4.5), Ki > 0.5 để triệt sai số tĩnh và Kd ≥ 1.5 để tắt dao động.',
        check: (_p, m) => Math.abs(m.steady_error_m) <= 1.5 && m.overshoot_pct < 15 && m.settling_time_s !== 'Đang ổn định...',
      },
      {
        id: 'pid_static_error_no_ki',
        title: 'Chứng minh vai trò khâu Tích phân: đặt Ki = 0 và quan sát sai số tĩnh ≥ 2 m',
        hint: 'Kéo Ki về 0.0 và quan sát Drone không thể đạt đúng độ cao Setpoint do trọng lực.',
        check: (p, m) => Number(p.ki) === 0 && Math.abs(m.steady_error_m) >= 2.0,
      },
    ],
  },
};

export function getSimulationSpec(simType) {
  return SIMULATION_REGISTRY[simType] || SIMULATION_REGISTRY.PROJECTILE_MOTION;
}

export function extractInitialParams(simObj) {
  const spec = getSimulationSpec(simObj?.sim_type);
  const base = { ...spec.defaultParams };
  const fromDb = simObj?.default_params_obj || {};
  Object.entries(fromDb).forEach(([k, v]) => {
    if (v && typeof v === 'object' && 'default' in v) {
      base[k] = v.default;
    } else if (typeof v === 'string' || typeof v === 'number' || typeof v === 'boolean') {
      base[k] = v;
    }
  });
  return base;
}

export function getCanvasTheme(isDark) {
  return isDark
    ? {
        isDark: true,
        bg: '#13161E',
        surface: '#1A1E28',
        grid: '#252A36',
        axis: '#71717A',
        border: '#2D3342',
        text: '#F4F4F5',
        muted: '#A1A1AA',
        primary: '#60A5FA',
        accent: '#FB923C',
        amber: '#FBBF24',
        danger: '#F87171',
        success: '#34D399',
      }
    : {
        isDark: false,
        bg: '#FAF9F6',
        surface: '#FFFFFF',
        grid: '#ECEAE3',
        axis: '#71717A',
        border: '#E4E1D8',
        text: '#18181B',
        muted: '#71717A',
        primary: '#1D4ED8',
        accent: '#059669',
        amber: '#EA580C',
        danger: '#DC2626',
        success: '#059669',
      };
}
