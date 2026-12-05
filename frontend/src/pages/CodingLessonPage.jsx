import React, { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Award,
  CheckCircle2,
  Clock,
  Code2,
  HelpCircle,
  Lightbulb,
  Loader2,
  RefreshCw,
  Send,
  XCircle,
} from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import CodeStepperPanel from '../components/Coding/CodeStepperPanel';
import CodingDiagramSvg from '../components/Coding/CodingDiagramSvg';
import HtmlCssSandbox from '../components/Coding/HtmlCssSandbox';
import MathMarkdown from '../components/UI/MathMarkdown';
import { LessonWorkspaceSkeleton } from '../components/UI/Skeleton';
import StemMascot from '../components/UI/StemMascot';
import { useToast } from '../components/UI/Toast';
import { triggerCelebration } from '../constants/stemConstants';
import api from '../services/api';

const EXERCISE_TYPE_LABELS = {
  PREDICT_OUTPUT: { label: 'Dự đoán kết quả', placeholder: 'Nhập chính xác kết quả màn hình in ra...' },
  FILL_CODE: { label: 'Điền khuyết lệnh', placeholder: 'Nhập phần code cần điền vào chỗ trống ___' },
  FIX_BUG: { label: 'Tìm & sửa lỗi Bug', placeholder: 'Viết lại dòng lệnh đúng...' },
  HTML_CSS_LIVE: { label: 'Thực hành HTML & CSS trực tiếp', placeholder: '' },
};

export default function CodingLessonPage() {
  const { slug } = useParams();
  const toast = useToast();

  const [lesson, setLesson] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [activeExIdx, setActiveExIdx] = useState(0);
  const [answersByEx, setAnswersByEx] = useState({});
  const [resultsByEx, setResultsByEx] = useState({});
  const [showHintByEx, setShowHintByEx] = useState({});
  const [checkingExId, setCheckingExId] = useState(null);
  const [completing, setCompleting] = useState(false);

  const loadLesson = useCallback(async () => {
    setLoading(true);
    setError('');
    setActiveExIdx(0);
    setAnswersByEx({});
    setResultsByEx({});
    setShowHintByEx({});
    try {
      const { data } = await api.get(`/coding/lessons/${slug}`);
      setLesson(data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không tải được bài học lập trình.');
    } finally {
      setLoading(false);
    }
  }, [slug]);

  useEffect(() => {
    loadLesson();
  }, [loadLesson]);

  const exercises = lesson?.exercises || [];
  const activeEx = exercises[activeExIdx] || null;
  const activeResult = activeEx ? resultsByEx[activeEx.exercise_id] : null;
  const activeAnswer = activeEx ? answersByEx[activeEx.exercise_id] || '' : '';
  const showHint = activeEx ? Boolean(showHintByEx[activeEx.exercise_id]) : false;

  const handleCheckExercise = async (payloadOverride = null) => {
    if (!activeEx) return;
    const eid = activeEx.exercise_id;
    setCheckingExId(eid);
    try {
      const payload = payloadOverride || { answer: activeAnswer };
      const { data } = await api.post(`/coding/exercises/${eid}/check`, payload);
      setResultsByEx((prev) => ({ ...prev, [eid]: data }));
      if (data.is_correct) {
        triggerCelebration();
        setLesson((prev) =>
          prev
            ? {
                ...prev,
                solved_exercise_ids: data.solved_exercise_ids,
                exercises: prev.exercises.map((item) =>
                  item.exercise_id === eid ? { ...item, is_solved: true } : item
                ),
              }
            : prev
        );
        if (data.xp_earned > 0) {
          toast.success(`Chính xác! Bạn nhận được +${data.xp_earned} XP.`);
        } else {
          toast.success('Chính xác!');
        }
      }
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Lỗi khi kiểm tra bài tập.');
    } finally {
      setCheckingExId(null);
    }
  };

  const handleCompleteLesson = async () => {
    if (!lesson || completing) return;
    setCompleting(true);
    try {
      const { data } = await api.post(`/coding/lessons/${lesson.slug}/complete`);
      setLesson((prev) => (prev ? { ...prev, is_completed: true } : prev));
      triggerCelebration();
      if (data.xp_earned > 0) {
        toast.success(`Đã hoàn thành bài học! Bạn nhận được +${data.xp_earned} XP.`);
      } else {
        toast.info('Bài học này đã được ghi nhận hoàn thành.');
      }
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Không thể đánh dấu hoàn thành.');
    } finally {
      setCompleting(false);
    }
  };

  const exMeta = activeEx ? EXERCISE_TYPE_LABELS[activeEx.exercise_type] || EXERCISE_TYPE_LABELS.FILL_CODE : null;

  return (
    <AppShell title={lesson ? `${lesson.track_name} • ${lesson.title}` : 'Bài học Lập trình'}>
      {error && (
        <div className="mb-5 p-4 rounded-[10px] bg-danger-soft border border-red-300 dark:border-red-800 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-[13px] font-medium text-danger">
            <AlertCircle size={17} strokeWidth={1.75} />
            <span>{error}</span>
          </div>
          <button
            type="button"
            onClick={loadLesson}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-surface border border-borderline text-[12px] font-semibold text-ink hover:bg-subtle"
          >
            <RefreshCw size={14} strokeWidth={1.75} /> Thử lại
          </button>
        </div>
      )}

      {loading || !lesson ? (
        <LessonWorkspaceSkeleton />
      ) : (
        <div className="space-y-5">
          {/* Thanh định vị bài học + nút Đánh dấu hoàn thành */}
          <section className="card-paper p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
            <div className="space-y-2 min-w-0">
              <div className="flex flex-wrap items-center gap-2 text-[12px]">
                <Link
                  to={`/coding?track=${lesson.track_slug}`}
                  className="inline-flex items-center gap-1 font-semibold text-primary hover:underline"
                >
                  <ArrowLeft size={14} strokeWidth={1.75} />
                  <span>Lộ trình {lesson.track_name}</span>
                </Link>
                <span className="text-ink-muted">•</span>
                <span
                  className="px-2 py-0.5 rounded-full text-white text-[11px] font-bold"
                  style={{ backgroundColor: lesson.track_color }}
                >
                  {lesson.track_name}
                </span>
                <span className="px-2 py-0.5 rounded-full bg-subtle border border-borderline text-ink-secondary font-semibold">
                  {lesson.level_label} • {lesson.stage_label}
                </span>
                <span className="inline-flex items-center gap-1 text-ink-muted tabular-nums">
                  <Clock size={13} strokeWidth={1.75} />
                  <span>{lesson.duration_min} phút</span>
                </span>
              </div>

              <h2 className="font-heading text-[21px] md:text-[23px] font-extrabold text-ink leading-snug">
                Chặng {lesson.order_index}: {lesson.title}
              </h2>
              <p className="text-[13.5px] text-ink-secondary leading-relaxed">{lesson.summary}</p>
            </div>

            <div className="shrink-0 flex items-center gap-2">
              <button
                type="button"
                disabled={completing}
                onClick={handleCompleteLesson}
                className={`inline-flex items-center gap-2 px-4 py-2.5 rounded-[10px] text-[13px] font-semibold transition duration-150 ${
                  lesson.is_completed
                    ? 'bg-success-soft border border-emerald-400 text-success'
                    : 'bg-primary-solid hover:bg-primary-solidhover text-white'
                }`}
              >
                {completing ? (
                  <Loader2 size={15} className="animate-spin" />
                ) : (
                  <CheckCircle2 size={15.5} strokeWidth={2} />
                )}
                <span>{lesson.is_completed ? 'Đã hoàn thành bài học' : 'Đánh dấu hoàn thành (+25 XP)'}</span>
              </button>
            </div>
          </section>

          {/* Bố cục 2 cột rộng thoáng: Trái (7/12 Lý thuyết + Sơ đồ + Stepper + Tại sao) | Phải (5/12 Thực hành) */}
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
            {/* CỘT TRÁI */}
            <div className="xl:col-span-7 space-y-5">
              {/* 1. Sơ đồ Hình ảnh Minh họa SVG */}
              <CodingDiagramSvg diagramType={lesson.diagram_type} accentColor={lesson.track_color} />

              {/* 2. Lý thuyết cốt lõi */}
              <section className="card-paper p-5 md:p-6 space-y-3">
                <h3 className="font-heading text-[16px] font-bold text-ink">Kiến thức trọng tâm</h3>
                <div className="academic-prose text-[14px] leading-relaxed">
                  <MathMarkdown content={lesson.theory_md} />
                </div>
              </section>

              {/* 3. Trình chạy từng bước CodeStepper */}
              <CodeStepperPanel
                code={lesson.example_code}
                traceSteps={lesson.trace_steps || []}
                trackName={lesson.track_name}
              />

              {/* 4. Khối Giải thích Cốt lõi bắt buộc: Tại sao viết như vậy / Tại sao ra kết quả này / Lỗi hay mắc */}
              <section className="card-paper p-5 md:p-6 space-y-4">
                <div className="flex items-center gap-2">
                  <Lightbulb size={17} strokeWidth={1.75} className="text-ai" />
                  <h3 className="font-heading text-[16px] font-bold text-ink">
                    Hiểu sâu bản chất: Tại sao viết &amp; chạy như vậy?
                  </h3>
                </div>

                <div className="space-y-3">
                  <div className="p-4 rounded-[10px] bg-primary-soft/50 border border-primary/25 space-y-1">
                    <p className="font-heading text-[13.5px] font-bold text-primary">
                      1. Tại sao phải viết như vậy?
                    </p>
                    <p className="text-[13.5px] text-ink leading-relaxed">{lesson.why_written}</p>
                  </div>

                  <div className="p-4 rounded-[10px] bg-success-soft/60 border border-emerald-300 dark:border-emerald-700/50 space-y-1">
                    <p className="font-heading text-[13.5px] font-bold text-success">
                      2. Tại sao chạy ra kết quả như thế?
                    </p>
                    <p className="text-[13.5px] text-ink leading-relaxed">{lesson.why_output}</p>
                  </div>

                  <div className="p-4 rounded-[10px] bg-accent-soft/60 border border-orange-300 dark:border-orange-700/50 space-y-1">
                    <p className="inline-flex items-center gap-1.5 font-heading text-[13.5px] font-bold text-accent">
                      <AlertTriangle size={14.5} strokeWidth={1.75} />
                      <span>3. Lỗi người mới hay mắc &amp; cách sửa</span>
                    </p>
                    <p className="text-[13.5px] text-ink leading-relaxed">{lesson.common_pitfall}</p>
                  </div>
                </div>
              </section>

              {/* Điều hướng bài trước / bài kế tiếp */}
              <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                {lesson.prev_lesson ? (
                  <Link
                    to={`/coding/lessons/${lesson.prev_lesson.slug}`}
                    className="btn-tactile-secondary px-4 py-2 text-[13px]"
                  >
                    <ArrowLeft size={14.5} strokeWidth={2.1} />
                    <span>Bài trước: Chặng {lesson.prev_lesson.order_index}</span>
                  </Link>
                ) : (
                  <span />
                )}

                {lesson.next_lesson && (
                  <Link
                    to={`/coding/lessons/${lesson.next_lesson.slug}`}
                    className="btn-tactile-primary px-4 py-2 text-[13px]"
                  >
                    <span>Chặng {lesson.next_lesson.order_index}: {lesson.next_lesson.title}</span>
                    <ArrowRight size={14.5} strokeWidth={2.1} />
                  </Link>
                )}
              </div>
            </div>

            {/* CỘT PHẢI: KHU VỰC BÀI TẬP THỰC HÀNH & PHẢN HỒI SÂU */}
            <aside className="xl:col-span-5 xl:sticky xl:top-[72px] space-y-4">
              <section className="card-paper overflow-hidden">
                <div className="px-4 py-3 bg-subtle border-b border-borderline space-y-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-1.5 font-heading text-[14.5px] font-bold text-ink">
                      <Code2 size={16} strokeWidth={1.75} className="text-primary" />
                      <span>Bài tập Thực hành</span>
                    </span>
                    <span className="text-[12px] font-mono font-semibold text-ink-muted tabular-nums">
                      {lesson.solved_exercise_ids?.length || 0}/{exercises.length} đạt
                    </span>
                  </div>

                  {/* Tab chuyển Bài tập 1 | 2 | 3 */}
                  <div className="flex flex-wrap gap-1.5">
                    {exercises.map((ex, idx) => {
                      const active = idx === activeExIdx;
                      return (
                        <button
                          key={ex.exercise_id}
                          type="button"
                          onClick={() => setActiveExIdx(idx)}
                          className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[12px] font-semibold border transition duration-150 ${
                            active
                              ? 'bg-primary-solid text-white border-primary-solid'
                              : ex.is_solved
                                ? 'bg-success-soft text-success border-emerald-300 dark:border-emerald-700/60'
                                : 'bg-surface text-ink-secondary border-borderline hover:text-ink'
                          }`}
                        >
                          {ex.is_solved && <CheckCircle2 size={13} strokeWidth={2} />}
                          <span>Bài tập {idx + 1}</span>
                        </button>
                      );
                    })}
                  </div>
                </div>

                {activeEx && (
                  <div className="p-4 md:p-5 space-y-4">
                    <div className="flex items-center justify-between gap-2">
                      <span className="px-2.5 py-0.5 rounded-full bg-primary-soft text-primary text-[11.5px] font-bold">
                        {exMeta?.label}
                      </span>
                      <span className="text-[11.5px] font-mono font-semibold text-accent tabular-nums">
                        +15 XP khi đạt
                      </span>
                    </div>

                    <div className="text-[13.5px] text-ink leading-relaxed">
                      <MathMarkdown content={activeEx.prompt_md} />
                    </div>

                    {activeEx.exercise_type === 'HTML_CSS_LIVE' ? (
                      <HtmlCssSandbox
                        lessonStarterHtml={lesson.starter_html}
                        lessonStarterCss={lesson.starter_css}
                        exercise={activeEx}
                        checking={checkingExId === activeEx.exercise_id}
                        onSubmitCheck={(payload) => handleCheckExercise(payload)}
                      />
                    ) : (
                      <div className="space-y-3">
                        {/* Đoạn code đề bài */}
                        {activeEx.starter_code && (
                          <pre className="p-3.5 rounded-[10px] bg-canvas border border-borderline font-mono text-[12.5px] leading-relaxed text-ink overflow-x-auto m-0">
                            <code>{activeEx.starter_code}</code>
                          </pre>
                        )}

                        <div className="space-y-1.5">
                          <div className="flex items-center justify-between gap-2">
                            <label
                              htmlFor="coding-answer-input"
                              className="text-[12px] font-semibold text-ink-secondary"
                            >
                              Câu trả lời của bạn
                            </label>
                            {activeEx.hint_text && (
                              <button
                                type="button"
                                onClick={() =>
                                  setShowHintByEx((prev) => ({
                                    ...prev,
                                    [activeEx.exercise_id]: !prev[activeEx.exercise_id],
                                  }))
                                }
                                className="inline-flex items-center gap-1 text-[12px] font-semibold text-primary hover:underline"
                              >
                                <HelpCircle size={13.5} strokeWidth={1.75} />
                                <span>{showHint ? 'Ẩn gợi ý' : 'Xem gợi ý từng bước'}</span>
                              </button>
                            )}
                          </div>

                          {showHint && activeEx.hint_text && (
                            <div className="p-3 rounded-[10px] bg-ai-soft border border-amber-300 dark:border-amber-700/60 text-[12.5px] text-ink">
                              <span className="font-semibold text-ai">Gợi ý: </span>
                              {activeEx.hint_text}
                            </div>
                          )}

                          <input
                            id="coding-answer-input"
                            type="text"
                            spellCheck={false}
                            value={activeAnswer}
                            onChange={(e) =>
                              setAnswersByEx((prev) => ({
                                ...prev,
                                [activeEx.exercise_id]: e.target.value,
                              }))
                            }
                            onKeyDown={(e) => {
                              if (e.key === 'Enter' && !checkingExId) {
                                e.preventDefault();
                                handleCheckExercise();
                              }
                            }}
                            placeholder={exMeta?.placeholder}
                            className="w-full px-3.5 py-2.5 rounded-[10px] border border-borderline bg-surface font-mono text-[13px] text-ink"
                          />
                        </div>

                        <button
                          type="button"
                          disabled={checkingExId === activeEx.exercise_id}
                          onClick={() => handleCheckExercise()}
                          className="btn-tactile-primary w-full py-2.5 text-[13.5px]"
                        >
                          {checkingExId === activeEx.exercise_id ? (
                            <Loader2 size={15} strokeWidth={2} className="animate-spin" />
                          ) : (
                            <Send size={15} strokeWidth={2.1} />
                          )}
                          <span>
                            {checkingExId === activeEx.exercise_id ? 'Đang chấm...' : 'Kiểm tra kết quả'}
                          </span>
                        </button>
                      </div>
                    )}

                    {/* Phản hồi chi tiết sau khi chấm: Đúng/Sai + Gấu trúc Pando + Tại sao làm vậy */}
                    {activeResult && (
                      <div
                        className={`p-4 rounded-[14px] border-2 space-y-3 ${
                          activeResult.is_correct
                            ? 'bg-success-soft/70 border-emerald-400 dark:border-emerald-700/70'
                            : 'bg-danger-soft/70 border-red-300 dark:border-red-800'
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <div className="flex items-center gap-2.5">
                            <StemMascot
                              size="sm"
                              mood={activeResult.is_correct ? 'cheer' : 'encourage'}
                              className="shrink-0"
                            />
                            {activeResult.is_correct ? (
                              <CheckCircle2 size={18} strokeWidth={2.2} className="text-success shrink-0" />
                            ) : (
                              <XCircle size={18} strokeWidth={2.2} className="text-danger shrink-0" />
                            )}
                            <p
                              className={`font-heading text-[14.5px] font-extrabold ${
                                activeResult.is_correct ? 'text-success' : 'text-danger'
                              }`}
                            >
                              {activeResult.is_correct ? 'Chính xác!' : 'Chưa chính xác'}
                            </p>
                          </div>

                          {activeResult.xp_earned > 0 && (
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-accent-soft text-accent text-[11.5px] font-bold tabular-nums">
                              <Award size={12.5} />
                              +{activeResult.xp_earned} XP
                            </span>
                          )}
                        </div>

                        <p className="text-[13px] text-ink leading-relaxed">{activeResult.feedback}</p>

                        {/* Danh sách kiểm tra từng tiêu chí */}
                        {activeResult.matched_checks?.length > 0 && (
                          <ul className="space-y-1 text-[12px]">
                            {activeResult.matched_checks.map((chk, i) => (
                              <li key={i} className="flex items-center gap-1.5">
                                {chk.passed ? (
                                  <CheckCircle2 size={13.5} className="text-success shrink-0" />
                                ) : (
                                  <XCircle size={13.5} className="text-danger shrink-0" />
                                )}
                                <span className="text-ink">{chk.label}</span>
                              </li>
                            ))}
                          </ul>
                        )}

                        {/* Đáp án chuẩn đối chiếu */}
                        <div className="p-2.5 rounded-lg bg-surface border border-borderline space-y-1">
                          <p className="text-[11px] font-bold uppercase tracking-wide text-ink-muted">
                            Đáp án chuẩn tham khảo
                          </p>
                          <pre className="font-mono text-[12px] text-ink whitespace-pre-wrap m-0">
                            {activeResult.solution_code}
                          </pre>
                        </div>

                        {/* Giải thích bản chất bắt buộc */}
                        <div className="space-y-2 pt-1 border-t border-bordersubtle text-[12.5px] leading-relaxed">
                          <p className="text-ink">
                            <b className="text-primary">Tại sao phải làm như vậy? </b>
                            {activeResult.why_solution}
                          </p>
                          <p className="text-ink">
                            <b className="text-success">Tại sao chạy ra kết quả này? </b>
                            {activeResult.why_result}
                          </p>
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </section>
            </aside>
          </div>
        </div>
      )}
    </AppShell>
  );
}
