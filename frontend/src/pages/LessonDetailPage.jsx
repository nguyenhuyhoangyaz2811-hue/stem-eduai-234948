import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  ArrowRight,
  BookMarked,
  BookOpen,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  Compass,
  FileText,
  FlaskConical,
  HelpCircle,
  ListTree,
  Monitor,
  Save,
  Target,
  XCircle,
} from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import MathMarkdown from '../components/UI/MathMarkdown';
import { LessonWorkspaceSkeleton } from '../components/UI/Skeleton';
import StudyCompanionDrawer from '../components/UI/StudyCompanionDrawer';
import { useToast } from '../components/UI/Toast';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';
import {
  CURRICULUM_TRACK_META,
  DIFFICULTY_META,
  FIVE_E_STAGES,
  SUBJECT_META,
  TEXTBOOKS,
  formatDateTimeVN,
  getStoredTextbook,
  setStoredTextbook,
} from '../constants/stemConstants';

function extractHeadings(markdown) {
  if (!markdown) return [];
  return String(markdown)
    .split('\n')
    .filter((line) => /^#{1,3}\s+/.test(line.trim()))
    .map((line, idx) => {
      const level = line.trim().match(/^#+/)[0].length;
      const text = line.trim().replace(/^#+\s+/, '');
      return { id: `h-${idx}`, level, text };
    });
}

export default function LessonDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const { showToast } = useToast();

  const [workspace, setWorkspace] = useState(null);
  const [loading, setLoading] = useState(true);
  const [notFound, setNotFound] = useState(false);
  const [error, setError] = useState('');

  // Trạng thái lộ trình học chủ động 5E
  const [activeStage, setActiveStage] = useState('engage');
  const [predictionText, setPredictionText] = useState('');
  const [predictionSaved, setPredictionSaved] = useState(false);
  const [selectedCheckIdx, setSelectedCheckIdx] = useState(null);
  const [checkSubmitted, setCheckSubmitted] = useState(false);

  // Ghi chú Cornell 2 cột (Từ khóa/Công thức + Tóm tắt bằng lời của em)
  const [keyFormulas, setKeyFormulas] = useState('');
  const [noteContent, setNoteContent] = useState('');
  const [previewNote, setPreviewNote] = useState(false);
  const [savingNote, setSavingNote] = useState(false);
  const [togglingComplete, setTogglingComplete] = useState(false);
  const [readingScale, setReadingScale] = useState(0); // -1, 0, +1 cỡ chữ đọc thoải mái
  const [presenterMode, setPresenterMode] = useState(false);
  const [selectedTextbook, setSelectedTextbook] = useState(
    () => user?.preferred_textbook || getStoredTextbook()
  );

  // Đồng bộ ánh xạ bộ SGK ngay khi học sinh đổi bộ sách từ Modal
  useEffect(() => {
    if (user?.preferred_textbook) {
      setSelectedTextbook(user.preferred_textbook);
    }
  }, [user?.preferred_textbook]);

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setNotFound(false);
    setError('');
    setSelectedCheckIdx(null);
    setCheckSubmitted(false);
    setPredictionText('');
    setPredictionSaved(false);
    setActiveStage('engage');
    try {
      const { data } = await api.get(`/lessons/${id}/workspace`);
      setWorkspace(data);
      setNoteContent(data.note?.content || '');
      setKeyFormulas(data.note?.key_formulas || '');
    } catch (err) {
      if (err.response?.status === 404) {
        setNotFound(true);
      } else {
        setError(err.response?.data?.detail || 'Không tải được nội dung bài học.');
      }
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadWorkspace();
  }, [loadWorkspace]);

  const headings = useMemo(
    () => extractHeadings(workspace?.lesson?.content_md),
    [workspace?.lesson?.content_md]
  );

  const jumpToStage = (stageId) => {
    setActiveStage(stageId);
    const el = document.getElementById(`stage-${stageId}`);
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  const handleToggleCompleted = async () => {
    if (!workspace || togglingComplete) return;
    setTogglingComplete(true);
    const nextState = workspace.progress?.is_completed !== 1;
    try {
      const { data } = await api.post(`/lessons/${id}/progress`, { is_completed: nextState });
      setWorkspace((prev) => ({
        ...prev,
        progress: { ...prev.progress, ...data },
      }));
      showToast(
        nextState ? 'Đã đánh dấu hoàn thành bài học 5E.' : 'Đã chuyển bài học về trạng thái đang học.'
      );
      if (nextState && typeof window !== 'undefined') {
        window.dispatchEvent(new CustomEvent('stem:celebrate'));
      }
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể cập nhật tiến độ bài học.', 'error');
    } finally {
      setTogglingComplete(false);
    }
  };

  const handleSaveCornellNote = async (e) => {
    e.preventDefault();
    setSavingNote(true);
    try {
      const { data } = await api.put(`/lessons/${id}/note`, {
        content: noteContent,
        key_formulas: keyFormulas,
      });
      setNoteContent(data.content || '');
      setKeyFormulas(data.key_formulas || '');
      setWorkspace((prev) => ({ ...prev, note: data }));
      showToast('Đã lưu ghi chú Cornell cá nhân (bảo toàn công thức KaTeX).');
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể lưu ghi chú.', 'error');
    } finally {
      setSavingNote(false);
    }
  };

  if (loading) {
    return (
      <AppShell title="Đang mở trạm học tập 5E...">
        <LessonWorkspaceSkeleton />
      </AppShell>
    );
  }

  if (notFound) {
    return (
      <AppShell title="Không tìm thấy bài học">
        <div className="max-w-lg bg-surface border border-borderline rounded-lg p-6 space-y-4">
          <h2 className="font-heading text-[18px] font-bold text-primary">
            Bài học #{id} không tồn tại hoặc đã bị gỡ
          </h2>
          <p className="text-[14px] text-ink-secondary">
            Vui lòng kiểm tra lại đường dẫn hoặc chọn chuyên đề khác trong Danh mục Học liệu STEM.
          </p>
          <Link
            to="/curriculum"
            className="inline-flex items-center gap-2 bg-primary-solid hover:bg-primary-solidhover text-white text-[13px] font-semibold px-4 py-2 rounded-lg"
          >
            <ArrowLeft size={15} strokeWidth={1.75} />
            <span>Quay lại Danh mục Học liệu</span>
          </Link>
        </div>
      </AppShell>
    );
  }

  const lesson = workspace?.lesson || {};
  const conceptCheck = lesson.concept_check || null;
  const subMeta = SUBJECT_META[lesson.subject_code] || SUBJECT_META.SCI;
  const diffMeta = DIFFICULTY_META[lesson.difficulty] || DIFFICULTY_META.MEDIUM;
  const isCompleted = workspace?.progress?.is_completed === 1;

  return (
    <AppShell
      title={lesson.title || 'Trạm Học tập 5E'}
      subtitle={`${lesson.subject_name || ''} • Chủ đề: ${lesson.topic_title || ''}`}
      presenterMode={presenterMode}
      actions={
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => {
              setPresenterMode((prev) => {
                const next = !prev;
                if (next) setReadingScale(1);
                else setReadingScale(0);
                return next;
              });
            }}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border text-[12px] font-semibold transition duration-150 ${
              presenterMode
                ? 'bg-primary-solid text-white border-transparent'
                : 'border-borderline text-ink-secondary hover:text-primary hover:bg-subtle'
            }`}
          >
            <Monitor size={14} strokeWidth={1.75} />
            <span>{presenterMode ? 'Thoát Trình chiếu' : 'Trình chiếu lớp học'}</span>
          </button>
          <Link
            to="/curriculum"
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-borderline text-[12px] font-medium text-ink-secondary hover:text-primary hover:bg-subtle"
          >
            <ArrowLeft size={14} strokeWidth={1.75} />
            <span className="hidden md:inline">Danh mục</span>
          </Link>
        </div>
      }
    >
      {error && (
        <div className="mb-4 p-3.5 rounded-lg bg-danger-soft border border-red-300 dark:border-red-800 text-[13px] text-danger font-medium">
          {error}
        </div>
      )}

      {/* Hộp Thông tin Chuẩn Chương trình GDPT 2018 & Công văn 3089 */}
      <section className="card-paper p-4 mb-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2.5">
          <div className="flex flex-wrap items-center gap-2 text-[12px]">
            <span className="px-2.5 py-0.5 rounded-full font-semibold bg-primary-soft text-primary border border-blue-200 dark:border-blue-800">
              {lesson.education_level || (lesson.grade_level <= 9 ? 'THCS' : 'THPT')} • Khối {lesson.grade_level} • Học kỳ{' '}
              {lesson.semester === 2 ? 'II' : 'I'}
            </span>
            <span
              className={`px-2.5 py-0.5 rounded-full text-[11.5px] font-semibold border ${
                (CURRICULUM_TRACK_META[lesson.curriculum_track] || CURRICULUM_TRACK_META.CORE).badgeClass
              }`}
            >
              {(CURRICULUM_TRACK_META[lesson.curriculum_track] || CURRICULUM_TRACK_META.CORE).label}
            </span>
            {lesson.khtn_strand && (
              <span className="px-2.5 py-0.5 rounded-full bg-subtle border border-borderline text-ink-secondary font-medium">
                KHTN · {lesson.khtn_strand}
              </span>
            )}
            <span className="px-2.5 py-0.5 rounded-full bg-subtle border border-borderline text-ink-secondary tabular-nums">
              Dự kiến {lesson.periods_count || 2} tiết
            </span>
          </div>

          <div className="inline-flex items-center gap-1.5">
            <BookMarked size={14} strokeWidth={1.75} className="text-primary" />
            <div className="inline-flex p-0.5 rounded-lg bg-subtle border border-borderline">
              {TEXTBOOKS.map((tb) => {
                const active = selectedTextbook === tb.code;
                return (
                  <button
                    key={tb.code}
                    type="button"
                    onClick={() => {
                      setSelectedTextbook(tb.code);
                      setStoredTextbook(tb.code);
                    }}
                    className={`px-2 py-0.5 rounded text-[11px] font-semibold transition duration-150 ${
                      active ? 'bg-surface text-primary shadow-sm' : 'text-ink-secondary hover:text-ink'
                    }`}
                  >
                    {tb.shortLabel}
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-3 text-[12.5px]">
          <div className="lg:col-span-5 p-3 rounded-[10px] bg-subtle/70 border border-bordersubtle">
            <p className="text-[11px] font-bold uppercase text-ink-muted mb-0.5">
              Ánh xạ SGK ({TEXTBOOKS.find((t) => t.code === selectedTextbook)?.name})
            </p>
            <p className="font-semibold text-ink">
              {lesson.textbook_map?.[selectedTextbook] ||
                (lesson.curriculum_track === 'STEM_CLUB'
                  ? 'Tài liệu Chủ đề STEM (CV 3089)'
                  : 'Đang cập nhật ánh xạ SGK')}
            </p>
          </div>
          <div className="lg:col-span-7 p-3 rounded-[10px] bg-subtle/70 border border-bordersubtle">
            <p className="text-[11px] font-bold uppercase text-ink-muted mb-0.5">
              Yêu cầu cần đạt (YCCĐ · <span className="font-mono text-primary">{lesson.yccd_code || 'GDPT-2018'}</span>)
            </p>
            <p className="text-ink-secondary leading-snug">
              {lesson.yccd_text || lesson.learning_goal || 'Nắm vững khái niệm nền tảng và vận dụng giải bài tập thực nghiệm STEM.'}
            </p>
          </div>
        </div>
      </section>

      {/* Thanh tiến trình Học tập Chủ động 5E / 5 hoạt động Công văn 3089 */}
      <nav
        aria-label="Lộ trình học tập 5E"
        className="bg-surface border border-borderline rounded-lg p-2.5 mb-5 grid grid-cols-2 sm:grid-cols-5 gap-2"
      >
        {FIVE_E_STAGES.map((stage) => {
          const isActive = activeStage === stage.id;
          return (
            <button
              type="button"
              key={stage.id}
              onClick={() => jumpToStage(stage.id)}
              className={`px-3 py-2 rounded-lg text-left border transition duration-150 ease-out ${
                isActive
                  ? 'bg-primary-solid text-white border-primary-solid'
                  : 'bg-subtle/60 text-ink-secondary border-borderline hover:bg-subtle hover:text-ink'
              }`}
            >
              <span
                className={`block text-[10.5px] font-mono uppercase ${
                  isActive ? 'text-white/80' : 'text-ink-muted'
                }`}
              >
                {stage.key}
              </span>
              <span className="block text-[12.5px] font-semibold truncate">{stage.label}</span>
            </button>
          );
        })}
      </nav>

      {/* Bố cục 8 / 4 toàn chiều rộng */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
        <div className="xl:col-span-8 space-y-5">
          {/* BƯỚC 1: KHƠI GỢI (ENGAGE) */}
          <section
            id="stage-engage"
            className="bg-surface border border-borderline rounded-lg p-5 space-y-3.5 scroll-mt-20"
          >
            <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-borderline">
              <div className="flex flex-wrap items-center gap-2">
                <span
                  className={`text-[11.5px] font-semibold px-2.5 py-0.5 rounded-full border ${subMeta.badgeClass}`}
                >
                  {subMeta.shortLabel}
                </span>
                <span className="text-[12px] font-medium px-2.5 py-0.5 rounded-full bg-subtle border border-borderline text-ink-secondary">
                  Khối lớp {lesson.grade_level}
                </span>
                <span
                  className={`text-[11.5px] font-semibold px-2.5 py-0.5 rounded-full border ${diffMeta.badgeClass}`}
                >
                  {diffMeta.label}
                </span>
              </div>
              <div className="flex items-center gap-3 text-[12px] text-ink-muted tabular-nums">
                <span className="inline-flex items-center gap-1">
                  <Clock size={14} strokeWidth={1.75} />
                  {lesson.duration_min} phút
                </span>
                <span>Biên soạn: {lesson.author_name}</span>
              </div>
            </div>

            <div className="flex items-center gap-2 text-accent">
              <Compass size={17} strokeWidth={1.75} />
              <h2 className="font-heading text-[15.5px] font-bold text-primary">
                Hoạt động 1 — Xác định vấn đề (Engage): Tình huống thực tế
              </h2>
            </div>

            <div className="p-4 rounded-lg bg-accent-soft/60 border border-teal-300 dark:border-teal-800 text-[14px] text-ink leading-relaxed">
              <MathMarkdown content={lesson.engage_prompt} />
            </div>

            <div className="space-y-2">
              <label
                htmlFor="engage-prediction"
                className="block text-[12px] font-semibold text-ink-secondary"
              >
                Dự đoán nhanh của em trước khi khám phá (không chấm điểm, giúp kích hoạt tư duy):
              </label>
              <div className="flex flex-col sm:flex-row gap-2">
                <input
                  id="engage-prediction"
                  value={predictionText}
                  onChange={(e) => {
                    setPredictionText(e.target.value);
                    setPredictionSaved(false);
                  }}
                  placeholder="Viết giả thuyết dự đoán ngắn gọn của em..."
                  className="flex-1 px-3 py-2 rounded-lg border border-borderline bg-subtle focus:bg-surface text-[13px] text-ink placeholder:text-ink-muted"
                />
                <button
                  type="button"
                  disabled={!predictionText.trim()}
                  onClick={() => {
                    setPredictionSaved(true);
                    jumpToStage('explore');
                  }}
                  className="px-4 py-2 rounded-lg bg-accent-solid hover:bg-accent-solidhover disabled:opacity-50 text-white text-[12.5px] font-semibold transition duration-150 shrink-0"
                >
                  Chốt dự đoán & Sang Khám phá
                </button>
              </div>
              {predictionSaved && (
                <p className="text-[12px] text-success font-medium">
                  Đã ghi nhận dự đoán ban đầu. Hãy kiểm chứng giả thuyết này ở Bước 2 và Bước 3!
                </p>
              )}
            </div>
          </section>

          {/* BƯỚC 2: KHÁM PHÁ PHÒNG LAB (EXPLORE) */}
          <section
            id="stage-explore"
            className="bg-surface border border-borderline rounded-lg p-5 space-y-3 scroll-mt-20"
          >
            <div className="flex items-center gap-2 text-accent">
              <FlaskConical size={17} strokeWidth={1.75} />
              <h2 className="font-heading text-[15.5px] font-bold text-primary">
                Hoạt động 2 — Khám phá thực nghiệm (Explore): Phòng thí nghiệm ảo
              </h2>
            </div>

            {workspace?.simulation ? (
              <div className="p-4 rounded-lg bg-subtle border border-borderline flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div className="space-y-1">
                  <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-surface border border-borderline text-ink-secondary">
                    {workspace.simulation.sim_type}
                  </span>
                  <h3 className="font-heading text-[14.5px] font-bold text-ink">
                    {workspace.simulation.title}
                  </h3>
                  <p className="text-[13px] text-ink-secondary leading-snug">
                    {workspace.simulation.guide_text}
                  </p>
                </div>
                <Link
                  to={`/simulations/${workspace.simulation.sim_id}`}
                  className="inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-lg bg-accent-solid hover:bg-accent-solidhover text-white text-[13px] font-semibold shrink-0 transition duration-150"
                >
                  <FlaskConical size={15} strokeWidth={1.75} />
                  <span>Mở Phòng Lab & Đo số liệu</span>
                </Link>
              </div>
            ) : (
              <div className="p-4 rounded-lg bg-subtle border border-borderline flex flex-wrap items-center justify-between gap-3">
                <p className="text-[13px] text-ink-secondary">
                  Bài học này có thể đối chiếu trên hệ sinh thái 16 Phòng Mô phỏng tương tác dùng chung.
                </p>
                <Link
                  to="/simulations"
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-borderline bg-surface hover:bg-canvas text-[12.5px] font-semibold text-primary"
                >
                  <span>Mở danh sách Phòng Lab</span>
                  <ArrowRight size={14} strokeWidth={1.75} />
                </Link>
              </div>
            )}
          </section>

          {/* BƯỚC 3: KIẾN TẠO LÝ THUYẾT (EXPLAIN) + KIỂM TRA HIỂU NHANH */}
          <article
            id="stage-explain"
            className="bg-surface border border-borderline rounded-lg p-5 md:p-7 space-y-5 scroll-mt-20"
          >
            <div className="flex flex-wrap items-center justify-between gap-2 text-primary">
              <div className="flex items-center gap-2">
                <BookOpen size={17} strokeWidth={1.75} />
                <h2 className="font-heading text-[16px] font-bold">
                  Hoạt động 3 — Nghiên cứu kiến thức nền (Explain) &amp; Công thức KaTeX
                </h2>
              </div>
              <div className="no-print inline-flex items-center gap-1 rounded-lg border border-borderline bg-subtle p-0.5 text-[11.5px] font-mono">
                <button
                  type="button"
                  onClick={() => setReadingScale((s) => Math.max(-1, s - 1))}
                  className="px-2 py-0.5 rounded hover:bg-surface text-ink-secondary"
                  title="Giảm cỡ chữ"
                >
                  A-
                </button>
                <button
                  type="button"
                  onClick={() => setReadingScale(0)}
                  className="px-2 py-0.5 rounded hover:bg-surface text-ink font-semibold"
                  title="Cỡ chữ mặc định"
                >
                  A
                </button>
                <button
                  type="button"
                  onClick={() => setReadingScale((s) => Math.min(2, s + 1))}
                  className="px-2 py-0.5 rounded hover:bg-surface text-ink-secondary"
                  title="Tăng cỡ chữ"
                >
                  A+
                </button>
              </div>
            </div>

            {lesson.learning_goal && (
              <div className="p-3.5 rounded-lg bg-subtle border border-borderline flex items-start gap-2.5">
                <Target size={17} strokeWidth={1.75} className="text-accent shrink-0 mt-0.5" />
                <div className="text-[13px]">
                  <span className="font-semibold text-primary">Chuẩn đầu ra cần đạt: </span>
                  <span className="text-ink-secondary">{lesson.learning_goal}</span>
                </div>
              </div>
            )}

            <div
              className={
                readingScale === -1
                  ? 'text-[13px]'
                  : readingScale === 1
                  ? 'text-[15.5px]'
                  : readingScale === 2
                  ? 'text-[17px]'
                  : ''
              }
            >
              <MathMarkdown content={lesson.content_md} />
            </div>

            {/* Câu hỏi Kiểm tra Hiểu nhanh (Inline Concept Check) */}
            {conceptCheck && (
              <div className="pt-4 border-t border-borderline space-y-3">
                <div className="flex items-center gap-2 text-ai">
                  <HelpCircle size={17} strokeWidth={1.75} />
                  <h3 className="font-heading text-[14.5px] font-bold text-primary">
                    Kiểm tra Hiểu nhanh (Inline Concept Check)
                  </h3>
                </div>
                <div className="p-4 rounded-lg bg-subtle border border-borderline space-y-3">
                  <div className="text-[14px] font-medium text-ink">
                    <MathMarkdown content={conceptCheck.question} />
                  </div>
                  <div className="space-y-2">
                    {(conceptCheck.options || []).map((opt, idx) => {
                      const picked = selectedCheckIdx === idx;
                      return (
                        <button
                          type="button"
                          key={idx}
                          onClick={() => {
                            setSelectedCheckIdx(idx);
                            setCheckSubmitted(false);
                          }}
                          className={`w-full text-left px-3.5 py-2.5 rounded-lg border text-[13px] transition duration-150 ${
                            picked
                              ? 'bg-primary-solid text-white border-primary-solid font-medium'
                              : 'bg-surface text-ink border-borderline hover:bg-canvas'
                          }`}
                        >
                          <MathMarkdown content={opt} inline />
                        </button>
                      );
                    })}
                  </div>
                  <div className="flex items-center gap-3">
                    <button
                      type="button"
                      disabled={selectedCheckIdx === null}
                      onClick={() => {
                        setCheckSubmitted(true);
                        if (selectedCheckIdx === conceptCheck.correct_index && typeof window !== 'undefined') {
                          window.dispatchEvent(new CustomEvent('stem:celebrate'));
                        }
                      }}
                      className="btn-tactile-accent px-4 py-2 text-[12.5px]"
                    >
                      Xác nhận hiểu bài
                    </button>
                  </div>

                  {checkSubmitted && (
                    <div
                      className={`p-3 rounded-lg border text-[13px] space-y-1 ${
                        selectedCheckIdx === conceptCheck.correct_index
                          ? 'bg-success-soft border-emerald-300 dark:border-emerald-800 text-ink'
                          : 'bg-danger-soft border-red-300 dark:border-red-800 text-ink'
                      }`}
                    >
                      <p className="font-semibold flex items-center gap-1.5">
                        {selectedCheckIdx === conceptCheck.correct_index ? (
                          <>
                            <CheckCircle2 size={15} strokeWidth={1.75} className="text-success" />
                            <span className="text-success">Chính xác! Em đã nắm đúng bản chất.</span>
                          </>
                        ) : (
                          <>
                            <XCircle size={15} strokeWidth={1.75} className="text-danger" />
                            <span className="text-danger">Chưa chính xác, xem lại giải thích ngắn bên dưới:</span>
                          </>
                        )}
                      </p>
                      <div className="text-ink-secondary">
                        <MathMarkdown content={conceptCheck.explanation} inline />
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}
          </article>

          {/* BƯỚC 4: VẬN DỤNG & GHI CHÉP CORNELL (ELABORATE) */}
          <form
            id="stage-elaborate"
            onSubmit={handleSaveCornellNote}
            className="bg-surface border border-borderline rounded-lg p-5 space-y-3.5 scroll-mt-20"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-primary">
                <FileText size={17} strokeWidth={1.75} />
                <h2 className="font-heading text-[15.5px] font-bold">
                  Hoạt động 4 — Vận dụng &amp; Ghi chú Cornell (Elaborate)
                </h2>
              </div>
              <button
                type="button"
                onClick={() => setPreviewNote((p) => !p)}
                className="text-[12px] font-semibold text-accent hover:underline"
              >
                {previewNote ? 'Quay lại chỉnh sửa' : 'Xem trước KaTeX'}
              </button>
            </div>

            {previewNote ? (
              <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
                <div className="md:col-span-5 p-3.5 rounded-lg bg-subtle border border-borderline space-y-1">
                  <p className="text-[11px] font-bold uppercase text-primary">Từ khóa / Công thức cốt lõi</p>
                  <MathMarkdown content={keyFormulas || '*Chưa ghi công thức cốt lõi.*'} />
                </div>
                <div className="md:col-span-7 p-3.5 rounded-lg bg-subtle border border-borderline space-y-1">
                  <p className="text-[11px] font-bold uppercase text-accent">Tóm tắt bằng lời của em</p>
                  <MathMarkdown content={noteContent || '*Chưa nhập phần tóm tắt.*'} />
                </div>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
                <div className="md:col-span-5 space-y-1">
                  <label
                    htmlFor="cornell-key-formulas"
                    className="block text-[12px] font-semibold text-ink-secondary"
                  >
                    Từ khóa & Công thức cốt lõi (LaTeX):
                  </label>
                  <textarea
                    id="cornell-key-formulas"
                    rows={5}
                    value={keyFormulas}
                    onChange={(e) => setKeyFormulas(e.target.value)}
                    placeholder="Ví dụ: $L = \frac{v_0^2 \sin(2\alpha)}{g}$, cực đại tại $\alpha = 45^\circ$..."
                    className="w-full px-3 py-2 rounded-lg border border-borderline text-[13px] font-mono text-ink bg-subtle focus:bg-surface placeholder:text-ink-muted"
                  />
                </div>
                <div className="md:col-span-7 space-y-1">
                  <label
                    htmlFor="lesson-personal-note"
                    className="block text-[12px] font-semibold text-ink-secondary"
                  >
                    Tóm tắt bằng lời của em & điều dễ nhầm cần tránh:
                  </label>
                  <textarea
                    id="lesson-personal-note"
                    rows={5}
                    value={noteContent}
                    onChange={(e) => setNoteContent(e.target.value)}
                    placeholder="Diễn giải lại nguyên lý theo cách hiểu của em để nhớ lâu hơn..."
                    className="w-full px-3 py-2 rounded-lg border border-borderline text-[13px] text-ink bg-subtle focus:bg-surface placeholder:text-ink-muted"
                  />
                </div>
              </div>
            )}

            <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
              <span className="text-[11.5px] text-ink-muted tabular-nums">
                {workspace?.note?.updated_at
                  ? `Cập nhật gần nhất: ${formatDateTimeVN(workspace.note.updated_at)}`
                  : 'Ghi chú Cornell riêng tư theo tài khoản, tự bảo toàn công thức LaTeX'}
              </span>
              <button
                type="submit"
                disabled={savingNote}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-primary-solid hover:bg-primary-solidhover disabled:opacity-50 text-white text-[12.5px] font-semibold transition duration-150"
              >
                <Save size={14} strokeWidth={1.75} />
                <span>{savingNote ? 'Đang lưu...' : 'Lưu ghi chú Cornell'}</span>
              </button>
            </div>
          </form>

          {/* BƯỚC 5: ĐÁNH GIÁ (EVALUATE) & ĐIỀU HƯỚNG BÀI TIẾP THEO */}
          <section
            id="stage-evaluate"
            className="bg-surface border border-borderline rounded-lg p-5 space-y-3.5 scroll-mt-20"
          >
            <div className="flex items-center gap-2 text-primary">
              <ClipboardCheck size={17} strokeWidth={1.75} />
              <h2 className="font-heading text-[15.5px] font-bold">
                Hoạt động 5 — Kiểm tra đánh giá (Evaluate): Luyện Socratic &amp; Đề 2025
              </h2>
            </div>

            {workspace?.quizzes?.length > 0 ? (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {workspace.quizzes.map((qz) => (
                  <div
                    key={qz.quiz_id}
                    className="p-3.5 rounded-lg bg-subtle border border-borderline flex flex-col justify-between gap-2.5"
                  >
                    <div>
                      <p className="text-[13.5px] font-bold text-ink">{qz.title}</p>
                      <p className="text-[12px] text-ink-muted tabular-nums mt-0.5">
                        {qz.question_count} câu hỏi • {qz.time_limit_min} phút • Đạt ≥ {qz.pass_score}/10
                      </p>
                    </div>
                    <Link
                      to={`/quizzes/${qz.quiz_id}/result-ai`}
                      className="inline-flex items-center justify-center gap-1.5 px-3.5 py-2 rounded-lg bg-primary-solid hover:bg-primary-solidhover text-white text-[12.5px] font-semibold transition duration-150"
                    >
                      <span>Mở bộ đề (Luyện tập Socratic / Thi tính giờ)</span>
                      <ArrowRight size={14} strokeWidth={1.75} />
                    </Link>
                  </div>
                ))}
              </div>
            ) : (
              <div className="flex flex-wrap items-center justify-between gap-3 p-3.5 rounded-lg bg-subtle border border-borderline">
                <p className="text-[13px] text-ink-secondary">
                  Chưa có bộ đề gắn riêng bài học này. Em có thể chọn đề tổng hợp trong kho bài tập.
                </p>
                <Link
                  to="/quizzes"
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-primary-solid hover:bg-primary-solidhover text-white text-[12.5px] font-semibold"
                >
                  <span>Tới Kho bài tập</span>
                  <ArrowRight size={14} strokeWidth={1.75} />
                </Link>
              </div>
            )}
          </section>

          {/* Điều hướng bài học trước / kế tiếp */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {workspace?.prev_lesson ? (
              <Link
                to={`/lessons/${workspace.prev_lesson.lesson_id}`}
                className="p-3.5 rounded-lg bg-surface border border-borderline hover:bg-subtle flex items-center gap-2.5 transition duration-150"
              >
                <ArrowLeft size={16} strokeWidth={1.75} className="text-primary shrink-0" />
                <div className="min-w-0">
                  <span className="text-[11px] text-ink-muted block">Bài học trước</span>
                  <span className="text-[13px] font-semibold text-ink truncate block">
                    {workspace.prev_lesson.title}
                  </span>
                </div>
              </Link>
            ) : (
              <div />
            )}

            {workspace?.next_lesson && (
              <Link
                to={`/lessons/${workspace.next_lesson.lesson_id}`}
                className="p-3.5 rounded-lg bg-surface border border-borderline hover:bg-subtle flex items-center justify-between gap-2.5 text-right transition duration-150"
              >
                <div className="min-w-0 flex-1">
                  <span className="text-[11px] text-ink-muted block">Bài học tiếp theo</span>
                  <span className="text-[13px] font-semibold text-ink truncate block">
                    {workspace.next_lesson.title}
                  </span>
                </div>
                <ArrowRight size={16} strokeWidth={1.75} className="text-primary shrink-0" />
              </Link>
            )}
          </div>
        </div>

        {/* Cột phụ 4/12 neo cố định: Hoàn thành bài + Mục lục tự sinh + Liên kết nhanh */}
        <aside className="xl:col-span-4 xl:sticky xl:top-20 space-y-4">
          <section className="bg-surface border border-borderline rounded-lg p-4 space-y-3">
            <div className="flex items-center justify-between">
              <span className="font-heading text-[14px] font-bold text-primary">
                Xác nhận tiến độ bài học
              </span>
              {isCompleted && (
                <span className="inline-flex items-center gap-1 text-[11.5px] font-semibold text-success">
                  <CheckCircle2 size={14} strokeWidth={1.75} /> Hoàn thành
                </span>
              )}
            </div>
            <button
              type="button"
              disabled={togglingComplete}
              onClick={handleToggleCompleted}
              className={`w-full inline-flex items-center justify-center gap-2 py-2.5 px-4 rounded-lg text-[13px] font-semibold border transition duration-150 ${
                isCompleted
                  ? 'bg-success-soft border-emerald-300 dark:border-emerald-800 text-success hover:opacity-90'
                  : 'bg-primary-solid hover:bg-primary-solidhover border-primary-solid text-white'
              }`}
            >
              <CheckCircle2 size={16} strokeWidth={1.75} />
              <span>
                {isCompleted ? 'Đã hoàn thành (Bấm để bỏ đánh dấu)' : 'Đánh dấu hoàn thành bài học'}
              </span>
            </button>
          </section>

          {headings.length > 0 && (
            <section className="bg-surface border border-borderline rounded-lg p-4 space-y-2.5">
              <div className="flex items-center gap-2 text-primary">
                <ListTree size={16} strokeWidth={1.75} />
                <h3 className="font-heading text-[14px] font-bold">Mục lục bài học</h3>
              </div>
              <ul className="space-y-1.5 text-[12.5px]">
                {headings.map((h) => (
                  <li
                    key={h.id}
                    className={
                      h.level === 1
                        ? 'font-semibold text-ink'
                        : h.level === 2
                          ? 'pl-3 text-ink-secondary'
                          : 'pl-6 text-ink-muted'
                    }
                  >
                    <button
                      type="button"
                      onClick={() => jumpToStage('explain')}
                      className="text-left hover:text-primary transition duration-150"
                    >
                      {h.text}
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          )}

          <section className="bg-surface border border-borderline rounded-lg p-4 space-y-2.5">
            <h3 className="font-heading text-[14px] font-bold text-primary">
              Chuyển nhanh bước 5E
            </h3>
            <div className="space-y-1.5">
              {FIVE_E_STAGES.map((st) => (
                <button
                  type="button"
                  key={st.id}
                  onClick={() => jumpToStage(st.id)}
                  className={`w-full text-left px-3 py-2 rounded-lg text-[12.5px] font-medium transition duration-150 ${
                    activeStage === st.id
                      ? 'bg-accent-soft text-accent font-semibold'
                      : 'text-ink-secondary hover:bg-subtle hover:text-ink'
                  }`}
                >
                  {st.label}
                </button>
              ))}
            </div>
          </section>
        </aside>
      </div>
      <StudyCompanionDrawer
        contextType="LESSON"
        contextId={lesson.lesson_id}
        contextTitle={lesson.title}
      />
    </AppShell>
  );
}
