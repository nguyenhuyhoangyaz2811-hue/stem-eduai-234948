import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  AlertTriangle,
  ArrowUpRight,
  Award,
  BookOpen,
  BrainCircuit,
  CheckCircle2,
  Database,
  Loader2,
  MessageSquare,
  Play,
  RefreshCw,
  Search,
  Sliders,
  Sparkles,
  TrendingUp,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import AppShell from '../components/Layout/AppShell';
import MathMarkdown from '../components/UI/MathMarkdown';
import PageSkeleton from '../components/UI/PageSkeleton';
import StemMascot from '../components/UI/StemMascot';
import { useToast } from '../components/UI/Toast';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { formatDateTimeVN, getChartPalette } from '../constants/stemConstants';
import {
  askLocalRag,
  getAllStudentsMLPrediction,
  getMLMetrics,
  getTutorActiveLearning,
  retrainMLModels,
  retrainTutorIntentModel,
  reviewTutorActiveSample,
  simulateMLScenario,
} from '../services/api';

const RISK_BADGE_CLS = {
  LOW_RISK:
    'bg-success-soft text-success border-emerald-400/70 dark:border-emerald-600/60',
  MEDIUM_RISK:
    'bg-ai-soft text-ai border-amber-400/70 dark:border-amber-600/60',
  HIGH_RISK:
    'bg-danger-soft text-danger border-red-400/70 dark:border-red-700',
};

const RISK_ORDER = ['LOW_RISK', 'MEDIUM_RISK', 'HIGH_RISK'];

const SHORT_MODEL_NAMES = {
  LogisticRegression: 'LogReg',
  RandomForestClassifier: 'RandomForest',
  ExtraTreesClassifier: 'ExtraTrees',
  HistGradientBoostingClassifier: 'HistGB',
};

const RAG_DEMO_QUERIES = [
  'định luật Ôm',
  'con trỏ trong C',
  'câu điều kiện tiếng Anh',
];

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

const SOURCE_TYPE_LABELS = {
  LESSON: 'Bài học 5E',
  SIMULATION: 'Phòng Lab',
  CODING: 'Lập trình',
  ENGLISH: 'Tiếng Anh',
  DOCUMENT: 'Tài liệu cá nhân',
};

function formatFeatureVal(key, val) {
  if (val === undefined || val === null) return '-';
  if (key === 'avg_quiz_score') return `${Number(val).toFixed(1)}đ`;
  if (key === 'lesson_completion_rate' || key === 'sm2_retention_rate' || key === 'bloom_apply_accuracy') {
    return `${Math.round(Number(val) * 100)}%`;
  }
  return `${Math.round(Number(val))}`;
}

function ShapWaterfallPanel({ targetTitle, targetSubtitle, prediction }) {
  const contributions = prediction?.feature_contributions || [];
  const maxAbs = Math.max(
    0.35,
    ...contributions.map((c) => Math.abs(Number(c.delta_score) || 0))
  );

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="font-heading text-[15px] font-extrabold text-ink leading-snug">
            {targetTitle}
          </p>
          {targetSubtitle && (
            <p className="text-[12px] text-ink-secondary mt-0.5">{targetSubtitle}</p>
          )}
        </div>
        {prediction && (
          <div className="flex flex-wrap items-center gap-2 shrink-0">
            <span className="font-mono text-[14px] font-extrabold text-primary tabular-nums px-2.5 py-0.5 rounded-lg bg-primary-soft border border-primary/35">
              {Number(prediction.predicted_final_score || 0).toFixed(1)}/10 ({prediction.predicted_tt22_label})
            </span>
            <span
              className={`px-2.5 py-0.5 rounded-full border text-[11.5px] font-bold ${
                RISK_BADGE_CLS[prediction.risk_level] || RISK_BADGE_CLS.MEDIUM_RISK
              }`}
            >
              {prediction.risk_label_vi}
            </span>
          </div>
        )}
      </div>

      {/* Biểu đồ thanh dương / âm kiểu SHAP cho đủ 8 đặc trưng */}
      <div className="space-y-2.5 tabular-nums">
        {contributions.map((item) => {
          const delta = Number(item.delta_score) || 0;
          const isPos = delta > 0.01;
          const isNeg = delta < -0.01;
          const widthPct = Math.min(100, Math.round((Math.abs(delta) / maxAbs) * 100));
          const deltaText = delta > 0 ? `+${delta.toFixed(2)}đ` : `${delta.toFixed(2)}đ`;
          const pillCls = isPos
            ? 'text-success bg-success-soft border-emerald-400/60 dark:border-emerald-600/50'
            : isNeg
              ? 'text-danger bg-danger-soft border-red-400/60 dark:border-red-700/60'
              : 'text-ink-muted bg-subtle border-borderline';

          return (
            <div key={item.feature} className="grid grid-cols-12 items-center gap-2 text-[12px]">
              <div className="col-span-12 sm:col-span-4 min-w-0">
                <p className="font-semibold text-ink truncate" title={item.label_vi}>
                  {item.label_vi}
                </p>
                <p className="text-[10.5px] font-mono text-ink-muted">
                  Thực tế {formatFeatureVal(item.feature, item.current_value)} · Nền{' '}
                  {formatFeatureVal(item.feature, item.baseline_value)}
                </p>
              </div>

              <div className="col-span-9 sm:col-span-6 flex items-center gap-0">
                {/* Nửa âm (trái trục 0) */}
                <div className="w-1/2 h-3.5 bg-subtle rounded-l-md overflow-hidden flex justify-end border border-r-0 border-borderline/70">
                  {isNeg && (
                    <div
                      className="h-full bg-rose-600 dark:bg-rose-500 rounded-l-sm transition-all duration-200"
                      style={{ width: `${Math.max(6, widthPct)}%` }}
                    />
                  )}
                </div>
                {/* Trục chuẩn nền 0 */}
                <div className="w-0.5 h-5 bg-borderstrong shrink-0" aria-hidden="true" />
                {/* Nửa dương (phải trục 0) */}
                <div className="w-1/2 h-3.5 bg-subtle rounded-r-md overflow-hidden flex justify-start border border-l-0 border-borderline/70">
                  {isPos && (
                    <div
                      className="h-full bg-emerald-600 dark:bg-emerald-500 rounded-r-sm transition-all duration-200"
                      style={{ width: `${Math.max(6, widthPct)}%` }}
                    />
                  )}
                </div>
              </div>

              <div className="col-span-3 sm:col-span-2 text-right">
                <span className={`inline-block px-2 py-0.5 rounded-md border font-mono text-[11px] font-bold ${pillCls}`}>
                  {deltaText}
                </span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Khuyến nghị cải thiện định lượng (Actionable Gain) */}
      {prediction?.actionable_gain?.summary_vi && (
        <div className="p-3.5 rounded-[12px] bg-primary-soft border-2 border-primary/35 flex items-start gap-2.5">
          <TrendingUp size={17} strokeWidth={2.2} className="text-primary shrink-0 mt-0.5" />
          <div className="space-y-0.5 text-[12.5px]">
            <p className="font-heading font-extrabold text-primary">
              Mô phỏng cải thiện định lượng (Actionable Gain)
            </p>
            <p className="text-ink leading-relaxed">{prediction.actionable_gain.summary_vi}</p>
          </div>
        </div>
      )}
    </div>
  );
}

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
  const [retrainingIntent, setRetrainingIntent] = useState(false);
  const [activeLearning, setActiveLearning] = useState(null);
  const [sampleDraftLabels, setSampleDraftLabels] = useState({});
  const [reviewingSampleId, setReviewingSampleId] = useState(null);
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

  // Giải thích SHAP cục bộ: cho phép chuyển giữa Học sinh được chọn trong bảng hoặc Kịch bản What-If
  const [selectedStudentId, setSelectedStudentId] = useState(null);
  const [shapSourceMode, setShapSourceMode] = useState('student'); // 'student' | 'whatif'

  // Hộp kiểm thử Local Vector RAG trực tiếp
  const [ragQuery, setRagQuery] = useState('định luật Ôm');
  const [ragLoading, setRagLoading] = useState(false);
  const [ragResult, setRagResult] = useState(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [mData, stData, alData] = await Promise.all([
        getMLMetrics(),
        getAllStudentsMLPrediction(),
        getTutorActiveLearning(25).catch(() => null),
      ]);
      setMetrics(mData);
      if (alData) {
        setActiveLearning(alData);
        const initDrafts = {};
        (alData.items || []).forEach((s) => {
          initDrafts[s.sample_id] = s.corrected_intent || s.predicted_intent;
        });
        setSampleDraftLabels(initDrafts);
      }
      const stList = Array.isArray(stData) ? stData : [];
      setStudents(stList);
      setSelectedStudentId((prev) => prev ?? stList[0]?.user_id ?? null);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không tải được dữ liệu Phòng Lab AI & Machine Learning.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const runSimulation = useCallback(
    async (featuresObj, switchFocus = false) => {
      setSimRunning(true);
      try {
        const res = await simulateMLScenario(featuresObj);
        setSimResult(res);
        if (switchFocus) {
          setShapSourceMode('whatif');
        }
      } catch (err) {
        toast.error(err.response?.data?.detail || 'Lỗi khi chạy suy luận What-If.');
      } finally {
        setSimRunning(false);
      }
    },
    [toast]
  );

  useEffect(() => {
    if (!loading && metrics && !simResult) {
      runSimulation(simFeatures, false);
    }
  }, [loading, metrics, simResult, simFeatures, runSimulation]);

  const runRagSearch = useCallback(
    async (overrideQuery) => {
      const q = (overrideQuery ?? ragQuery).trim();
      if (q.length < 2) return;
      if (overrideQuery !== undefined) {
        setRagQuery(overrideQuery);
      }
      setRagLoading(true);
      try {
        const res = await askLocalRag(q, 3);
        setRagResult(res);
      } catch (err) {
        toast.error(err.response?.data?.detail || 'Không thể chạy truy hồi Local Vector RAG.');
      } finally {
        setRagLoading(false);
      }
    },
    [ragQuery, toast]
  );

  useEffect(() => {
    if (!loading && metrics && !ragResult) {
      runRagSearch('định luật Ôm');
    }
  }, [loading, metrics, ragResult, runRagSearch]);

  const handleRetrain = async () => {
    if (!isAdmin || retraining) return;
    setRetraining(true);
    try {
      const res = await retrainMLModels({ seed: 42, include_db_records: true });
      toast.success(
        `Huấn luyện AutoML thành công! Quán quân: ${res.selected_classifier} • Accuracy ${(res.accuracy * 100).toFixed(1)}% • ROC-AUC ${Number(res.roc_auc_ovr || 0).toFixed(3)}.`
      );
      await loadAll();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Không thể huấn luyện lại mô hình.');
    } finally {
      setRetraining(false);
    }
  };

  const handleRetrainIntent = async () => {
    if (!isAdmin || retrainingIntent) return;
    setRetrainingIntent(true);
    try {
      const res = await retrainTutorIntentModel(42);
      setMetrics((prev) => (prev ? { ...prev, tutor_intent_metrics: res } : prev));
      const alData = await getTutorActiveLearning(25).catch(() => null);
      if (alData) setActiveLearning(alData);
      toast.success(
        `Huấn luyện lại 4 thuật toán NLP thành công! Quán quân ${res.selected_model} • Accuracy ${(res.accuracy * 100).toFixed(1)}% • Đã nạp ${res.active_samples_used || 0} mẫu Active Learning.`
      );
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Không thể huấn luyện lại mô hình NLP Pando.');
    } finally {
      setRetrainingIntent(false);
    }
  };

  const handleReviewSample = async (sampleId, nextStatus) => {
    if (!isAdmin || reviewingSampleId) return;
    setReviewingSampleId(sampleId);
    try {
      const chosenIntent = sampleDraftLabels[sampleId];
      await reviewTutorActiveSample(sampleId, {
        status: nextStatus,
        corrected_intent: nextStatus === 'APPROVED' ? chosenIntent : null,
      });
      const alData = await getTutorActiveLearning(25).catch(() => null);
      if (alData) setActiveLearning(alData);
      toast.success(
        nextStatus === 'APPROVED'
          ? `Đã duyệt mẫu #${sampleId} với nhãn ${chosenIntent}. Bấm Huấn luyện lại NLP để nạp vào .joblib!`
          : `Đã bỏ qua mẫu #${sampleId}.`
      );
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Không cập nhật được mẫu Active Learning.');
    } finally {
      setReviewingSampleId(null);
    }
  };

  const selectedStudent = useMemo(
    () => students.find((s) => s.user_id === selectedStudentId) || students[0] || null,
    [students, selectedStudentId]
  );

  const cm = metrics?.confusion_matrix;
  const cmMax = useMemo(() => {
    if (!cm?.matrix) return 1;
    return Math.max(1, ...cm.matrix.flat());
  }, [cm]);

  const classifierBenchmarks = metrics?.classifier_benchmarks || [];
  const regressorBenchmarks = metrics?.regressor_benchmarks || [];
  const perClassMetrics = metrics?.per_class_metrics || {};
  const ragStats = metrics?.rag_stats;

  const classifierChartData = useMemo(
    () =>
      classifierBenchmarks.map((item) => ({
        shortName: SHORT_MODEL_NAMES[item.name] || item.name,
        fullName: item.name,
        macroF1Pct: Number((item.macro_f1 * 100).toFixed(1)),
        rocAucPct: Number((item.roc_auc_ovr * 100).toFixed(1)),
      })),
    [classifierBenchmarks]
  );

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
      title="Phòng Lab AutoML, Explainable AI & Local RAG (V8.0-A)"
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
              <span>{retraining ? 'Đang chạy AutoML...' : 'Huấn luyện lại AutoML (Admin)'}</span>
            </button>
          )}
        </div>
      }
    >
      {error && (
        <div className="mb-5 p-4 rounded-[12px] bg-danger-soft border-2 border-red-300 dark:border-red-800 flex items-center justify-between gap-3">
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
        <PageSkeleton variant="table" />
      ) : (
        <div className="space-y-6">
          {/* Header thông tin AutoML & tệp .joblib */}
          <section className="card-tactile p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
            <div className="flex items-start gap-3.5 min-w-0 flex-1">
              <StemMascot size="sm" mood={retraining ? 'thinking' : 'focus'} className="hidden sm:inline-flex shrink-0 mt-0.5" />
              <div className="space-y-1.5 min-w-0">
                <div className="flex flex-wrap items-center gap-2 text-[11.5px]">
                  <span className="pill-playful px-2.5 py-0.5 bg-primary-soft border-primary/40 text-primary">
                    <BrainCircuit size={13.5} />
                    <span>Phiên bản {metrics.model_version}</span>
                  </span>
                  <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-subtle border border-borderline text-ink-secondary font-mono">
                    <Database size={12} />
                    <span>{metrics.artifact_files?.bundle || 'stem_ml_bundle.joblib'}</span>
                  </span>
                  <span className="pill-playful px-2.5 py-0.5 bg-success-soft border-emerald-400/50 text-success tabular-nums">
                    <Award size={12.5} />
                    <span>
                      {Number(metrics.dataset_size || 0).toLocaleString('vi-VN')} mẫu: {Number(metrics.train_size || 0).toLocaleString('vi-VN')} Train / {Number(metrics.test_size || 0).toLocaleString('vi-VN')} Test
                    </span>
                  </span>
                </div>
                <h2 className="font-heading text-[18px] font-extrabold text-ink leading-snug">
                  {metrics.algorithm_summary}
                </h2>
                <p className="text-[12.5px] text-ink-secondary tabular-nums">
                  5-Fold CV Macro-F1: <b className="text-ink">{(metrics.cv_f1_mean * 100).toFixed(1)}%</b> •
                  Weighted-F1: <b className="text-ink">{((metrics.weighted_f1 ?? metrics.macro_f1) * 100).toFixed(1)}%</b> •
                  Precision: <b className="text-ink">{(metrics.precision_macro * 100).toFixed(1)}%</b> •
                  Recall: <b className="text-ink">{(metrics.recall_macro * 100).toFixed(1)}%</b> •
                  Cập nhật: {formatDateTimeVN(metrics.trained_at)}
                </p>
              </div>
            </div>
          </section>

          {/* Dải 5 Thẻ KPI Chuẩn Nghiên cứu Khoa học */}
          <section aria-label="Chỉ số đánh giá AutoML chuẩn nghiên cứu" className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3.5 tabular-nums">
            <div className="card-tactile p-4 space-y-1">
              <p className="text-[11.5px] font-semibold text-ink-muted">Accuracy (Tập Test)</p>
              <p className="font-heading text-[25px] font-extrabold text-success leading-tight">
                {(metrics.accuracy * 100).toFixed(1)}%
              </p>
              <p className="text-[11px] font-mono text-ink-secondary truncate" title={metrics.selected_classifier}>
                Quán quân: {metrics.selected_classifier || 'AutoML'}
              </p>
            </div>

            <div className="card-tactile p-4 space-y-1">
              <p className="text-[11.5px] font-semibold text-ink-muted">Macro F1-Score</p>
              <p className="font-heading text-[25px] font-extrabold text-primary leading-tight">
                {(metrics.macro_f1 * 100).toFixed(1)}%
              </p>
              <p className="text-[11px] text-ink-secondary">
                5-Fold CV: {(metrics.cv_f1_mean * 100).toFixed(1)}%
              </p>
            </div>

            <div className="card-tactile p-4 space-y-1">
              <p className="text-[11.5px] font-semibold text-ink-muted">ROC-AUC (OvR Macro)</p>
              <p className="font-heading text-[25px] font-extrabold text-success leading-tight">
                {Number(metrics.roc_auc_ovr || 0).toFixed(4)}
              </p>
              <p className="text-[11px] text-ink-secondary">Phân tách 3 mức rủi ro</p>
            </div>

            <div className="card-tactile p-4 space-y-1">
              <p className="text-[11.5px] font-semibold text-ink-muted">MAE Điểm TT22</p>
              <p className="font-heading text-[25px] font-extrabold text-accent leading-tight">
                ±{metrics.score_mae.toFixed(2)} đ
              </p>
              <p className="text-[11px] text-ink-secondary">
                RMSE: {metrics.score_rmse.toFixed(2)} (thang 10)
              </p>
            </div>

            <div className="card-tactile p-4 space-y-1">
              <p className="text-[11.5px] font-semibold text-ink-muted">Hồi quy R² Score</p>
              <p className="font-heading text-[25px] font-extrabold text-ink leading-tight">
                {metrics.score_r2.toFixed(4)}
              </p>
              <p className="text-[11px] font-mono text-ink-secondary truncate" title={metrics.selected_regressor}>
                Quán quân: {metrics.selected_regressor || 'Regressor'}
              </p>
            </div>
          </section>

          {/* KHU VỰC ĐỐI CHỨNG ĐA THUẬT TOÁN (4 PHÂN LOẠI & 3 HỒI QUY + CHỈ SỐ TỪNG LỚP) */}
          <section className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            {/* Trái: Bảng & Biểu đồ đối chứng 4 thuật toán Phân loại */}
            <div className="lg:col-span-7 card-tactile p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="font-heading text-[15.5px] font-extrabold text-ink">
                    Đối chứng 4 Thuật toán Phân loại Nguy cơ (5-Fold CV + 600 mẫu Test)
                  </h3>
                  <p className="text-[12px] text-ink-secondary">
                    Hệ thống tự động chọn mô hình có Macro-F1 cao nhất để đóng gói vào tệp <code className="font-mono">.joblib</code>
                  </p>
                </div>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-[12px] tabular-nums">
                  <thead className="bg-subtle border-b border-borderline text-[11px] text-ink-secondary">
                    <tr>
                      <th className="px-3 py-2 font-bold">Thuật toán</th>
                      <th className="px-2.5 py-2 font-bold text-right">Accuracy</th>
                      <th className="px-2.5 py-2 font-bold text-right">Macro F1</th>
                      <th className="px-2.5 py-2 font-bold text-right">ROC-AUC</th>
                      <th className="px-2.5 py-2 font-bold text-right">5-Fold CV</th>
                      <th className="px-2.5 py-2 font-bold text-right">Train</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-bordersubtle">
                    {classifierBenchmarks.map((row) => (
                      <tr
                        key={row.name}
                        className={row.is_selected ? 'bg-success-soft/50' : 'hover:bg-subtle/40'}
                      >
                        <td className="px-3 py-2.5">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span className="font-mono font-bold text-ink">{row.name}</span>
                            {row.is_selected && (
                              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-success-soft text-success border border-emerald-400/70 dark:border-emerald-600/60 text-[10.5px] font-heading font-extrabold">
                                <CheckCircle2 size={11} />
                                <span>Được chọn</span>
                              </span>
                            )}
                          </div>
                        </td>
                        <td className="px-2.5 py-2.5 text-right font-mono font-semibold text-ink">
                          {(row.accuracy * 100).toFixed(2)}%
                        </td>
                        <td className="px-2.5 py-2.5 text-right font-mono font-bold text-primary">
                          {(row.macro_f1 * 100).toFixed(2)}%
                        </td>
                        <td className="px-2.5 py-2.5 text-right font-mono font-semibold text-success">
                          {Number(row.roc_auc_ovr).toFixed(4)}
                        </td>
                        <td className="px-2.5 py-2.5 text-right font-mono text-ink-secondary">
                          {(row.cv_f1_mean * 100).toFixed(2)}%
                        </td>
                        <td className="px-2.5 py-2.5 text-right font-mono text-ink-muted">
                          {row.train_time_ms} ms
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {classifierChartData.length > 0 && (
                <div className="h-[210px] w-full pt-1">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={classifierChartData} margin={{ top: 8, right: 12, left: -12, bottom: 4 }} barGap={6}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={chartPalette.grid} strokeOpacity={0.75} />
                      <XAxis
                        dataKey="shortName"
                        tick={{ fontSize: 11.5, fill: chartPalette.axis }}
                        tickLine={false}
                        axisLine={{ stroke: chartPalette.border }}
                      />
                      <YAxis
                        domain={[80, 100]}
                        unit="%"
                        tick={{ fontSize: 11, fill: chartPalette.axis }}
                        tickLine={false}
                        axisLine={false}
                      />
                      <Tooltip
                        contentStyle={tooltipStyle}
                        formatter={(val, name) => [`${val}%`, name]}
                        labelFormatter={(_, payload) => payload?.[0]?.payload?.fullName || ''}
                      />
                      <Legend
                        verticalAlign="top"
                        align="right"
                        height={26}
                        iconType="circle"
                        iconSize={8}
                        wrapperStyle={{ fontSize: '11.5px', color: chartPalette.axis }}
                      />
                      <Bar dataKey="macroF1Pct" name="Macro F1 (%)" fill={chartPalette.primary} barSize={20} radius={[6, 6, 0, 0]} />
                      <Bar dataKey="rocAucPct" name="ROC-AUC (%)" fill={chartPalette.success} barSize={20} radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            {/* Phải: Đối chứng 3 Hồi quy + Chỉ số chi tiết từng lớp */}
            <div className="lg:col-span-5 space-y-5">
              <div className="card-tactile p-5 space-y-3">
                <div>
                  <h3 className="font-heading text-[15px] font-extrabold text-ink">
                    Đối chứng 3 Thuật toán Hồi quy Điểm TT22
                  </h3>
                  <p className="text-[12px] text-ink-secondary">
                    Ưu tiên sai số tuyệt đối trung bình (MAE) thấp nhất trên thang 0–10
                  </p>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-[12px] tabular-nums">
                    <thead className="bg-subtle border-b border-borderline text-[11px] text-ink-secondary">
                      <tr>
                        <th className="px-2.5 py-2 font-bold">Mô hình</th>
                        <th className="px-2 py-2 font-bold text-right">MAE</th>
                        <th className="px-2 py-2 font-bold text-right">RMSE</th>
                        <th className="px-2 py-2 font-bold text-right">R²</th>
                        <th className="px-2 py-2 font-bold text-right">ms</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-bordersubtle">
                      {regressorBenchmarks.map((row) => (
                        <tr key={row.name} className={row.is_selected ? 'bg-success-soft/50' : ''}>
                          <td className="px-2.5 py-2">
                            <div className="flex flex-wrap items-center gap-1.5">
                              <span className="font-mono font-bold text-ink">{row.name}</span>
                              {row.is_selected && (
                                <span className="px-1.5 py-0.5 rounded-full bg-success-soft text-success border border-emerald-400/70 text-[10px] font-heading font-extrabold">
                                  Được chọn
                                </span>
                              )}
                            </div>
                          </td>
                          <td className="px-2 py-2 text-right font-mono font-bold text-accent">
                            {row.mae.toFixed(3)}
                          </td>
                          <td className="px-2 py-2 text-right font-mono text-ink-secondary">
                            {row.rmse.toFixed(3)}
                          </td>
                          <td className="px-2 py-2 text-right font-mono font-bold text-ink">
                            {row.r2_score.toFixed(4)}
                          </td>
                          <td className="px-2 py-2 text-right font-mono text-ink-muted">
                            {row.train_time_ms}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              <div className="card-tactile p-5 space-y-3">
                <div>
                  <h3 className="font-heading text-[15px] font-extrabold text-ink">
                    Chỉ số Chi tiết Từng Lớp (Per-Class Metrics)
                  </h3>
                  <p className="text-[12px] text-ink-secondary">
                    Đánh giá độ chính xác phát hiện riêng từng nhóm nguy cơ trên 600 mẫu kiểm định
                  </p>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-[12px] tabular-nums">
                    <thead className="bg-subtle border-b border-borderline text-[11px] text-ink-secondary">
                      <tr>
                        <th className="px-2.5 py-2 font-bold">Lớp rủi ro</th>
                        <th className="px-2 py-2 font-bold text-right">Precision</th>
                        <th className="px-2 py-2 font-bold text-right">Recall</th>
                        <th className="px-2 py-2 font-bold text-right">F1</th>
                        <th className="px-2 py-2 font-bold text-right">Mẫu</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-bordersubtle">
                      {RISK_ORDER.filter((k) => perClassMetrics[k]).map((k) => {
                        const m = perClassMetrics[k];
                        return (
                          <tr key={k}>
                            <td className="px-2.5 py-2">
                              <span className={`inline-block px-2 py-0.5 rounded-full border text-[10.5px] font-bold ${RISK_BADGE_CLS[k]}`}>
                                {k.replace('_RISK', '')}
                              </span>
                            </td>
                            <td className="px-2 py-2 text-right font-mono font-semibold text-ink">
                              {(m.precision * 100).toFixed(1)}%
                            </td>
                            <td className="px-2 py-2 text-right font-mono font-semibold text-ink">
                              {(m.recall * 100).toFixed(1)}%
                            </td>
                            <td className="px-2 py-2 text-right font-mono font-bold text-primary">
                              {(m.f1 * 100).toFixed(1)}%
                            </td>
                            <td className="px-2 py-2 text-right font-mono text-ink-muted">
                              {m.support}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </section>

          {/* Hàng 2: Feature Importances (Trái) & Ma trận Nhầm lẫn 3x3 (Phải) */}
          <section className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-7 card-paper p-5 space-y-3">
              <div>
                <h3 className="font-heading text-[15.5px] font-bold text-ink">
                  Trọng số Đặc trưng Toàn cục (Global Feature Importances %)
                </h3>
                <p className="text-[12px] text-ink-secondary">
                  Mức độ ảnh hưởng trung bình của 8 hành vi học tập trên mô hình quán quân {metrics.selected_classifier} &amp; {metrics.selected_regressor}
                </p>
              </div>
              <div className="h-[275px] w-full">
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
                  Hàng: Nhãn Thực tế • Cột: Mô hình Dự đoán (600 mẫu kiểm định độc lập)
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

          {/* EXPLAINABLE AI CỤC BỘ KIỂU SHAP (LOCAL FEATURE WATERFALL) */}
          <section className="card-tactile p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-bordersubtle">
              <div className="flex items-center gap-2">
                <Sparkles size={17} strokeWidth={2} className="text-primary" />
                <div>
                  <h3 className="font-heading text-[15.5px] font-extrabold text-ink">
                    Explainable AI Cục bộ kiểu SHAP (Local Feature Waterfall)
                  </h3>
                  <p className="text-[12px] text-ink-secondary">
                    Định lượng mức kéo điểm lên (<span className="text-success font-semibold">+ xanh ngọc</span>) hoặc kéo điểm xuống (<span className="text-danger font-semibold">- đỏ san hô</span>) của từng đặc trưng so với trung vị chuẩn nền
                  </p>
                </div>
              </div>
              <div className="inline-flex items-center gap-1 p-1 rounded-[10px] bg-subtle border border-borderline text-[12px]">
                <button
                  type="button"
                  onClick={() => setShapSourceMode('student')}
                  className={`px-3 py-1 rounded-lg font-semibold cursor-pointer transition duration-150 ${
                    shapSourceMode === 'student'
                      ? 'bg-surface text-ink shadow-sm'
                      : 'text-ink-secondary hover:text-ink'
                  }`}
                >
                  Học sinh đang chọn
                </button>
                <button
                  type="button"
                  onClick={() => setShapSourceMode('whatif')}
                  className={`px-3 py-1 rounded-lg font-semibold cursor-pointer transition duration-150 ${
                    shapSourceMode === 'whatif'
                      ? 'bg-surface text-ink shadow-sm'
                      : 'text-ink-secondary hover:text-ink'
                  }`}
                >
                  Kịch bản What-If
                </button>
              </div>
            </div>

            {shapSourceMode === 'student' && selectedStudent ? (
              <ShapWaterfallPanel
                targetTitle={`Giải thích dự báo cho ${selectedStudent.full_name} (@${selectedStudent.username})`}
                targetSubtitle={`Khối Lớp ${selectedStudent.grade_level || '—'} · Bấm vào bất kỳ học sinh nào ở bảng Cảnh báo sớm bên dưới để đổi hồ sơ phân tích`}
                prediction={selectedStudent}
              />
            ) : simResult ? (
              <ShapWaterfallPanel
                targetTitle="Giải thích dự báo cho Kịch bản Giả lập What-If hiện tại"
                targetSubtitle="Kéo 8 thanh trượt bên dưới rồi bấm Chạy suy luận What-If để quan sát thanh đóng góp SHAP biến thiên trực tiếp"
                prediction={simResult}
              />
            ) : (
              <PageSkeleton variant="lesson" />
            )}
          </section>

          {/* Bộ Mô phỏng Kịch bản What-If chạy trực tiếp qua .joblib */}
          <section className="card-paper p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-bordersubtle">
              <div className="flex items-center gap-2">
                <Sliders size={17} strokeWidth={1.75} className="text-primary" />
                <div>
                  <h3 className="font-heading text-[15.5px] font-bold text-ink">
                    Bộ Mô phỏng Kịch bản What-If (Suy luận Trực tiếp từ .joblib)
                  </h3>
                  <p className="text-[12px] text-ink-secondary">
                    Thay đổi 8 đặc trưng học tập rồi bấm chạy mô phỏng để xem mô hình &amp; biểu đồ SHAP phản hồi tức thì
                  </p>
                </div>
              </div>
              <button
                type="button"
                disabled={simRunning}
                onClick={() => runSimulation(simFeatures, true)}
                className="btn-tactile-accent px-4 py-2 text-[12.5px]"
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

              <div className="lg:col-span-5 p-4 rounded-[12px] bg-subtle/70 border-2 border-borderline space-y-3.5">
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

          {/* HỘP KIỂM THỬ LOCAL VECTOR RAG TRỰC TIẾP (< 30MS, OFFLINE TF-IDF + COSINE) */}
          <section className="card-tactile p-5 space-y-4">
            <div className="flex flex-wrap items-start justify-between gap-3 pb-3 border-b border-bordersubtle">
              <div className="flex items-start gap-2.5">
                <BookOpen size={18} strokeWidth={2} className="text-primary shrink-0 mt-0.5" />
                <div>
                  <h3 className="font-heading text-[15.5px] font-extrabold text-ink">
                    Kiểm thử Động cơ Hybrid Dense-Sparse Chunked RAG (TF-IDF + 96-dim LSA + RRF)
                  </h3>
                  <p className="text-[12px] text-ink-secondary">
                    Tách đoạn tri thức giữ trọn KaTeX, hợp nhất hạng từ khóa &amp; vector ngữ nghĩa 96 chiều bằng Reciprocal Rank Fusion (&lt; 25ms, 100% offline)
                  </p>
                </div>
              </div>
              {ragStats && (
                <div className="flex flex-wrap items-center gap-1.5 text-[11px] font-mono tabular-nums">
                  <span className="pill-playful px-2.5 py-0.5 bg-primary-soft border-primary/40 text-primary">
                    {ragStats.indexed_chunks || ragStats.total_documents} đoạn / {ragStats.total_documents} học liệu
                  </span>
                  <span className="px-2 py-0.5 rounded-md bg-success-soft border border-emerald-400/50 text-success font-bold">
                    {ragStats.embedding_dims || 96}-dim LSA · RRF
                  </span>
                  <span className="px-2 py-0.5 rounded-md bg-subtle border border-borderline text-ink-secondary">
                    5E: {ragStats.breakdown?.LESSON ?? 0} · Lab: {ragStats.breakdown?.SIMULATION ?? 0} · Code: {ragStats.breakdown?.CODING ?? 0} · Anh: {ragStats.breakdown?.ENGLISH ?? 0}
                  </span>
                </div>
              )}
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                runRagSearch();
              }}
              className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2.5"
            >
              <div className="relative flex-1">
                <Search size={15} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-ink-muted pointer-events-none" />
                <input
                  type="text"
                  value={ragQuery}
                  onChange={(e) => setRagQuery(e.target.value)}
                  placeholder="Nhập khái niệm cần truy hồi (VD: định luật Ôm, con trỏ trong C, câu điều kiện tiếng Anh)..."
                  className="w-full pl-9 pr-3.5 py-2.5 rounded-[12px] border-2 border-borderline bg-surface text-[13px] text-ink focus:outline-none focus:border-primary"
                />
              </div>
              <button
                type="submit"
                disabled={ragLoading || ragQuery.trim().length < 2}
                className="btn-tactile-primary px-4 py-2.5 text-[13px] shrink-0"
              >
                {ragLoading ? <Loader2 size={14.5} className="animate-spin" /> : <Search size={14.5} strokeWidth={2.2} />}
                <span>Truy hồi RAG</span>
              </button>
            </form>

            <div className="flex flex-wrap items-center gap-2 text-[12px]">
              <span className="text-ink-muted font-medium">Thử nhanh:</span>
              {RAG_DEMO_QUERIES.map((demoQ) => (
                <button
                  key={demoQ}
                  type="button"
                  disabled={ragLoading}
                  onClick={() => runRagSearch(demoQ)}
                  className="px-2.5 py-1 rounded-lg border border-borderline bg-subtle hover:bg-surface hover:border-primary/60 text-ink-secondary hover:text-primary font-semibold cursor-pointer transition duration-150"
                >
                  {demoQ}
                </button>
              ))}
            </div>

            {ragResult && (
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 pt-1">
                <div className="lg:col-span-6 p-4 rounded-[12px] bg-subtle/60 border border-borderline space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] font-mono tabular-nums">
                    <span className="pill-playful px-2 py-0.5 bg-success-soft border-emerald-400/60 text-success">
                      {ragResult.source} · {ragResult.retrieval_ms} ms
                    </span>
                    <span className="text-ink-muted">
                      Quét {ragResult.indexed_total} nguồn tri thức SQLite
                    </span>
                  </div>
                  <MathMarkdown content={ragResult.reply_md} className="academic-prose text-[13px]" />
                </div>

                <div className="lg:col-span-6 space-y-2.5">
                  <p className="text-[12px] font-heading font-extrabold text-ink">
                    Top {ragResult.citations?.length || 0} Nguồn Học liệu Khớp Nhất (Cosine Similarity)
                  </p>
                  {(ragResult.citations || []).length > 0 ? (
                    <div className="space-y-2.5">
                      {ragResult.citations.map((cit, idx) => (
                        <Link
                          key={`${cit.source_type}-${cit.source_id}-${idx}`}
                          to={cit.route || '/curriculum'}
                          className="card-tactile card-interactive group p-3.5 flex items-start justify-between gap-3"
                        >
                          <div className="min-w-0 flex-1 space-y-1">
                            <div className="flex flex-wrap items-center gap-1.5 text-[10.5px]">
                              <span className="px-2 py-0.5 rounded-md bg-primary-soft text-primary font-heading font-extrabold">
                                {SOURCE_TYPE_LABELS[cit.source_type] || cit.source_type}
                              </span>
                              <span className="text-ink-muted truncate">{cit.subtitle}</span>
                            </div>
                            <p className="font-heading text-[13.5px] font-extrabold text-ink group-hover:text-primary leading-snug">
                              {cit.title}
                            </p>
                            <p className="text-[12px] text-ink-secondary line-clamp-2 leading-relaxed">
                              {cit.snippet}
                            </p>
                          </div>
                          <div className="flex flex-col items-end gap-1.5 shrink-0 tabular-nums">
                            <span className="px-2 py-0.5 rounded-full bg-success-soft text-success border border-emerald-400/60 font-mono text-[11.5px] font-extrabold">
                              {cit.similarity_pct}%
                            </span>
                            <span className="inline-flex items-center gap-0.5 text-[11px] font-bold text-primary">
                              <span>Mở bài</span>
                              <ArrowUpRight size={12} strokeWidth={2.2} />
                            </span>
                          </div>
                        </Link>
                      ))}
                    </div>
                  ) : (
                    <p className="text-[12.5px] text-ink-muted">Không tìm thấy nguồn trích dẫn vượt ngưỡng khớp.</p>
                  )}
                </div>
              </div>
            )}
          </section>

          {/* Thẻ Siêu Mô hình NLP 16 Ý định (12 Học sinh + 4 Giáo viên) + Đối chứng 4 Thuật toán + Active Learning (V8.3) */}
          {metrics?.tutor_intent_metrics && (
            <section className="card-tactile p-5 space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-bordersubtle">
                <div className="flex items-start gap-2.5 min-w-0">
                  <div className="w-9 h-9 rounded-[11px] bg-primary-soft border border-primary/35 text-primary flex items-center justify-center shrink-0 mt-0.5">
                    <MessageSquare size={17} strokeWidth={2.2} aria-hidden="true" />
                  </div>
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="font-heading text-[15.5px] font-extrabold text-ink">
                        Mô hình NLP {metrics.tutor_intent_metrics.num_intents || 16} Ý định (12 Học sinh + 4 Giáo viên) &amp; Active Learning
                      </h3>
                      <span className="px-2 py-0.5 rounded-full text-[11px] font-mono bg-subtle border border-borderline text-ink-secondary">
                        {metrics.tutor_intent_metrics.artifact_files?.bundle || 'pando_intent_bundle.joblib'}
                      </span>
                    </div>
                    <p className="text-[12px] text-ink-secondary mt-0.5">
                      Quán quân: <b className="text-ink">{metrics.tutor_intent_metrics.selected_model}</b> •{' '}
                      {metrics.tutor_intent_metrics.split_strategy || 'GroupShuffleSplit 80/20'} •{' '}
                      <span className="tabular-nums">
                        {Number(metrics.tutor_intent_metrics.dataset_size || 0).toLocaleString('vi-VN')} mẫu (
                        {metrics.tutor_intent_metrics.train_size} Train / {metrics.tutor_intent_metrics.test_size} Test độc lập ·{' '}
                        {metrics.tutor_intent_metrics.active_samples_used || 0} mẫu Active Learning)
                      </span>
                    </p>
                  </div>
                </div>

                {isAdmin && (
                  <button
                    type="button"
                    disabled={retrainingIntent}
                    onClick={handleRetrainIntent}
                    className="btn-tactile-primary px-3.5 py-2 rounded-[11px] border-2 text-[12.5px] font-heading font-extrabold inline-flex items-center gap-1.5 shrink-0 cursor-pointer"
                  >
                    {retrainingIntent ? (
                      <Loader2 size={14} className="animate-spin" aria-hidden="true" />
                    ) : (
                      <RefreshCw size={14} strokeWidth={2.2} aria-hidden="true" />
                    )}
                    <span>{retrainingIntent ? 'Đang huấn luyện 4 thuật toán...' : 'Huấn luyện lại NLP kèm mẫu thực tế'}</span>
                  </button>
                )}
              </div>

              {/* 4 KPI thực đo của Mô hình NLP Ý định */}
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 tabular-nums">
                <div className="rounded-[12px] bg-subtle border border-borderline p-3">
                  <p className="text-[11px] font-bold uppercase text-ink-muted">Accuracy (Test)</p>
                  <p className="font-heading text-[21px] font-extrabold text-primary mt-0.5">
                    {(Number(metrics.tutor_intent_metrics.accuracy || 0) * 100).toFixed(2)}%
                  </p>
                </div>
                <div className="rounded-[12px] bg-subtle border border-borderline p-3">
                  <p className="text-[11px] font-bold uppercase text-ink-muted">Macro-F1 (Test)</p>
                  <p className="font-heading text-[21px] font-extrabold text-success mt-0.5">
                    {(Number(metrics.tutor_intent_metrics.macro_f1 || 0) * 100).toFixed(2)}%
                  </p>
                </div>
                <div className="rounded-[12px] bg-subtle border border-borderline p-3">
                  <p className="text-[11px] font-bold uppercase text-ink-muted">5-Fold GroupKFold</p>
                  <p className="font-heading text-[21px] font-extrabold text-ink mt-0.5">
                    {(Number(metrics.tutor_intent_metrics.cv_f1_mean || 0) * 100).toFixed(2)}%
                  </p>
                </div>
                <div className="rounded-[12px] bg-subtle border border-borderline p-3">
                  <p className="text-[11px] font-bold uppercase text-ink-muted">Hài lòng người dùng</p>
                  <p className="font-heading text-[21px] font-extrabold text-accent mt-0.5">
                    {activeLearning?.stats ? `${activeLearning.stats.helpful_rate_pct}%` : '100%'}
                  </p>
                </div>
              </div>

              {/* Bảng Đối chứng 4 Thuật toán NLP */}
              {Array.isArray(metrics.tutor_intent_metrics.nlp_benchmarks || metrics.tutor_intent_metrics.benchmarks) && (
                <div className="overflow-x-auto rounded-[12px] border border-borderline">
                  <table className="w-full text-left text-[12.5px]">
                    <thead className="bg-subtle border-b border-borderline text-[11px] uppercase text-ink-secondary">
                      <tr>
                        <th className="px-3.5 py-2 font-bold">Thuật toán NLP ({metrics.tutor_intent_metrics.num_intents || 16} Ý định)</th>
                        <th className="px-3 py-2 font-bold text-right">Accuracy</th>
                        <th className="px-3 py-2 font-bold text-right">Macro-F1</th>
                        <th className="px-3 py-2 font-bold text-right">5-Fold CV</th>
                        <th className="px-3 py-2 font-bold text-right">Thời gian</th>
                        <th className="px-3 py-2 font-bold text-center">Trạng thái</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-bordersubtle tabular-nums">
                      {(metrics.tutor_intent_metrics.nlp_benchmarks || metrics.tutor_intent_metrics.benchmarks).map((b) => (
                        <tr key={b.name} className={b.is_selected ? 'bg-primary-soft/45' : ''}>
                          <td className="px-3.5 py-2 font-mono font-bold text-ink">{b.name}</td>
                          <td className="px-3 py-2 text-right font-mono font-semibold text-ink">
                            {(Number(b.accuracy || 0) * 100).toFixed(2)}%
                          </td>
                          <td className="px-3 py-2 text-right font-mono font-bold text-primary">
                            {(Number(b.macro_f1 || 0) * 100).toFixed(2)}%
                          </td>
                          <td className="px-3 py-2 text-right font-mono text-ink-secondary">
                            {(Number(b.cv_f1_mean || 0) * 100).toFixed(2)}%
                          </td>
                          <td className="px-3 py-2 text-right font-mono text-ink-muted">{b.train_time_ms}ms</td>
                          <td className="px-3 py-2 text-center">
                            {b.is_selected ? (
                              <span className="px-2 py-0.5 rounded-full bg-success-soft border border-emerald-400/60 text-success text-[11px] font-heading font-extrabold">
                                Được chọn (.joblib)
                              </span>
                            ) : (
                              <span className="text-[11px] text-ink-muted">Đối chứng</span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              {/* 12 nhãn ý định tiếng Việt kèm F1 thực đo từng lớp */}
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2">
                {(metrics.tutor_intent_metrics.intents || []).map((it) => {
                  const clsMetric = metrics.tutor_intent_metrics.per_class_metrics?.[it.code];
                  return (
                    <div
                      key={it.code}
                      className="rounded-[11px] bg-surface border border-borderline px-3 py-2 space-y-0.5"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono text-[10px] font-bold text-primary truncate">
                          {it.code}
                        </span>
                        {clsMetric && (
                          <span className="px-1.5 py-0.5 rounded bg-success-soft text-success font-mono text-[10px] font-extrabold tabular-nums">
                            F1 {(Number(clsMetric.f1 || 0) * 100).toFixed(0)}%
                          </span>
                        )}
                      </div>
                      <p className="font-heading text-[12px] font-bold text-ink leading-snug">
                        {it.label_vi}
                      </p>
                    </div>
                  );
                })}
              </div>

              {/* Hàng đợi Active Learning (Human-in-the-Loop) */}
              {activeLearning && (
                <div className="rounded-[14px] bg-subtle border-2 border-borderline p-4 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h4 className="font-heading text-[14px] font-extrabold text-ink">
                        Hàng đợi Active Learning (Tự học từ phản hồi &amp; câu tin cậy &lt; 65%)
                      </h4>
                      <p className="text-[12px] text-ink-secondary tabular-nums">
                        Chờ duyệt: <b>{activeLearning.stats?.pending_samples ?? 0}</b> · Đã duyệt sẵn sàng nạp:{' '}
                        <b className="text-success">{activeLearning.stats?.approved_samples ?? 0}</b> · Tổng phản hồi:{' '}
                        <b>{activeLearning.stats?.total_feedback ?? 0}</b>
                      </p>
                    </div>
                  </div>

                  {(!activeLearning.items || activeLearning.items.length === 0) ? (
                    <p className="text-[12.5px] text-ink-muted py-2">
                      Chưa có câu hỏi nào bị góp ý (&ldquo;Chưa đúng ý&rdquo;) hoặc có độ tin cậy dưới 65%. Khi học sinh góp ý trong Chatbox Pando, mẫu sẽ tự xuất hiện tại đây để Admin gán nhãn chuẩn.
                    </p>
                  ) : (
                    <div className="space-y-2 max-h-[260px] overflow-y-auto pr-1">
                      {activeLearning.items.slice(0, 10).map((s) => (
                        <div
                          key={s.sample_id}
                          className="rounded-[11px] bg-surface border border-borderline p-3 flex flex-col lg:flex-row lg:items-center justify-between gap-2.5 text-[12px]"
                        >
                          <div className="min-w-0 flex-1 space-y-0.5">
                            <p className="font-semibold text-ink break-words">&ldquo;{s.utterance_text}&rdquo;</p>
                            <p className="text-[11px] font-mono text-ink-muted tabular-nums">
                              Dự đoán: <b className="text-primary">{s.predicted_intent}</b> ({Math.round(Number(s.confidence || 0) * 100)}%)
                              {s.corrected_intent ? ` → Nhãn chuẩn: ${s.corrected_intent}` : ''} · Trạng thái: <b>{s.status}</b>
                            </p>
                          </div>

                          {isAdmin && s.status === 'PENDING' && (
                            <div className="flex flex-wrap items-center gap-1.5 shrink-0">
                              <select
                                aria-label={`Chọn nhãn chuẩn cho mẫu ${s.sample_id}`}
                                value={sampleDraftLabels[s.sample_id] || s.predicted_intent}
                                onChange={(e) =>
                                  setSampleDraftLabels((prev) => ({ ...prev, [s.sample_id]: e.target.value }))
                                }
                                className="px-2 py-1 rounded-lg bg-subtle border border-borderline text-[11.5px] font-mono text-ink"
                              >
                                {(activeLearning.intent_labels || []).map((opt) => (
                                  <option key={opt.code} value={opt.code}>
                                    {opt.code} — {opt.label_vi}
                                  </option>
                                ))}
                              </select>
                              <button
                                type="button"
                                disabled={reviewingSampleId === s.sample_id}
                                onClick={() => handleReviewSample(s.sample_id, 'APPROVED')}
                                className="btn-tactile-success px-2.5 py-1 rounded-lg border text-[11.5px] font-heading font-bold cursor-pointer"
                              >
                                Duyệt mẫu
                              </button>
                              <button
                                type="button"
                                disabled={reviewingSampleId === s.sample_id}
                                onClick={() => handleReviewSample(s.sample_id, 'IGNORED')}
                                className="btn-tactile-secondary px-2.5 py-1 rounded-lg border text-[11.5px] font-heading font-bold cursor-pointer"
                              >
                                Bỏ qua
                              </button>
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </section>
          )}

          {/* Bảng Cảnh báo Sớm ML cho toàn bộ học sinh (Click dòng để xem SHAP ngay) */}
          <section className="card-paper overflow-hidden">
            <div className="px-5 py-3.5 bg-subtle border-b border-borderline flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <AlertTriangle size={16} strokeWidth={1.75} className="text-accent" />
                <h3 className="font-heading text-[15px] font-bold text-ink">
                  Bảng Dự báo Rủi ro &amp; Điểm Cuối kỳ TT22 Toàn lớp ({students.length} học sinh)
                </h3>
              </div>
              <span className="text-[12px] text-ink-muted">
                Bấm vào bất kỳ học sinh nào để phân tích biểu đồ SHAP cục bộ phía trên
              </span>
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
                    <th className="px-4 py-2.5 font-bold">Gợi ý cải thiện định lượng</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-bordersubtle tabular-nums">
                  {students.map((st) => {
                    const isSelected = shapSourceMode === 'student' && selectedStudent?.user_id === st.user_id;
                    return (
                      <tr
                        key={st.user_id}
                        onClick={() => {
                          setSelectedStudentId(st.user_id);
                          setShapSourceMode('student');
                        }}
                        className={`cursor-pointer transition duration-150 ${
                          isSelected ? 'bg-primary-soft/60' : 'hover:bg-subtle/40'
                        }`}
                      >
                        <td className="px-4 py-3">
                          <div className="flex items-center gap-2">
                            <span
                              className={`w-2 h-2 rounded-full shrink-0 ${
                                isSelected ? 'bg-primary' : 'bg-transparent'
                              }`}
                              aria-hidden="true"
                            />
                            <div>
                              <p className="font-semibold text-ink">{st.full_name}</p>
                              <p className="text-[11px] font-mono text-ink-muted">
                                @{st.username} {st.grade_level ? `• Lớp ${st.grade_level}` : ''}
                              </p>
                            </div>
                          </div>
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
                          {st.actionable_gain?.summary_vi || st.top_factors?.[0]?.advice || 'Duy trì nhịp độ học hiện tại.'}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      )}
    </AppShell>
  );
}
