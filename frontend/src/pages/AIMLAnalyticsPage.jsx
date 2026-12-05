import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  AlertCircle,
  AlertTriangle,
  BrainCircuit,
  CheckCircle2,
  Database,
  Loader2,
  Play,
  RefreshCw,
  Sliders,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import AppShell from '../components/Layout/AppShell';
import { CardSkeleton } from '../components/UI/Skeleton';
import StemMascot from '../components/UI/StemMascot';
import { useToast } from '../components/UI/Toast';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { formatDateTimeVN, getChartPalette } from '../constants/stemConstants';
import {
  getAllStudentsMLPrediction,
  getMLMetrics,
  retrainMLModels,
  simulateMLScenario,
} from '../services/api';

const RISK_BADGE_CLS = {
  LOW_RISK:
    'bg-success-soft text-success border-emerald-300 dark:border-emerald-700/60',
  MEDIUM_RISK:
    'bg-ai-soft text-ai border-amber-300 dark:border-amber-700/60',
  HIGH_RISK:
    'bg-danger-soft text-danger border-red-300 dark:border-red-800',
};

const SLIDER_SPECS = [
  { key: 'avg_quiz_score', label: 'Điểm TB bài kiểm tra', min: 0, max: 10, step: 0.2, fmt: (v) => `${Number(v).toFixed(1)}/10` },
  { key: 'bloom_apply_accuracy', label: 'Độ chính xác bậc Vận dụng', min: 0, max: 1, step: 0.05, fmt: (v) => `${Math.round(v * 100)}%` },
  { key: 'lesson_completion_rate', label: 'Tỷ lệ hoàn thành bài 5E', min: 0, max: 1, step: 0.05, fmt: (v) => `${Math.round(v * 100)}%` },
  { key: 'sm2_retention_rate', label: 'Tỷ lệ nhớ thẻ SM-2', min: 0, max: 1, step: 0.05, fmt: (v) => `${Math.round(v * 100)}%` },
  { key: 'mistake_unresolved', label: 'Câu sai chưa khắc phục', min: 0, max: 20, step: 1, fmt: (v) => `${v} câu` },
  { key: 'sim_sessions', label: 'Số phiên Phòng Lab Canvas', min: 0, max: 40, step: 1, fmt: (v) => `${v} phiên` },
  { key: 'quiz_attempts', label: 'Số lượt làm đề kiểm tra', min: 0, max: 30, step: 1, fmt: (v) => `${v} lượt` },
  { key: 'study_streak_days', label: 'Chuỗi ngày học liên tiếp', min: 0, max: 60, step: 1, fmt: (v) => `${v} ngày` },
];

export default function AIMLAnalyticsPage() {
  const { user } = useAuth();
  const { isDark } = useTheme();
  const toast = useToast();
  const chartPalette = useMemo(() => getChartPalette(isDark), [isDark]);
  const isAdmin = user?.role === 'ADMIN';

  const [metrics, setMetrics] = useState(null);
  const [students, setStudents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [retraining, setRetraining] = useState(false);
  const [error, setError] = useState('');

  // Bộ giả lập What-If trực tiếp gọi .joblib
  const [simFeatures, setSimFeatures] = useState({
    avg_quiz_score: 6.2,
    quiz_attempts: 4,
    lesson_completion_rate: 0.5,
    sim_sessions: 3,
    mistake_unresolved: 5,
    sm2_retention_rate: 0.55,
    study_streak_days: 4,
    bloom_apply_accuracy: 0.5,
  });
  const [simResult, setSimResult] = useState(null);
  const [simRunning, setSimRunning] = useState(false);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [mData, stData] = await Promise.all([
        getMLMetrics(),
        getAllStudentsMLPrediction(),
      ]);
      setMetrics(mData);
      setStudents(Array.isArray(stData) ? stData : []);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không tải được dữ liệu Phòng Lab AI & Machine Learning.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const runSimulation = useCallback(async (featuresObj) => {
    setSimRunning(true);
    try {
      const res = await simulateMLScenario(featuresObj);
      setSimResult(res);
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Lỗi khi chạy suy luận What-If.');
    } finally {
      setSimRunning(false);
    }
  }, [toast]);

  useEffect(() => {
    if (!loading && metrics && !simResult) {
      runSimulation(simFeatures);
    }
  }, [loading, metrics, simResult, simFeatures, runSimulation]);

  const handleRetrain = async () => {
    if (!isAdmin || retraining) return;
    setRetraining(true);
    try {
      const res = await retrainMLModels({ seed: 42, include_db_records: true });
      toast.success(
        `Huấn luyện lại thành công! Accuracy ${(res.accuracy * 100).toFixed(1)}% • R² ${res.score_r2.toFixed(3)}.`
      );
      await loadAll();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Không thể huấn luyện lại mô hình.');
    } finally {
      setRetraining(false);
    }
  };

  const cm = metrics?.confusion_matrix;
  const cmMax = useMemo(() => {
    if (!cm?.matrix) return 1;
    return Math.max(1, ...cm.matrix.flat());
  }, [cm]);

  const tooltipStyle = {
    backgroundColor: chartPalette.tooltipBg,
    border: `2px solid ${chartPalette.tooltipBorder}`,
    color: chartPalette.tooltipText,
    borderRadius: '12px',
    fontSize: '12.5px',
    fontWeight: 600,
    padding: '8px 12px',
  };

  return (
    <AppShell
      title="Phòng Lab AI & Đánh giá Mô hình Machine Learning (.joblib)"
      actions={
        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={loadAll}
            className="btn-tactile-secondary px-3.5 py-1.5 text-[12.5px]"
          >
            <RefreshCw size={14} strokeWidth={2.1} />
            <span>Làm mới</span>
          </button>
          {isAdmin && (
            <button
              type="button"
              disabled={retraining}
              onClick={handleRetrain}
              className="btn-tactile-primary px-4 py-1.5 text-[12.5px]"
            >
              {retraining ? (
                <Loader2 size={14.5} className="animate-spin" />
              ) : (
                <BrainCircuit size={14.5} strokeWidth={2.1} />
              )}
              <span>{retraining ? 'Đang huấn luyện lại...' : 'Huấn luyện lại Mô hình (Admin)'}</span>
            </button>
          )}
        </div>
      }
    >
      {error && (
        <div className="mb-5 p-4 rounded-[10px] bg-danger-soft border border-red-300 dark:border-red-800 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-[13px] font-medium text-danger">
            <AlertCircle size={17} strokeWidth={1.75} />
            <span>{error}</span>
          </div>
          <button
            type="button"
            onClick={loadAll}
            className="px-3 py-1.5 rounded-lg bg-surface border border-borderline text-[12px] font-semibold"
          >
            Thử lại
          </button>
        </div>
      )}

      {loading || !metrics ? (
        <div className="space-y-5">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {Array.from({ length: 4 }).map((_, i) => (
              <CardSkeleton key={i} lines={2} />
            ))}
          </div>
          <CardSkeleton lines={6} />
        </div>
      ) : (
        <div className="space-y-6">
          {/* Thông tin mô hình & tệp .joblib */}
          <section className="card-tactile p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
            <div className="flex items-start gap-3.5 min-w-0 flex-1">
              <StemMascot size="sm" mood={retraining ? 'thinking' : 'focus'} className="hidden sm:inline-flex shrink-0 mt-0.5" />
              <div className="space-y-1 min-w-0">
                <div className="flex flex-wrap items-center gap-2 text-[11.5px]">
                  <span className="pill-playful px-2.5 py-0.5 bg-primary-soft border-primary/40 text-primary">
                    <BrainCircuit size={13.5} />
                    <span>Phiên bản {metrics.model_version}</span>
                  </span>
                  <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-subtle border border-borderline text-ink-secondary font-mono">
                    <Database size={12} />
                    <span>{metrics.artifact_files?.bundle || 'stem_ml_bundle.joblib'}</span>
                  </span>
                  <span className="text-ink-muted tabular-nums">
                    Train: {metrics.train_size} / Test: {metrics.test_size} (Tổng {metrics.dataset_size} mẫu)
                  </span>
                </div>
                <h2 className="font-heading text-[18.5px] font-extrabold text-ink">
                  {metrics.algorithm_summary}
                </h2>
                <p className="text-[12.5px] text-ink-secondary tabular-nums">
                  Đánh giá chéo 5-Fold CV Macro-F1: <b className="text-ink">{(metrics.cv_f1_mean * 100).toFixed(1)}%</b> •
                  Precision: <b className="text-ink">{(metrics.precision_macro * 100).toFixed(1)}%</b> •
                  Recall: <b className="text-ink">{(metrics.recall_macro * 100).toFixed(1)}%</b> •
                  Cập nhật: {formatDateTimeVN(metrics.trained_at)}
                </p>
              </div>
            </div>
          </section>

          {/* 4 Thẻ KPI Chỉ số Thực trên tập Test */}
          <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 tabular-nums">
            <div className="card-tactile p-4 space-y-1">
              <p className="text-[12px] font-semibold text-ink-muted">Độ chính xác Phân loại (Accuracy)</p>
              <p className="font-heading text-[26px] font-extrabold text-success">
                {(metrics.accuracy * 100).toFixed(1)}%
              </p>
              <p className="text-[11.5px] text-ink-secondary">Trên tập kiểm định độc lập (20%)</p>
            </div>

            <div className="card-tactile p-4 space-y-1">
              <p className="text-[12px] font-semibold text-ink-muted">Macro F1-Score (3 mức rủi ro)</p>
              <p className="font-heading text-[26px] font-extrabold text-primary">
                {(metrics.macro_f1 * 100).toFixed(1)}%
              </p>
              <p className="text-[11.5px] text-ink-secondary">Cân bằng LOW / MEDIUM / HIGH</p>
            </div>

            <div className="card-tactile p-4 space-y-1">
              <p className="text-[12px] font-semibold text-ink-muted">Sai số Dự báo Điểm (MAE)</p>
              <p className="font-heading text-[26px] font-extrabold text-accent">
                ±{metrics.score_mae.toFixed(2)} điểm
              </p>
              <p className="text-[11.5px] text-ink-secondary">RMSE: {metrics.score_rmse.toFixed(2)} trên thang 10</p>
            </div>

            <div className="card-tactile p-4 space-y-1">
              <p className="text-[12px] font-semibold text-ink-muted">Độ phù hợp Hồi quy (R² Score)</p>
              <p className="font-heading text-[26px] font-extrabold text-ink">
                {metrics.score_r2.toFixed(3)}
              </p>
              <p className="text-[11.5px] text-ink-secondary">GradientBoostingRegressor TT22</p>
            </div>
          </section>

          {/* Hàng 2: Feature Importances (Trái) & Ma trận Nhầm lẫn 3x3 (Phải) */}
          <section className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-7 card-paper p-5 space-y-3">
              <div>
                <h3 className="font-heading text-[15.5px] font-bold text-ink">
                  Trọng số Đặc trưng (Feature Importances %)
                </h3>
                <p className="text-[12px] text-ink-secondary">
                  Mức độ ảnh hưởng của từng hành vi học tập tới kết quả dự báo rủi ro &amp; điểm cuối kỳ
                </p>
              </div>
              <div className="h-[280px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={metrics.feature_importances || []}
                    layout="vertical"
                    margin={{ top: 8, right: 20, left: 10, bottom: 8 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke={chartPalette.grid} strokeOpacity={0.75} />
                    <XAxis
                      type="number"
                      unit="%"
                      tick={{ fontSize: 11.5, fill: chartPalette.axis }}
                      tickLine={false}
                      axisLine={{ stroke: chartPalette.border }}
                    />
                    <YAxis
                      type="category"
                      dataKey="label_vi"
                      width={175}
                      tick={{ fontSize: 11.5, fill: chartPalette.axis }}
                      tickLine={false}
                      axisLine={false}
                    />
                    <Tooltip
                      contentStyle={tooltipStyle}
                      formatter={(val) => [`${val}%`, 'Trọng số đóng góp']}
                    />
                    <Bar
                      dataKey="importance_pct"
                      name="Trọng số (%)"
                      fill={chartPalette.primary}
                      barSize={18}
                      radius={[0, 6, 6, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="lg:col-span-5 card-paper p-5 space-y-3.5">
              <div>
                <h3 className="font-heading text-[15.5px] font-bold text-ink">
                  Ma trận Nhầm lẫn 3×3 (Confusion Matrix)
                </h3>
                <p className="text-[12px] text-ink-secondary">
                  Hàng: Nhãn Thực tế • Cột: Mô hình Dự đoán (Đường chéo chính càng đậm = phân loại càng chuẩn)
                </p>
              </div>

              {cm && (
                <div className="overflow-x-auto">
                  <table className="w-full border-collapse text-center text-[12px] tabular-nums">
                    <thead>
                      <tr>
                        <th className="p-2 text-left text-[11px] text-ink-muted font-semibold border-b border-borderline">
                          Thực tế \ Dự đoán
                        </th>
                        {cm.label_names.map((lbl) => (
                          <th key={lbl} className="p-2 text-[11px] font-bold text-ink-secondary border-b border-borderline">
                            {lbl}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {cm.matrix.map((row, rIdx) => (
                        <tr key={cm.labels[rIdx]}>
                          <td className="p-2 text-left text-[11.5px] font-bold text-ink border-b border-bordersubtle">
                            {cm.label_names[rIdx]}
                          </td>
                          {row.map((val, cIdx) => {
                            const isDiag = rIdx === cIdx;
                            const alpha = Math.max(0.12, Math.min(0.85, val / cmMax));
                            const bg = isDiag
                              ? `rgba(16, 185, 129, ${alpha * 0.45})`
                              : val > 0
                                ? `rgba(234, 88, 12, ${alpha * 0.35})`
                                : 'transparent';
                            return (
                              <td
                                key={cIdx}
                                style={{ backgroundColor: bg }}
                                className={`p-3 border border-bordersubtle font-mono text-[14px] ${
                                  isDiag ? 'font-extrabold text-ink' : 'font-semibold text-ink-secondary'
                                }`}
                              >
                                {val}
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              <div className="flex flex-wrap gap-3 text-[11.5px] text-ink-muted pt-1">
                <span className="inline-flex items-center gap-1.5">
                  <span className="w-3 h-3 rounded bg-emerald-500/40 border border-emerald-500/60" />
                  <span>Dự đoán chính xác</span>
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="w-3 h-3 rounded bg-orange-500/35 border border-orange-500/60" />
                  <span>Nhầm sang mức kế cận</span>
                </span>
              </div>
            </div>
          </section>

          {/* Hàng 3: Mô phỏng Kịch bản What-If chạy trực tiếp qua .joblib */}
          <section className="card-paper p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-bordersubtle">
              <div className="flex items-center gap-2">
                <Sliders size={17} strokeWidth={1.75} className="text-primary" />
                <div>
                  <h3 className="font-heading text-[15.5px] font-bold text-ink">
                    Bộ Mô phỏng Kịch bản What-If (Suy luận Trực tiếp từ .joblib)
                  </h3>
                  <p className="text-[12px] text-ink-secondary">
                    Thay đổi 8 đặc trưng học tập rồi bấm chạy mô phỏng để xem mô hình thay đổi dự báo điểm &amp; rủi ro theo thời gian thực
                  </p>
                </div>
              </div>
              <button
                type="button"
                disabled={simRunning}
                onClick={() => runSimulation(simFeatures)}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-[10px] bg-accent-solid hover:bg-accent-solidhover text-white text-[12.5px] font-semibold disabled:opacity-60 transition duration-150"
              >
                {simRunning ? <Loader2 size={14} className="animate-spin" /> : <Play size={14} fill="currentColor" />}
                <span>Chạy suy luận What-If</span>
              </button>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
              <div className="lg:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                {SLIDER_SPECS.map((sp) => (
                  <label key={sp.key} className="p-3 rounded-[10px] bg-subtle/50 border border-bordersubtle space-y-1.5 block">
                    <div className="flex items-center justify-between text-[12px]">
                      <span className="font-semibold text-ink">{sp.label}</span>
                      <span className="font-mono font-bold text-primary tabular-nums">
                        {sp.fmt(simFeatures[sp.key])}
                      </span>
                    </div>
                    <input
                      type="range"
                      min={sp.min}
                      max={sp.max}
                      step={sp.step}
                      value={simFeatures[sp.key]}
                      onChange={(e) => {
                        const val = Number(e.target.value);
                        setSimFeatures((prev) => ({ ...prev, [sp.key]: val }));
                      }}
                      className="w-full accent-[var(--color-primary)] cursor-pointer"
                    />
                  </label>
                ))}
              </div>

              <div className="lg:col-span-5 p-4 rounded-[10px] bg-subtle/70 border border-borderline space-y-3.5">
                <p className="text-[11.5px] font-bold uppercase tracking-wide text-ink-muted">
                  Kết quả suy luận từ mô hình .joblib
                </p>
                {simResult ? (
                  <>
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <p className="text-[12px] text-ink-secondary">Điểm cuối kỳ TT22 dự báo</p>
                        <p className="font-heading text-[28px] font-extrabold text-primary tabular-nums">
                          {simResult.predicted_final_score}/10{' '}
                          <span className="text-[14px] font-bold text-ink">({simResult.predicted_tt22_label})</span>
                        </p>
                      </div>
                      <span
                        className={`px-3 py-1 rounded-full border text-[12px] font-bold ${
                          RISK_BADGE_CLS[simResult.risk_level] || RISK_BADGE_CLS.MEDIUM_RISK
                        }`}
                      >
                        {simResult.risk_label_vi}
                      </span>
                    </div>

                    <div className="space-y-1.5 tabular-nums text-[12px]">
                      {[
                        { key: 'LOW_RISK', label: 'Ổn định', color: 'var(--color-success)' },
                        { key: 'MEDIUM_RISK', label: 'Cần củng cố', color: 'var(--color-ai)' },
                        { key: 'HIGH_RISK', label: 'Nguy cơ cao', color: 'var(--color-danger)' },
                      ].map((bar) => {
                        const pct = simResult.risk_probabilities?.[bar.key] ?? 0;
                        return (
                          <div key={bar.key} className="space-y-0.5">
                            <div className="flex justify-between">
                              <span className="text-ink-secondary font-medium">{bar.label}</span>
                              <span className="font-mono font-bold text-ink">{pct}%</span>
                            </div>
                            <div className="h-1.5 w-full rounded-full bg-surface overflow-hidden">
                              <div className="h-full rounded-full" style={{ width: `${pct}%`, backgroundColor: bar.color }} />
                            </div>
                          </div>
                        );
                      })}
                    </div>

                    <div className="pt-2 border-t border-bordersubtle space-y-1.5 text-[12px]">
                      <p className="font-bold text-ink">Yếu tố tác động mạnh nhất:</p>
                      {(simResult.top_factors || []).map((f) => (
                        <p key={f.feature} className="text-ink-secondary leading-snug">
                          • <b className="text-ink">{f.label} ({f.value_display}):</b> {f.advice}
                        </p>
                      ))}
                    </div>
                  </>
                ) : (
                  <p className="text-[13px] text-ink-muted">Đang chờ chạy suy luận...</p>
                )}
              </div>
            </div>
          </section>

          {/* Hàng 4: Bảng Cảnh báo Sớm ML cho toàn bộ học sinh */}
          <section className="card-paper overflow-hidden">
            <div className="px-5 py-3.5 bg-subtle border-b border-borderline flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <AlertTriangle size={16} strokeWidth={1.75} className="text-accent" />
                <h3 className="font-heading text-[15px] font-bold text-ink">
                  Bảng Dự báo Rủi ro &amp; Điểm Cuối kỳ TT22 Toàn lớp ({students.length} học sinh)
                </h3>
              </div>
              <span className="text-[12px] text-ink-muted">Sắp xếp theo mức độ ưu tiên cần hỗ trợ</span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-[12.5px]">
                <thead className="bg-subtle/60 border-b border-borderline text-[11.5px] text-ink-secondary">
                  <tr>
                    <th className="px-4 py-2.5 font-bold">Học sinh</th>
                    <th className="px-3 py-2.5 font-bold text-right">Điểm TB đề</th>
                    <th className="px-3 py-2.5 font-bold text-right">Phiên Lab</th>
                    <th className="px-3 py-2.5 font-bold text-right">Câu sai tồn</th>
                    <th className="px-3 py-2.5 font-bold text-center">Mức Rủi ro ML</th>
                    <th className="px-3 py-2.5 font-bold text-right">Dự báo TT22</th>
                    <th className="px-4 py-2.5 font-bold">Khuyến nghị chính</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-bordersubtle tabular-nums">
                  {students.map((st) => (
                    <tr key={st.user_id} className="hover:bg-subtle/40">
                      <td className="px-4 py-3">
                        <p className="font-semibold text-ink">{st.full_name}</p>
                        <p className="text-[11px] font-mono text-ink-muted">
                          @{st.username} {st.grade_level ? `• Lớp ${st.grade_level}` : ''}
                        </p>
                      </td>
                      <td className="px-3 py-3 text-right font-mono font-semibold text-ink">
                        {st.features.avg_quiz_score.toFixed(1)}
                      </td>
                      <td className="px-3 py-3 text-right font-mono text-ink-secondary">
                        {Math.round(st.features.sim_sessions)}
                      </td>
                      <td className="px-3 py-3 text-right font-mono text-ink-secondary">
                        {Math.round(st.features.mistake_unresolved)}
                      </td>
                      <td className="px-3 py-3 text-center">
                        <span
                          className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full border text-[11px] font-bold ${
                            RISK_BADGE_CLS[st.risk_level] || RISK_BADGE_CLS.MEDIUM_RISK
                          }`}
                        >
                          {st.risk_level === 'LOW_RISK' && <CheckCircle2 size={12} />}
                          {st.risk_label_vi}
                        </span>
                      </td>
                      <td className="px-3 py-3 text-right font-mono font-bold text-primary">
                        {st.predicted_final_score}/10 ({st.predicted_tt22_label})
                      </td>
                      <td className="px-4 py-3 text-[12px] text-ink-secondary max-w-xs">
                        {st.top_factors?.[0]?.advice || 'Duy trì nhịp độ học hiện tại.'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      )}
    </AppShell>
  );
}
