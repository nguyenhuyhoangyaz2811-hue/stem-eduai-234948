import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  AlertCircle,
  ArrowLeft,
  BookOpen,
  CheckCircle2,
  ClipboardPlus,
  Download,
  GitCompare,
  Maximize2,
  Minimize2,
  Monitor,
  Pause,
  Play,
  Printer,
  RotateCcw,
  Save,
  SkipForward,
  Trash2,
} from 'lucide-react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import AppShell from '../components/Layout/AppShell';
import {
  extractInitialParams,
  getCanvasTheme,
  getSimulationSpec,
} from '../components/Simulations/simulationRegistry';
import { CardSkeleton } from '../components/UI/Skeleton';
import StudyCompanionDrawer from '../components/UI/StudyCompanionDrawer';
import { useToast } from '../components/UI/Toast';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import {
  APP_RELEASE_LABEL,
  DISCIPLINE_META,
  formatDateTimeVN,
  getChartPalette,
} from '../constants/stemConstants';
import api from '../services/api';

const LOGICAL_W = 760;
const LOGICAL_H = 420;

const PANEL_TABS = [
  { id: 'controls', label: 'Điều khiển' },
  { id: 'missions', label: 'Nhiệm vụ Lab' },
  { id: 'report', label: 'Số liệu & Phiếu' },
];

const DISCIPLINE_ORDER = [
  'PHYSICS',
  'CHEMISTRY',
  'BIOLOGY',
  'ASTRONOMY',
  'COMPUTER_SCIENCE',
  'ELECTRICAL_ENG',
  'MECHANICS_ROBOTICS',
  'APPLIED_MATH',
];

function escapeCsvCell(val) {
  let text = String(val ?? '');
  if (/^[=+\-@\t\r]/.test(text)) {
    text = `'${text}`;
  }
  if (/[",\n]/.test(text)) {
    return `"${text.replace(/"/g, '""')}"`;
  }
  return text;
}

export default function SimulationLabPage() {
  const { simId, id: lessonIdParam } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { isDark } = useTheme();
  const toast = useToast();

  const [allSims, setAllSims] = useState([]);
  const [sim, setSim] = useState(null);
  const [params, setParams] = useState({});
  const [metrics, setMetrics] = useState({});
  const [isPlaying, setIsPlaying] = useState(true);
  const [focusMode, setFocusMode] = useState(false);
  const [presenterMode, setPresenterMode] = useState(false);
  const [activeTab, setActiveTab] = useState('controls');
  const [measurements, setMeasurements] = useState([]);
  const [hypothesis, setHypothesis] = useState('');
  const [conclusion, setConclusion] = useState('');
  const [history, setHistory] = useState([]);
  const [hasGhost, setHasGhost] = useState(false);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const canvasRef = useRef(null);
  const engineStateRef = useRef(null);
  const paramsRef = useRef(params);
  const isPlayingRef = useRef(isPlaying);
  const themeRef = useRef(getCanvasTheme(isDark));
  const sessionStartRef = useRef(Date.now());
  const lastUiSyncRef = useRef(0);
  const prevPassedMissionsRef = useRef(0);
  const prevSimIdRef = useRef(null);

  paramsRef.current = params;
  isPlayingRef.current = isPlaying;
  themeRef.current = getCanvasTheme(isDark);

  const spec = useMemo(() => getSimulationSpec(sim?.sim_type), [sim?.sim_type]);
  const chartPalette = useMemo(() => getChartPalette(isDark), [isDark]);

  // Nạp danh sách toàn bộ 20 phòng mô phỏng cho bộ chọn gom nhóm theo 8 môn học STEM
  useEffect(() => {
    api
      .get('/simulations')
      .then((res) => setAllSims(Array.isArray(res.data) ? res.data : []))
      .catch(() => {});
  }, []);

  const groupedSims = useMemo(() => {
    return DISCIPLINE_ORDER.map((code) => ({
      code,
      label: DISCIPLINE_META[code]?.name || code,
      items: allSims.filter((s) => (s.discipline_code || 'PHYSICS') === code),
    })).filter((g) => g.items.length > 0);
  }, [allSims]);

  const loadSimulation = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const endpoint = simId
        ? `/simulations/${simId}`
        : `/simulations/by-lesson/${lessonIdParam || 1}`;
      const res = await api.get(endpoint);
      const simObj = res.data;
      setSim(simObj);

      const nextSpec = getSimulationSpec(simObj.sim_type);
      const initParams = extractInitialParams(simObj);
      setParams(initParams);
      paramsRef.current = initParams;

      const initState = nextSpec.engine.createInitialState(initParams);
      engineStateRef.current = initState;
      setMetrics(nextSpec.engine.computeMetrics(initParams, initState));
      setIsPlaying(Boolean(nextSpec.animated));
      setMeasurements([]);
      setHasGhost(false);
      setHypothesis('');
      setConclusion('');
      sessionStartRef.current = Date.now();

      const histRes = await api
        .get('/simulations/interactions/me', { params: { sim_id: simObj.sim_id } })
        .catch(() => ({ data: [] }));
      setHistory(Array.isArray(histRes.data) ? histRes.data : []);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không tìm thấy phòng mô phỏng yêu cầu.');
    } finally {
      setLoading(false);
    }
  }, [simId, lessonIdParam]);

  useEffect(() => {
    loadSimulation();
  }, [loadSimulation]);

  // Vòng lặp vẽ HTML5 Canvas 60 FPS HiDPI sạch sẽ, dọn dẹp triệt để khi unmount hoặc đổi mô phỏng
  useEffect(() => {
    if (!sim || !canvasRef.current) return undefined;
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    if (!ctx) return undefined;

    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = LOGICAL_W * dpr;
    canvas.height = LOGICAL_H * dpr;

    if (!engineStateRef.current) {
      engineStateRef.current = spec.engine.createInitialState(paramsRef.current);
    }

    let rafId = 0;
    let prevTime = performance.now();

    const loop = (now) => {
      const dt = Math.min(0.05, Math.max(0.001, (now - prevTime) / 1000));
      prevTime = now;

      const state = engineStateRef.current;
      const curParams = paramsRef.current;

      if (isPlayingRef.current && spec.animated) {
        const res = spec.engine.step(state, curParams, dt);
        if (res?.finished) {
          isPlayingRef.current = false;
          setIsPlaying(false);
        }
      }

      ctx.save();
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      spec.engine.draw(ctx, LOGICAL_W, LOGICAL_H, curParams, state, themeRef.current);
      ctx.restore();

      // Đồng bộ số đo Telemetry về React tối đa ~12 lần/giây để giữ 60 FPS ổn định không tốn CPU
      if (now - lastUiSyncRef.current > 85) {
        lastUiSyncRef.current = now;
        const nextM = spec.engine.computeMetrics(curParams, state);
        setMetrics(nextM);
      }

      rafId = window.requestAnimationFrame(loop);
    };

    rafId = window.requestAnimationFrame(loop);
    return () => {
      window.cancelAnimationFrame(rafId);
    };
  }, [sim, spec]);

  // Cập nhật ngay telemetry mỗi khi người dùng thay đổi thanh trượt/nút bấm
  useEffect(() => {
    if (!sim || !engineStateRef.current) return;
    setMetrics(spec.engine.computeMetrics(params, engineStateRef.current));
  }, [params, sim, spec]);

  const getLogicalPointerPos = (e) => {
    const canvas = canvasRef.current;
    if (!canvas) return { x: 0, y: 0 };
    const rect = canvas.getBoundingClientRect();
    return {
      x: ((e.clientX - rect.left) / rect.width) * LOGICAL_W,
      y: ((e.clientY - rect.top) / rect.height) * LOGICAL_H,
    };
  };

  const handlePointerDown = (e) => {
    if (!spec.engine.onPointerDown || !engineStateRef.current) return;
    e.currentTarget.setPointerCapture?.(e.pointerId);
    spec.engine.onPointerDown(getLogicalPointerPos(e), engineStateRef.current, paramsRef.current, setParams);
    setMetrics(spec.engine.computeMetrics(paramsRef.current, engineStateRef.current));
  };

  const handlePointerMove = (e) => {
    if (!spec.engine.onPointerMove || !engineStateRef.current) return;
    spec.engine.onPointerMove(getLogicalPointerPos(e), engineStateRef.current, paramsRef.current, setParams);
  };

  const handlePointerUp = (e) => {
    if (!spec.engine.onPointerUp || !engineStateRef.current) return;
    spec.engine.onPointerUp(getLogicalPointerPos(e), engineStateRef.current, paramsRef.current, setParams);
  };

  const triggerEngineAction = (actionId) => {
    if (!engineStateRef.current) return;
    if (actionId === 'reset') {
      const defaults = extractInitialParams(sim);
      setParams(defaults);
      paramsRef.current = defaults;
      spec.engine.onAction?.('reset', engineStateRef.current, defaults, setParams);
      setHasGhost(false);
      setIsPlaying(Boolean(spec.animated));
    } else if (actionId === 'snapshot_ghost') {
      spec.engine.onAction?.('snapshot_ghost', engineStateRef.current, paramsRef.current, setParams);
      setHasGhost(true);
      toast.success('Đã chốt đường cong so sánh (nét đứt màu hổ phách).');
    } else if (actionId === 'clear_ghost') {
      spec.engine.onAction?.('clear_ghost', engineStateRef.current, paramsRef.current, setParams);
      setHasGhost(false);
    } else {
      spec.engine.onAction?.(actionId, engineStateRef.current, paramsRef.current, setParams);
    }
    setMetrics(spec.engine.computeMetrics(paramsRef.current, engineStateRef.current));
  };

  const handleControlChange = (ctrl, rawVal) => {
    if (ctrl.type === 'range') {
      let num = Number(rawVal);
      if (ctrl.skipZero && Math.abs(num) < 0.5) {
        num = Number(params[ctrl.key] ?? 1) > 0 ? -1 : 1;
      }
      setParams((prev) => ({ ...prev, [ctrl.key]: num }));
    } else if (ctrl.type === 'toggle') {
      setParams((prev) => ({ ...prev, [ctrl.key]: prev[ctrl.key] ? 0 : 1 }));
    } else {
      setParams((prev) => ({ ...prev, [ctrl.key]: rawVal }));
    }
  };

  const handleRecordPoint = () => {
    const xKey = spec.chartSpec.xKey;
    const yKey = spec.chartSpec.yKey;
    const xVal = xKey in params ? params[xKey] : metrics[xKey];
    const yVal = yKey in metrics ? metrics[yKey] : params[yKey];

    setMeasurements((prev) => [
      ...prev,
      {
        idx: prev.length + 1,
        xVal,
        yVal,
        paramsSnapshot: { ...params },
        metricsSnapshot: { ...metrics },
      },
    ]);
    toast.success(`Đã ghi nhận điểm đo #${measurements.length + 1}.`);
  };

  const handleExportCsv = () => {
    const xLabel = spec.chartSpec.xLabel;
    const yLabel = spec.chartSpec.yLabel;
    const rows =
      measurements.length > 0
        ? measurements.map((m) => [
            m.idx,
            m.xVal,
            m.yVal,
            JSON.stringify(m.paramsSnapshot),
            JSON.stringify(m.metricsSnapshot),
          ])
        : [[1, params[spec.chartSpec.xKey] ?? '', metrics[spec.chartSpec.yKey] ?? '', JSON.stringify(params), JSON.stringify(metrics)]];

    const header = ['STT', xLabel, yLabel, 'Tham so (JSON)', 'Ket qua do (JSON)'];
    const csvLines = [header, ...rows].map((r) => r.map(escapeCsvCell).join(','));
    const blob = new Blob(['\uFEFF' + csvLines.join('\r\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `lab_${sim?.sim_type?.toLowerCase() || 'data'}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleSaveSession = async () => {
    if (!sim) return;
    setSaving(true);
    try {
      const durationSec = Math.max(1, Math.round((Date.now() - sessionStartRef.current) / 1000));
      const res = await api.post('/simulations/interactions', {
        sim_id: sim.sim_id,
        params,
        result_metrics: metrics,
        duration_sec: durationSec,
        hypothesis: hypothesis.trim() || null,
        conclusion: conclusion.trim() || null,
      });
      setHistory((prev) => [res.data, ...prev].slice(0, 15));
      sessionStartRef.current = Date.now();
      toast.success('Đã lưu kết quả thí nghiệm & phiếu thực hành vào hồ sơ!');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Không thể lưu phiên thực hành (kiểm tra biên BVA).');
    } finally {
      setSaving(false);
    }
  };

  const missionResults = useMemo(() => {
    return spec.missions.map((ms) => ({
      ...ms,
      passed: Boolean(ms.check(params, metrics)),
    }));
  }, [spec.missions, params, metrics]);

  const passedMissionCount = missionResults.filter((m) => m.passed).length;

  useEffect(() => {
    const curSimId = sim?.sim_id || null;
    if (prevSimIdRef.current !== curSimId) {
      prevSimIdRef.current = curSimId;
      prevPassedMissionsRef.current = passedMissionCount;
      return;
    }
    if (passedMissionCount > prevPassedMissionsRef.current && typeof window !== 'undefined') {
      window.dispatchEvent(new CustomEvent('stem:celebrate'));
    }
    prevPassedMissionsRef.current = passedMissionCount;
  }, [sim?.sim_id, passedMissionCount]);

  const chartPoints = useMemo(() => {
    return measurements
      .map((m) => ({
        idx: m.idx,
        x: Number(m.xVal),
        y: Number(m.yVal),
      }))
      .filter((pt) => Number.isFinite(pt.x) && Number.isFinite(pt.y));
  }, [measurements]);

  const hasPointerHint =
    sim?.sim_type === 'PATHFINDING_GRID' ||
    sim?.sim_type === 'VECTOR_2D' ||
    sim?.sim_type === 'LOGIC_CIRCUIT' ||
    sim?.sim_type === 'ROBOT_ARM_IK' ||
    sim?.sim_type === 'WAVE_INTERFERENCE';

  return (
    <AppShell
      title={sim ? sim.title : 'Phòng Thí nghiệm Ảo'}
      forceCollapsed={focusMode}
      presenterMode={presenterMode}
    >
      {/* Bản in Phiếu Báo cáo Thực hành A4 */}
      {sim && (
        <div className="hidden print-only mb-5 pb-3 border-b-2 border-primary space-y-2 text-[12px]">
          <div className="flex justify-between">
            <div>
              <p className="font-bold text-primary">STEM-EduAI {APP_RELEASE_LABEL} — PHIẾU THỰC HÀNH PHÒNG THÍ NGHIỆM ẢO</p>
              <p>
                Thí nghiệm: <b>{sim.title}</b> ({sim.subject_code}) • Học sinh: {user?.full_name}
              </p>
            </div>
            <p>Ngày: {new Date().toLocaleDateString('vi-VN')}</p>
          </div>
          {hypothesis && <p><b>Giả thuyết ban đầu:</b> {hypothesis}</p>}
          {conclusion && <p><b>Kết luận thực nghiệm:</b> {conclusion}</p>}
        </div>
      )}

      {error && (
        <div className="mb-4 p-4 rounded-lg bg-danger-soft border border-red-300 dark:border-red-800 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-[13px] font-medium text-danger">
            <AlertCircle size={17} strokeWidth={1.75} />
            <span>{error}</span>
          </div>
          <Link
            to="/simulations"
            className="px-3 py-1.5 rounded-lg bg-surface border border-borderline text-[12px] font-semibold text-ink hover:bg-subtle"
          >
            Về thư viện 20 Lab
          </Link>
        </div>
      )}

      {loading ? (
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
          <div className="xl:col-span-8">
            <CardSkeleton lines={8} />
          </div>
          <div className="xl:col-span-4">
            <CardSkeleton lines={6} />
          </div>
        </div>
      ) : sim ? (
        <div className="space-y-4">
          {/* Thanh Studio 1 dòng mảnh trên cùng */}
          <div className="no-print flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-borderline">
            <div className="flex flex-wrap items-center gap-2 min-w-0">
              <Link
                to="/simulations"
                className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-borderline bg-surface hover:bg-subtle text-[12.5px] font-medium text-ink-secondary hover:text-ink transition duration-150"
              >
                <ArrowLeft size={14} strokeWidth={1.75} />
                <span>Thư viện</span>
              </Link>

              <select
                aria-label="Chuyển nhanh giữa 20 phòng mô phỏng"
                value={sim.sim_id}
                onChange={(e) => navigate(`/simulations/${e.target.value}`)}
                className="max-w-[300px] sm:max-w-[360px] px-3 py-1.5 rounded-lg border border-borderline bg-surface text-[13px] font-semibold text-ink"
              >
                {groupedSims.map((group) => (
                  <optgroup key={group.code} label={group.label}>
                    {group.items.map((item) => (
                      <option key={item.sim_id} value={item.sim_id}>
                        {item.title}
                      </option>
                    ))}
                  </optgroup>
                ))}
              </select>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <Link
                to={`/lessons/${sim.lesson_id}`}
                className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-borderline bg-surface hover:bg-subtle text-[12px] font-medium text-ink-secondary hover:text-ink"
              >
                <BookOpen size={14} strokeWidth={1.75} />
                <span className="hidden sm:inline">Bài học 5E</span>
              </Link>

              <button
                type="button"
                onClick={() => setPresenterMode((p) => !p)}
                title={presenterMode ? 'Thoát chế độ Trình chiếu lớp học' : 'Phóng to Canvas & số đo để chiếu lên bảng lớp học'}
                className={`hidden md:inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border text-[12px] font-semibold transition duration-150 ${
                  presenterMode
                    ? 'bg-primary-solid text-white border-transparent'
                    : 'border-borderline bg-surface hover:bg-subtle text-ink-secondary hover:text-ink'
                }`}
              >
                <Monitor size={14} strokeWidth={1.75} />
                <span>{presenterMode ? 'Thoát Trình chiếu' : 'Trình chiếu'}</span>
              </button>

              <button
                type="button"
                onClick={() => setFocusMode((f) => !f)}
                title={focusMode ? 'Thoát chế độ Tập trung' : 'Thu gọn Sidebar tập trung vào Lab'}
                className="hidden md:inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-borderline bg-surface hover:bg-subtle text-[12px] font-medium text-ink-secondary hover:text-ink"
              >
                {focusMode ? (
                  <Minimize2 size={14} strokeWidth={1.75} />
                ) : (
                  <Maximize2 size={14} strokeWidth={1.75} />
                )}
                <span>{focusMode ? 'Thu nhỏ' : 'Tập trung'}</span>
              </button>

              <button
                type="button"
                onClick={handleExportCsv}
                className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-borderline bg-surface hover:bg-subtle text-[12px] font-medium text-ink-secondary hover:text-ink"
              >
                <Download size={14} strokeWidth={1.75} />
                <span className="hidden sm:inline">CSV</span>
              </button>

              <button
                type="button"
                onClick={() => window.print()}
                className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-borderline bg-surface hover:bg-subtle text-[12px] font-medium text-ink-secondary hover:text-ink"
              >
                <Printer size={14} strokeWidth={1.75} />
                <span className="hidden sm:inline">In A4</span>
              </button>
            </div>
          </div>

          {/* Bố cục Studio 2 cột vừa khít màn hình Desktop (8 Canvas / 4 Điều khiển 3 Tab) */}
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
            {/* CỘT TRÁI (8/12): Canvas 60 FPS + Nút vận hành gọn + Dải số đo Telemetry */}
            <div className="xl:col-span-8 space-y-3">
              <div className="bg-surface border border-borderline rounded-lg overflow-hidden">
                <div className="relative bg-subtle/40">
                  <canvas
                    ref={canvasRef}
                    onPointerDown={handlePointerDown}
                    onPointerMove={handlePointerMove}
                    onPointerUp={handlePointerUp}
                    onPointerCancel={handlePointerUp}
                    style={{ aspectRatio: `${LOGICAL_W} / ${LOGICAL_H}`, touchAction: hasPointerHint ? 'none' : 'auto' }}
                    className={`w-full block ${hasPointerHint ? 'cursor-crosshair' : ''}`}
                  />
                </div>

                {/* Thanh vận hành thí nghiệm ngay mép dưới Canvas */}
                <div className="no-print px-3.5 py-2.5 border-t border-borderline bg-surface flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-1.5">
                    {spec.animated && (
                      <button
                        type="button"
                        onClick={() => setIsPlaying((p) => !p)}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-primary-solid hover:bg-primary-solidhover text-white text-[12px] font-semibold transition duration-150"
                      >
                        {isPlaying ? (
                          <Pause size={14} strokeWidth={1.75} />
                        ) : (
                          <Play size={14} strokeWidth={1.75} />
                        )}
                        <span>{isPlaying ? 'Tạm dừng' : 'Chạy mô phỏng'}</span>
                      </button>
                    )}

                    {spec.supportsStep && (
                      <button
                        type="button"
                        onClick={() => {
                          setIsPlaying(false);
                          triggerEngineAction('step_once');
                        }}
                        className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-borderline bg-subtle hover:bg-surface text-[12px] font-medium text-ink"
                      >
                        <SkipForward size={14} strokeWidth={1.75} />
                        <span>Từng bước</span>
                      </button>
                    )}

                    <button
                      type="button"
                      onClick={() => triggerEngineAction('reset')}
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-borderline bg-subtle hover:bg-surface text-[12px] font-medium text-ink-secondary hover:text-ink"
                    >
                      <RotateCcw size={13.5} strokeWidth={1.75} />
                      <span>Đặt lại</span>
                    </button>

                    {(spec.extraActions || []).map((act) => (
                      <button
                        key={act.id}
                        type="button"
                        onClick={() => triggerEngineAction(act.id)}
                        className="px-2.5 py-1.5 rounded-lg border border-borderline bg-subtle hover:bg-surface text-[12px] font-medium text-ink-secondary hover:text-ink"
                      >
                        {act.label}
                      </button>
                    ))}
                  </div>

                  <div className="flex items-center gap-1.5">
                    {spec.supportsGhost && (
                      <button
                        type="button"
                        onClick={() =>
                          triggerEngineAction(hasGhost ? 'clear_ghost' : 'snapshot_ghost')
                        }
                        className={`inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border text-[12px] font-medium transition duration-150 ${
                          hasGhost
                            ? 'border-amber-400 bg-ai-soft text-ai'
                            : 'border-borderline bg-subtle hover:bg-surface text-ink-secondary hover:text-ink'
                        }`}
                      >
                        <GitCompare size={13.5} strokeWidth={1.75} />
                        <span>{hasGhost ? 'Bỏ so sánh' : 'Chốt so sánh'}</span>
                      </button>
                    )}

                    <button
                      type="button"
                      onClick={handleRecordPoint}
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-borderline bg-subtle hover:bg-surface text-[12px] font-semibold text-accent"
                    >
                      <ClipboardPlus size={14} strokeWidth={1.75} />
                      <span>Ghi điểm đo ({measurements.length})</span>
                    </button>
                  </div>
                </div>
              </div>

              {/* Dải số đo Telemetry phẳng trực tiếp dưới Canvas */}
              <div className="bg-surface border border-borderline rounded-lg grid grid-cols-2 sm:grid-cols-4 divide-y sm:divide-y-0 sm:divide-x divide-borderline tabular-nums">
                {spec.telemetry.map((t) => {
                  const val = metrics[t.key];
                  return (
                    <div key={t.key} className="px-4 py-3">
                      <p className={`text-ink-muted truncate ${presenterMode ? 'text-[13px]' : 'text-[11px]'}`}>
                        {t.label}
                      </p>
                      <p
                        className={`font-mono font-bold text-ink mt-0.5 truncate ${
                          presenterMode ? 'text-[18px]' : 'text-[15px]'
                        }`}
                      >
                        {val !== undefined && val !== null ? String(val) : '—'}
                        {t.unit && typeof val === 'number' ? ` ${t.unit}` : ''}
                      </p>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* CỘT PHẢI (4/12): Bảng điều khiển 3 Tab gọn gàng (Điều khiển | Nhiệm vụ Lab | Số liệu & Phiếu) */}
            <aside className="xl:col-span-4 bg-surface border border-borderline rounded-lg overflow-hidden">
              <div
                role="tablist"
                aria-label="Bảng điều khiển phòng thí nghiệm"
                className="no-print grid grid-cols-3 border-b border-borderline bg-subtle/60"
              >
                {PANEL_TABS.map((tab) => {
                  const active = activeTab === tab.id;
                  const badge =
                    tab.id === 'missions'
                      ? `${passedMissionCount}/${missionResults.length}`
                      : tab.id === 'report' && measurements.length > 0
                      ? String(measurements.length)
                      : null;
                  return (
                    <button
                      key={tab.id}
                      type="button"
                      role="tab"
                      aria-selected={active}
                      onClick={() => setActiveTab(tab.id)}
                      className={`py-2.5 px-2 text-[12px] font-semibold border-b-2 transition duration-150 flex items-center justify-center gap-1 ${
                        active
                          ? 'border-accent text-ink bg-surface'
                          : 'border-transparent text-ink-secondary hover:text-ink'
                      }`}
                    >
                      <span>{tab.label}</span>
                      {badge && (
                        <span className="text-[10.5px] font-mono px-1.5 py-0.2 rounded bg-subtle border border-borderline text-ink-muted">
                          {badge}
                        </span>
                      )}
                    </button>
                  );
                })}
              </div>

              <div className="p-4 space-y-4">
                {/* TAB 1: Điều khiển tham số BVA */}
                {activeTab === 'controls' && (
                  <>
                    {sim.guide_text && (
                      <p className="text-[12.5px] text-ink-secondary leading-relaxed">
                        {sim.guide_text}
                      </p>
                    )}

                    <div className="space-y-4">
                      {spec.controls.map((ctrl) => {
                        const val = params[ctrl.key];
                        if (ctrl.type === 'text') {
                          const textVal = String(val ?? '');
                          const isValidDna =
                            ctrl.key !== 'dna_template' ||
                            (textVal.length >= (ctrl.minLength || 12) &&
                              textVal.length <= (ctrl.maxLength || 24) &&
                              /^[ATGC]+$/i.test(textVal));
                          return (
                            <div key={ctrl.key} className="space-y-1.5">
                              <div className="flex items-center justify-between text-[12px]">
                                <label htmlFor={`ctrl-${ctrl.key}`} className="font-semibold text-ink">
                                  {ctrl.label}
                                </label>
                                <span
                                  className={`font-mono text-[11px] tabular-nums ${
                                    isValidDna ? 'text-success font-semibold' : 'text-danger font-bold'
                                  }`}
                                >
                                  {textVal.length}/{ctrl.maxLength || 24}
                                </span>
                              </div>
                              <input
                                id={`ctrl-${ctrl.key}`}
                                type="text"
                                value={textVal}
                                maxLength={ctrl.maxLength || 24}
                                placeholder={ctrl.placeholder || ''}
                                onChange={(e) =>
                                  handleControlChange(ctrl, e.target.value.toUpperCase().replace(/\s+/g, ''))
                                }
                                className="w-full px-3 py-2 rounded-lg border border-borderline font-mono text-[13px] tracking-widest uppercase"
                              />
                              {!isValidDna && (
                                <p className="text-[11px] text-danger">
                                  Chỉ nhập 12–24 ký tự nuclêôtit hợp lệ (A, T, G, C).
                                </p>
                              )}
                            </div>
                          );
                        }

                        if (ctrl.type === 'enum') {
                          return (
                            <div key={ctrl.key} className="space-y-1.5">
                              <label className="block text-[12px] font-semibold text-ink">
                                {ctrl.label}
                              </label>
                              <div className="grid grid-cols-3 gap-1.5">
                                {ctrl.options.map((opt) => {
                                  const selected = String(val) === String(opt.value);
                                  return (
                                    <button
                                      key={opt.value}
                                      type="button"
                                      onClick={() => handleControlChange(ctrl, opt.value)}
                                      className={`px-2 py-1.5 rounded-lg border text-[12px] font-semibold transition duration-150 ${
                                        selected
                                          ? 'bg-primary-solid text-white border-transparent'
                                          : 'bg-subtle text-ink-secondary border-borderline hover:text-ink'
                                      }`}
                                    >
                                      {opt.label}
                                    </button>
                                  );
                                })}
                              </div>
                            </div>
                          );
                        }

                        if (ctrl.type === 'toggle') {
                          const on = Boolean(Number(val));
                          return (
                            <div key={ctrl.key} className="flex items-center justify-between gap-2 py-1">
                              <span className="text-[12.5px] font-medium text-ink">
                                {on ? ctrl.onLabel : ctrl.offLabel}
                              </span>
                              <button
                                type="button"
                                onClick={() => handleControlChange(ctrl, !on)}
                                className={`px-3 py-1 rounded-lg border text-[12px] font-semibold transition duration-150 ${
                                  on
                                    ? 'bg-accent-solid text-white border-transparent'
                                    : 'bg-subtle text-ink-secondary border-borderline'
                                }`}
                              >
                                {on ? 'BẬT' : 'TẮT'}
                              </button>
                            </div>
                          );
                        }

                        return (
                          <div key={ctrl.key} className="space-y-1.5">
                            <div className="flex items-center justify-between text-[12.5px]">
                              <label htmlFor={`ctrl-${ctrl.key}`} className="font-medium text-ink">
                                {ctrl.label}
                              </label>
                              <span className="font-mono font-bold text-accent tabular-nums">
                                {val} {ctrl.unit}
                              </span>
                            </div>
                            <input
                              id={`ctrl-${ctrl.key}`}
                              type="range"
                              min={ctrl.min}
                              max={ctrl.max}
                              step={ctrl.step}
                              value={val ?? ctrl.min}
                              onChange={(e) => handleControlChange(ctrl, e.target.value)}
                              className="w-full accent-[#1D4ED8] cursor-pointer"
                            />
                            <div className="flex items-center justify-between text-[10.5px] font-mono text-ink-muted">
                              <span>{ctrl.min}</span>
                              {ctrl.presets && (
                                <div className="flex items-center gap-1">
                                  {ctrl.presets.map((pr) => (
                                    <button
                                      key={pr.label}
                                      type="button"
                                      onClick={() => handleControlChange(ctrl, pr.value)}
                                      className="px-1.5 py-0.5 rounded bg-subtle hover:bg-borderline/60 text-ink-secondary text-[10px]"
                                    >
                                      {pr.label}
                                    </button>
                                  ))}
                                </div>
                              )}
                              <span>{ctrl.max}</span>
                            </div>
                          </div>
                        );
                      })}
                    </div>

                    <div className="pt-3 border-t border-bordersubtle">
                      <button
                        type="button"
                        disabled={saving}
                        onClick={handleSaveSession}
                        className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-accent-solid hover:bg-accent-solidhover disabled:opacity-60 text-white text-[13px] font-semibold transition duration-150"
                      >
                        <Save size={15} strokeWidth={1.75} />
                        <span>{saving ? 'Đang lưu kết quả...' : 'Lưu kết quả thực hành'}</span>
                      </button>
                    </div>
                  </>
                )}

                {/* TAB 2: Nhiệm vụ Lab tự chấm thời gian thực */}
                {activeTab === 'missions' && (
                  <div className="space-y-3">
                    <p className="text-[12px] text-ink-muted">
                      Hoàn thành các thử thách thực nghiệm bằng cách điều chỉnh tham số trực tiếp trên phòng Lab:
                    </p>
                    <div className="space-y-2.5">
                      {missionResults.map((ms) => (
                        <div
                          key={ms.id}
                          className={`p-3.5 rounded-lg border space-y-1.5 ${
                            ms.passed
                              ? 'bg-success-soft border-emerald-300 dark:border-emerald-800'
                              : 'bg-subtle/50 border-borderline'
                          }`}
                        >
                          <div className="flex items-start justify-between gap-2">
                            <p className="text-[13px] font-semibold text-ink leading-snug">
                              {ms.title}
                            </p>
                            <span
                              className={`shrink-0 inline-flex items-center gap-1 text-[11px] font-semibold px-2 py-0.5 rounded-full ${
                                ms.passed
                                  ? 'bg-surface text-success'
                                  : 'bg-surface text-ink-muted border border-borderline'
                              }`}
                            >
                              {ms.passed && <CheckCircle2 size={12} strokeWidth={1.75} />}
                              <span>{ms.passed ? 'Đạt' : 'Chưa đạt'}</span>
                            </span>
                          </div>
                          <p className="text-[12px] text-ink-secondary">{ms.hint}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* TAB 3: Bảng số liệu đo, Biểu đồ Recharts, Phiếu Giả thuyết–Kết luận & Lịch sử */}
                {activeTab === 'report' && (
                  <div className="space-y-4">
                    {/* Bảng số liệu đã ghi nhận */}
                    <div className="space-y-2">
                      <div className="flex items-center justify-between">
                        <p className="text-[12.5px] font-bold text-ink">
                          Bảng số liệu đo ({measurements.length})
                        </p>
                        {measurements.length > 0 && (
                          <button
                            type="button"
                            onClick={() => setMeasurements([])}
                            className="text-[11.5px] text-danger hover:underline inline-flex items-center gap-1"
                          >
                            <Trash2 size={12} strokeWidth={1.75} /> Xóa bảng
                          </button>
                        )}
                      </div>

                      {measurements.length === 0 ? (
                        <p className="text-[12px] text-ink-muted">
                          Nhấn nút <b>Ghi điểm đo</b> ở thanh dưới Canvas sau mỗi lần đổi tham số để vẽ đồ thị kiểm chứng.
                        </p>
                      ) : (
                        <div className="max-h-36 overflow-y-auto border border-borderline rounded-lg">
                          <table className="w-full text-[11.5px] font-mono tabular-nums">
                            <thead className="bg-subtle text-ink-muted">
                              <tr>
                                <th className="px-2 py-1.5 text-left">#</th>
                                <th className="px-2 py-1.5 text-right">{spec.chartSpec.xLabel}</th>
                                <th className="px-2 py-1.5 text-right">{spec.chartSpec.yLabel}</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-bordersubtle">
                              {measurements.map((row) => (
                                <tr key={row.idx}>
                                  <td className="px-2 py-1.5 text-ink-muted">{row.idx}</td>
                                  <td className="px-2 py-1.5 text-right text-ink">{String(row.xVal ?? '—')}</td>
                                  <td className="px-2 py-1.5 text-right font-semibold text-accent">
                                    {String(row.yVal ?? '—')}
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      )}

                      {chartPoints.length >= 2 && (
                        <div className="h-36 w-full pt-1">
                          <ResponsiveContainer width="100%" height="100%">
                            <LineChart data={chartPoints}>
                              <CartesianGrid strokeDasharray="3 3" stroke={chartPalette.grid} />
                              <XAxis
                                dataKey="x"
                                tick={{ fontSize: 10, fill: chartPalette.axis }}
                                stroke={chartPalette.border}
                              />
                              <YAxis
                                tick={{ fontSize: 10, fill: chartPalette.axis }}
                                stroke={chartPalette.border}
                              />
                              <Tooltip
                                contentStyle={{
                                  backgroundColor: chartPalette.tooltipBg,
                                  borderColor: chartPalette.tooltipBorder,
                                  color: chartPalette.tooltipText,
                                  fontSize: '11.5px',
                                }}
                              />
                              <Line
                                type="monotone"
                                dataKey="y"
                                name={spec.chartSpec.yLabel}
                                stroke={chartPalette.accent}
                                strokeWidth={2}
                                dot={{ r: 3.5 }}
                              />
                            </LineChart>
                          </ResponsiveContainer>
                        </div>
                      )}
                    </div>

                    {/* Phiếu phương pháp khoa học: Giả thuyết & Kết luận */}
                    <div className="pt-3 border-t border-bordersubtle space-y-2.5">
                      <p className="text-[12.5px] font-bold text-ink">Phiếu thí nghiệm khoa học</p>
                      <div>
                        <label htmlFor="lab-hypo" className="block text-[11.5px] text-ink-secondary mb-1">
                          Giả thuyết ban đầu
                        </label>
                        <textarea
                          id="lab-hypo"
                          rows={2}
                          value={hypothesis}
                          onChange={(e) => setHypothesis(e.target.value)}
                          placeholder="Em dự đoán đại lượng kết quả sẽ thay đổi thế nào khi tăng tham số?"
                          className="w-full px-2.5 py-1.5 rounded-lg border border-borderline text-[12.5px]"
                        />
                      </div>
                      <div>
                        <label htmlFor="lab-conc" className="block text-[11.5px] text-ink-secondary mb-1">
                          Kết luận sau khi đo
                        </label>
                        <textarea
                          id="lab-conc"
                          rows={2}
                          value={conclusion}
                          onChange={(e) => setConclusion(e.target.value)}
                          placeholder="Ghi nhận quy luật rút ra từ bảng số liệu..."
                          className="w-full px-2.5 py-1.5 rounded-lg border border-borderline text-[12.5px]"
                        />
                      </div>
                      <button
                        type="button"
                        disabled={saving}
                        onClick={handleSaveSession}
                        className="w-full inline-flex items-center justify-center gap-1.5 px-3.5 py-2 rounded-lg bg-primary-solid hover:bg-primary-solidhover disabled:opacity-60 text-white text-[12.5px] font-semibold transition duration-150"
                      >
                        <Save size={14} strokeWidth={1.75} />
                        <span>{saving ? 'Đang lưu...' : 'Lưu phiếu & lịch sử đo'}</span>
                      </button>
                    </div>

                    {/* Lịch sử phiên lưu gần đây */}
                    {history.length > 0 && (
                      <div className="pt-3 border-t border-bordersubtle space-y-1.5">
                        <p className="text-[12px] font-bold text-ink">
                          Lịch sử đã lưu ({history.length})
                        </p>
                        <div className="max-h-32 overflow-y-auto divide-y divide-bordersubtle text-[11.5px]">
                          {history.slice(0, 6).map((item) => (
                            <div key={item.interaction_id} className="py-1.5 space-y-0.5">
                              <div className="flex items-center justify-between text-ink-muted tabular-nums">
                                <span>Phiên #{item.interaction_id}</span>
                                <span>{formatDateTimeVN(item.created_at)}</span>
                              </div>
                              {item.conclusion && (
                                <p className="text-ink-secondary truncate">{item.conclusion}</p>
                              )}
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </aside>
          </div>
          <StudyCompanionDrawer
            contextType="SIMULATION"
            contextId={sim.sim_id}
            contextTitle={sim.title}
          />
        </div>
      ) : null}
    </AppShell>
  );
}
