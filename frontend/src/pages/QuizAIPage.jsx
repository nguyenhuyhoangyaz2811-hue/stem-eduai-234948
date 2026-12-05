import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useParams } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Brain,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  Play,
  Send,
  Sparkles,
  Star,
  Tag,
  XCircle,
} from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import QuestionNavigator, { isQuestionAnswered } from '../components/Quiz/QuestionNavigator';
import QuestionRenderer from '../components/Quiz/QuestionRenderer';
import MathMarkdown from '../components/UI/MathMarkdown';
import Modal from '../components/UI/Modal';
import { CardSkeleton } from '../components/UI/Skeleton';
import StemMascot from '../components/UI/StemMascot';
import { useToast } from '../components/UI/Toast';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';
import {
  ASSESSMENT_TYPE_META,
  BLOOM_META,
  COMPETENCY_META,
  ERROR_CATEGORY_META,
  EXAM_PART_META,
  EXAM_TIME_WARNING_RATIO,
  QUESTION_TYPES,
  SUBJECT_META,
  THCS_MAX_GRADE,
  getEducationLevel,
  triggerCelebration,
} from '../constants/stemConstants';

export default function QuizAIPage() {
  const { id: routeQuizId } = useParams();
  const { user } = useAuth();
  const { showToast } = useToast();
  const studentGrade = user?.role === 'STUDENT' && user?.grade_level ? Number(user.grade_level) : null;
  const studentEduLevel = studentGrade ? getEducationLevel(studentGrade) : null;
  const submittingRef = useRef(false);

  const [quizzes, setQuizzes] = useState([]);
  const [myRecs, setMyRecs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [examFilter, setExamFilter] = useState('ALL');

  const [selectedQuiz, setSelectedQuiz] = useState(null);
  const [sessionMode, setSessionMode] = useState('EXAM'); // 'PRACTICE' | 'EXAM'
  const [questions, setQuestions] = useState([]);
  const [activeIndex, setActiveIndex] = useState(0);
  const [answers, setAnswers] = useState({});
  const [flaggedIds, setFlaggedIds] = useState(new Set());
  const [practiceFeedbacks, setPracticeFeedbacks] = useState({});
  const [checkingQId, setCheckingQId] = useState(null);

  const [secondsLeft, setSecondsLeft] = useState(0);
  const [isTaking, setIsTaking] = useState(false);
  const [confirmSubmitOpen, setConfirmSubmitOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);

  // Thẻ siêu nhận thức nguyên nhân sai theo từng câu sau khi nộp bài
  const [reflections, setReflections] = useState({});
  const [addedToSm2, setAddedToSm2] = useState(new Set());

  const loadInitial = useCallback(async () => {
    setLoading(true);
    try {
      const [qRes, rRes] = await Promise.all([
        api.get('/quizzes', { params: { only_active: true } }),
        api.get('/ai/recommendations/me'),
      ]);
      setQuizzes(qRes.data);
      setMyRecs(rRes.data);
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không tải được danh sách đề kiểm tra.', 'error');
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadInitial();
  }, [loadInitial]);

  const startSession = async (quiz, mode) => {
    setResult(null);
    setReflections({});
    setAddedToSm2(new Set());
    setPracticeFeedbacks({});
    setFlaggedIds(new Set());
    setActiveIndex(0);
    submittingRef.current = false;

    try {
      const { data } = await api.get(`/quizzes/${quiz.quiz_id}/take`);
      if (!data || data.length === 0) {
        showToast('Đề kiểm tra này hiện chưa có câu hỏi nào.', 'info');
        return;
      }
      if (mode === 'EXAM') {
        const savedDraft = localStorage.getItem(`quiz_draft_${quiz.quiz_id}`);
        setAnswers(savedDraft ? JSON.parse(savedDraft) : {});
        setSecondsLeft(quiz.time_limit_min * 60);
      } else {
        setAnswers({});
        setSecondsLeft(0);
      }
      setSelectedQuiz(quiz);
      setSessionMode(mode);
      setQuestions(data);
      setIsTaking(true);
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không mở được đề kiểm tra.', 'error');
    }
  };

  const updateAnswer = useCallback(
    (qid, val) => {
      setAnswers((prev) => {
        const next = { ...prev, [String(qid)]: val };
        if (selectedQuiz && sessionMode === 'EXAM') {
          localStorage.setItem(`quiz_draft_${selectedQuiz.quiz_id}`, JSON.stringify(next));
        }
        return next;
      });
    },
    [selectedQuiz, sessionMode]
  );

  const toggleFlag = useCallback((qid) => {
    setFlaggedIds((prev) => {
      const next = new Set(prev);
      if (next.has(qid)) next.delete(qid);
      else next.add(qid);
      return next;
    });
  }, []);

  const executeSubmitExam = useCallback(async () => {
    if (!selectedQuiz || submittingRef.current) return;
    submittingRef.current = true;
    setSubmitting(true);
    setConfirmSubmitOpen(false);

    const totalSec = selectedQuiz.time_limit_min * 60;
    const spent = Math.max(1, totalSec - secondsLeft);

    try {
      const { data } = await api.post('/quizzes/submit', {
        quiz_id: selectedQuiz.quiz_id,
        answers,
        time_spent_sec: spent,
      });
      localStorage.removeItem(`quiz_draft_${selectedQuiz.quiz_id}`);
      setIsTaking(false);
      setResult(data);
      setReflections({});
      setAddedToSm2(new Set());
      if (Number(data.score) >= 8.0) {
        triggerCelebration();
      }
      showToast(
        `Đã chấm điểm: ${data.score}/10 (${data.correct_count}/${data.total_questions} câu đúng).`
      );
      const rRes = await api.get('/ai/recommendations/me');
      setMyRecs(rRes.data);
    } catch (err) {
      submittingRef.current = false;
      showToast(err.response?.data?.detail || 'Lỗi khi nộp bài kiểm tra.', 'error');
    } finally {
      setSubmitting(false);
    }
  }, [selectedQuiz, secondsLeft, answers, showToast]);

  // Đồng hồ đếm ngược chế độ EXAM (chặn tuyệt đối double-submit khi về 0)
  useEffect(() => {
    if (!isTaking || sessionMode !== 'EXAM') return undefined;
    if (secondsLeft <= 0) {
      executeSubmitExam();
      return undefined;
    }
    const timer = window.setInterval(() => {
      setSecondsLeft((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [isTaking, sessionMode, secondsLeft, executeSubmitExam]);

  // Phím tắt bàn phím khi làm bài (1-4 chọn A-D, ArrowLeft/Right chuyển câu, F cắm cờ)
  useEffect(() => {
    if (!isTaking || questions.length === 0) return undefined;
    const handleKey = (e) => {
      const tag = document.activeElement?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
      if (confirmSubmitOpen) return;

      const currentQ = questions[activeIndex];
      if (!currentQ) return;

      if (e.key === 'ArrowRight') {
        e.preventDefault();
        setActiveIndex((prev) => Math.min(questions.length - 1, prev + 1));
      } else if (e.key === 'ArrowLeft') {
        e.preventDefault();
        setActiveIndex((prev) => Math.max(0, prev - 1));
      } else if (e.key.toLowerCase() === 'f') {
        e.preventDefault();
        toggleFlag(currentQ.question_id);
      } else if (
        (currentQ.question_type || 'MCQ') === 'MCQ' &&
        ['1', '2', '3', '4'].includes(e.key)
      ) {
        const opt = ['A', 'B', 'C', 'D'][Number(e.key) - 1];
        updateAnswer(currentQ.question_id, opt);
      }
    };
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [isTaking, questions, activeIndex, confirmSubmitOpen, toggleFlag, updateAnswer]);

  const handlePracticeCheck = async (questionId) => {
    if (!selectedQuiz) return;
    setCheckingQId(questionId);
    try {
      const { data } = await api.post(`/quizzes/${selectedQuiz.quiz_id}/practice-check`, {
        question_id: questionId,
        answer: answers[String(questionId)],
      });
      setPracticeFeedbacks((prev) => ({ ...prev, [String(questionId)]: data }));
      if (data?.is_correct) {
        triggerCelebration();
      }
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không kiểm tra được câu hỏi.', 'error');
    } finally {
      setCheckingQId(null);
    }
  };

  const handleTagError = async (questionId, categoryCode) => {
    if (!result?.submission_id) return;
    try {
      await api.post('/student/reflections', {
        submission_id: result.submission_id,
        question_id: questionId,
        error_category: categoryCode,
      });
      setReflections((prev) => ({ ...prev, [questionId]: categoryCode }));
      showToast(
        `Đã gắn nhãn nguyên nhân: ${ERROR_CATEGORY_META[categoryCode]?.shortLabel || categoryCode}.`
      );
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không lưu được thẻ nguyên nhân lỗi.', 'error');
    }
  };

  const handleSendToSm2 = async (questionId) => {
    try {
      await api.post('/student/review-cards', {
        source_type: 'MISTAKE',
        source_question_id: questionId,
      });
      setAddedToSm2((prev) => new Set(prev).add(questionId));
      showToast('Đã đưa câu làm sai vào hàng đợi Ôn tập Ngắt quãng SM-2.');
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể đưa câu sai vào SM-2.', 'error');
    }
  };

  const rateRec = async (recId, stars) => {
    try {
      await api.patch(`/ai/recommendations/${recId}/rate`, { user_rating: stars });
      if (result?.ai_recommendation?.rec_id === recId) {
        setResult({
          ...result,
          ai_recommendation: { ...result.ai_recommendation, user_rating: stars },
        });
      }
      const rRes = await api.get('/ai/recommendations/me');
      setMyRecs(rRes.data);
      showToast(`Đã ghi nhận đánh giá ${stars}/5 cho gợi ý AI.`);
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể lưu đánh giá.', 'error');
    }
  };

  const toggleCompleteRec = async (recId) => {
    try {
      const { data } = await api.patch(`/ai/recommendations/${recId}/complete`);
      if (result?.ai_recommendation?.rec_id === recId) {
        setResult({
          ...result,
          ai_recommendation: { ...result.ai_recommendation, is_completed: data.is_completed },
        });
      }
      const rRes = await api.get('/ai/recommendations/me');
      setMyRecs(rRes.data);
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không cập nhật được lộ trình.', 'error');
    }
  };

  const fmtTime = (sec) =>
    `${String(Math.floor(sec / 60)).padStart(2, '0')}:${String(sec % 60).padStart(2, '0')}`;

  const totalExamSec = (selectedQuiz?.time_limit_min || 15) * 60;
  const isTimeWarning =
    sessionMode === 'EXAM' && secondsLeft > 0 && secondsLeft / totalExamSec <= EXAM_TIME_WARNING_RATIO;

  const answeredCount = questions.filter((q) =>
    isQuestionAnswered(q, answers[String(q.question_id)])
  ).length;
  const unansweredCount = questions.length - answeredCount;
  const currentQuestion = questions[activeIndex];

  const visibleQuizzes = quizzes
    .filter((q) => {
      if (examFilter === 'MY_GRADE' && studentEduLevel) {
        const g = Number(q.grade_level || 10);
        return studentEduLevel === 'THCS' ? g <= THCS_MAX_GRADE : g > THCS_MAX_GRADE;
      }
      if (examFilter === 'STD2025') {
        return (q.question_types || []).includes('TRUE_FALSE_GROUP');
      }
      if (examFilter === 'GK' || examFilter === 'CK' || examFilter === 'TX') {
        return (q.assessment_type || 'TX') === examFilter;
      }
      return true;
    })
    .sort((a, b) => {
      if (!studentGrade) return 0;
      return (
        Math.abs(Number(a.grade_level || 10) - studentGrade) -
        Math.abs(Number(b.grade_level || 10) - studentGrade)
      );
    });

  return (
    <AppShell
      title="Kiểm tra Chuẩn Cấu trúc 3 Phần 2025 & Luyện tập Socratic"
      subtitle="Hỗ trợ đầy đủ 3 Phần (Trắc nghiệm A/B/C/D · Đúng/Sai chùm 4 ý lũy tiến 0,1–0,25–0,5–1,0 · Trả lời ngắn) và 4 mức Biết – Hiểu – Vận dụng – Vận dụng cao"
    >
      {/* Danh sách các bộ đề khi chưa vào phòng làm bài */}
      {!isTaking && (
        <section className="mb-6 space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            {[
              { code: 'ALL', label: `Tất cả đề (${quizzes.length})` },
              ...(studentGrade
                ? [{ code: 'MY_GRADE', label: `Phù hợp Lớp ${studentGrade} (${studentEduLevel})` }]
                : []),
              {
                code: 'STD2025',
                label: `Chuẩn 3 Phần 2025 (${quizzes.filter((q) => (q.question_types || []).includes('TRUE_FALSE_GROUP')).length})`,
              },
              { code: 'GK', label: 'Giữa kỳ (×2)' },
              { code: 'CK', label: 'Cuối kỳ (×3)' },
              { code: 'TX', label: 'Thường xuyên (×1)' },
            ].map((pill) => {
              const active = examFilter === pill.code;
              return (
                <button
                  key={pill.code}
                  type="button"
                  onClick={() => setExamFilter(pill.code)}
                  className={`px-3 py-1.5 rounded-[10px] border text-[12px] font-semibold transition duration-150 ${
                    active
                      ? 'bg-primary-solid text-white border-primary-solid'
                      : 'bg-surface text-ink-secondary border-borderline hover:bg-subtle hover:text-ink'
                  }`}
                >
                  {pill.label}
                </button>
              );
            })}
          </div>

          {loading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
              <CardSkeleton lines={4} />
              <CardSkeleton lines={4} />
              <CardSkeleton lines={4} />
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
              {visibleQuizzes.map((q) => {
                const subMeta = SUBJECT_META[q.subject_code] || SUBJECT_META.SCI;
                const assessMeta = ASSESSMENT_TYPE_META[q.assessment_type] || ASSESSMENT_TYPE_META.TX;
                const has2025TfGroup = (q.question_types || []).includes('TRUE_FALSE_GROUP');
                const isHighlighted = routeQuizId && String(q.quiz_id) === String(routeQuizId);
                return (
                  <div
                    key={q.quiz_id}
                    className={`card-paper card-interactive p-4 flex flex-col justify-between gap-4 ${
                      isHighlighted ? 'border-accent ring-1 ring-accent' : ''
                    }`}
                  >
                    <div className="space-y-2">
                      <div className="flex flex-wrap items-center justify-between gap-1.5">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span
                            className={`text-[11px] font-semibold px-2 py-0.5 rounded-full border ${subMeta.badgeClass}`}
                          >
                            Khối {q.grade_level} · HK {q.semester === 2 ? 'II' : 'I'}
                          </span>
                          <span
                            className={`text-[10.5px] font-semibold px-2 py-0.5 rounded-full border ${assessMeta.badgeClass}`}
                          >
                            {assessMeta.shortLabel}
                          </span>
                        </div>
                        <span className="text-[11.5px] text-ink-muted tabular-nums">
                          Đạt ≥ {q.pass_score}/10
                        </span>
                      </div>

                      {has2025TfGroup && (
                        <span className="inline-block text-[10.5px] font-bold px-2 py-0.5 rounded bg-primary-soft text-primary border border-blue-200 dark:border-blue-800">
                          Cấu trúc 3 Phần 2025 (có Đúng/Sai 4 ý)
                        </span>
                      )}

                      <h2 className="font-heading text-[15px] font-bold text-ink leading-snug">
                        {q.title}
                      </h2>

                      <p className="text-[12px] text-ink-muted tabular-nums">
                        {q.question_count} câu hỏi • Thời gian thi: {q.time_limit_min} phút
                      </p>

                      {q.question_types?.length > 0 && (
                        <div className="flex flex-wrap gap-1 pt-0.5">
                          {q.question_types.map((t) => (
                            <span
                              key={t}
                              className="text-[10.5px] px-2 py-0.5 rounded bg-subtle border border-borderline text-ink-secondary font-medium"
                            >
                              {QUESTION_TYPES[t]?.shortLabel || t}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>

                    <div className="grid grid-cols-2 gap-2.5 pt-2.5 border-t border-bordersubtle">
                      <button
                        type="button"
                        onClick={() => startSession(q, 'PRACTICE')}
                        className="btn-tactile-secondary px-3 py-2 text-[12px]"
                      >
                        <Play size={14} strokeWidth={2.1} className="text-primary" />
                        <span>Luyện Socratic</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => startSession(q, 'EXAM')}
                        className="btn-tactile-primary px-3 py-2 text-[12px]"
                      >
                        <ClipboardCheck size={14} strokeWidth={2.1} />
                        <span>Thi tính giờ</span>
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>
      )}

      {/* Không gian làm bài: bố cục 9 / 3 */}
      {isTaking && selectedQuiz && currentQuestion && (
        <section className="mb-6 space-y-4">
          <div className="card-tactile p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <span
                    className={`pill-playful text-[11px] px-2.5 py-0.5 ${
                      sessionMode === 'EXAM'
                        ? 'bg-primary-soft text-primary border-primary/40'
                        : 'bg-accent-soft text-accent border-orange-300 dark:border-orange-500/40'
                    }`}
                  >
                    {sessionMode === 'EXAM'
                      ? 'Chế độ Thi tính giờ (ACID — Ẩn gợi ý)'
                      : 'Chế độ Luyện tập có Gia sư Socratic 3 tầng'}
                  </span>
                  <span className="text-[12px] font-heading font-extrabold text-ink-muted tabular-nums">
                    Câu {activeIndex + 1} / {questions.length}
                  </span>
                </div>
                <h2 className="font-heading text-[16.5px] font-extrabold text-ink mt-1">
                  {selectedQuiz.title}
                </h2>
              </div>

              <div className="flex items-center gap-2.5">
                {sessionMode === 'EXAM' && (
                  <div
                    className={`pill-playful px-3 py-1 font-mono text-[14px] ${
                      isTimeWarning
                        ? 'bg-danger-soft border-red-400 dark:border-red-700 text-danger'
                        : 'bg-amberbrand-soft border-amber-400 dark:border-amber-600 text-ai'
                    }`}
                  >
                    <Clock size={15.5} strokeWidth={2.2} />
                    <span>{fmtTime(secondsLeft)}</span>
                  </div>
                )}

                <button
                  type="button"
                  onClick={() => {
                    if (
                      sessionMode === 'PRACTICE' ||
                      window.confirm(
                        'Thoát khỏi phòng thi? Bản nháp đáp án của bạn vẫn được giữ trên trình duyệt.'
                      )
                    ) {
                      setIsTaking(false);
                    }
                  }}
                  className="btn-tactile-secondary px-3 py-1.5 text-[12px]"
                >
                  Thoát phiên
                </button>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <div className="progress-tactile-track flex-1">
                <div
                  className="progress-tactile-fill bg-emerald-500"
                  style={{ width: `${Math.max(4, Math.round((answeredCount / Math.max(1, questions.length)) * 100))}%` }}
                />
              </div>
              <span className="text-[12px] font-heading font-extrabold text-ink-secondary tabular-nums shrink-0">
                Đã làm {answeredCount}/{questions.length}
              </span>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-9 space-y-4">
              <QuestionRenderer
                question={currentQuestion}
                index={activeIndex}
                mode={sessionMode}
                quizId={selectedQuiz.quiz_id}
                value={answers[String(currentQuestion.question_id)]}
                onChange={updateAnswer}
                flagged={flaggedIds.has(currentQuestion.question_id)}
                onToggleFlag={toggleFlag}
                practiceFeedback={practiceFeedbacks[String(currentQuestion.question_id)]}
                checkingPractice={checkingQId === currentQuestion.question_id}
                onPracticeCheck={sessionMode === 'PRACTICE' ? handlePracticeCheck : undefined}
              />

              <div className="flex items-center justify-between gap-3">
                <button
                  type="button"
                  disabled={activeIndex === 0}
                  onClick={() => setActiveIndex((prev) => Math.max(0, prev - 1))}
                  className="btn-tactile-secondary px-4 py-2 text-[13px]"
                >
                  <ArrowLeft size={15} strokeWidth={2.1} />
                  <span>Câu trước</span>
                </button>

                {activeIndex < questions.length - 1 ? (
                  <button
                    type="button"
                    onClick={() => setActiveIndex((prev) => Math.min(questions.length - 1, prev + 1))}
                    className="btn-tactile-primary px-5 py-2 text-[13px]"
                  >
                    <span>Câu tiếp theo</span>
                    <ArrowRight size={15} strokeWidth={2.1} />
                  </button>
                ) : (
                  sessionMode === 'EXAM' && (
                    <button
                      type="button"
                      onClick={() => setConfirmSubmitOpen(true)}
                      className="btn-tactile-accent px-5 py-2 text-[13px]"
                    >
                      <Send size={15} strokeWidth={2.1} />
                      <span>Kiểm tra lại & Nộp bài</span>
                    </button>
                  )
                )}
              </div>
            </div>

            <div className="lg:col-span-3">
              <QuestionNavigator
                questions={questions}
                answers={answers}
                flaggedIds={flaggedIds}
                activeIndex={activeIndex}
                onSelectIndex={setActiveIndex}
                mode={sessionMode}
                submitting={submitting}
                onRequestSubmit={() => setConfirmSubmitOpen(true)}
              />
            </div>
          </div>
        </section>
      )}

      {/* Modal xác nhận nộp bài */}
      <Modal
        open={confirmSubmitOpen}
        title="Xác nhận nộp bài kiểm tra"
        onClose={() => setConfirmSubmitOpen(false)}
      >
        <div className="space-y-4 text-[13.5px]">
          <p className="text-ink-secondary">
            Hệ thống sẽ khóa bài làm, chấm điểm trọng số và sinh nhận xét lộ trình ôn tập từ AI.
          </p>

          <div className="p-3.5 rounded-lg bg-subtle border border-borderline space-y-1.5 tabular-nums">
            <p>
              • Số câu đã trả lời: <b className="text-success">{answeredCount}</b> / {questions.length}
            </p>
            {unansweredCount > 0 && (
              <p className="flex items-center gap-1.5 text-danger font-medium">
                <AlertTriangle size={15} strokeWidth={1.75} />
                <span>Còn {unansweredCount} câu chưa trả lời (sẽ tính 0 điểm).</span>
              </p>
            )}
            {flaggedIds.size > 0 && (
              <p className="text-ai font-medium">
                • Có {flaggedIds.size} câu bạn đang cắm cờ cần xem lại.
              </p>
            )}
          </div>

          <div className="flex items-center justify-end gap-2.5 pt-2">
            <button
              type="button"
              onClick={() => setConfirmSubmitOpen(false)}
              className="btn-tactile-secondary px-4 py-2 text-[13px]"
            >
              Quay lại kiểm tra
            </button>
            <button
              type="button"
              disabled={submitting}
              onClick={executeSubmitExam}
              className="btn-tactile-primary px-5 py-2 text-[13px]"
            >
              {submitting ? 'Đang chấm...' : 'Xác nhận nộp bài'}
            </button>
          </div>
        </div>
      </Modal>

      {/* Kết quả chấm điểm chi tiết + Chẩn đoán Siêu nhận thức lỗi sai + AI Recommendation */}
      {result && (
        <section className="grid grid-cols-1 xl:grid-cols-12 gap-5 mb-6 items-start">
          <div className="xl:col-span-8 card-tactile p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b-2 border-bordersubtle">
              <div className="flex items-center gap-3">
                <StemMascot
                  size="sm"
                  mood={Number(result.score) >= 8.0 ? 'cheer' : 'encourage'}
                />
                <div>
                  <h2 className="font-heading text-[17px] font-extrabold text-primary">
                    Kết quả bài thi: {result.quiz_title}
                  </h2>
                  <p className="text-[12.5px] text-ink-muted tabular-nums">
                    Trả lời đúng {result.correct_count}/{result.total_questions} câu • Thời gian làm:{' '}
                    {result.time_spent_sec}s
                  </p>
                </div>
              </div>
              <div className="text-right tabular-nums">
                <p className="font-heading text-[24px] font-bold text-accent">
                  {result.score} / 10
                </p>
                <span
                  className={`inline-block text-[11px] font-semibold px-2.5 py-0.5 rounded-full border ${
                    result.passed
                      ? 'bg-success-soft text-success border-emerald-300 dark:border-emerald-800'
                      : 'bg-danger-soft text-danger border-red-300 dark:border-red-800'
                  }`}
                >
                  {result.passed ? 'ĐẠT YÊU CẦU' : 'CẦN ÔN TẬP THÊM'}
                </span>
              </div>
            </div>

            <div className="space-y-3">
              {result.breakdown.map((b, i) => {
                const bloomMeta = BLOOM_META[b.bloom_level] || BLOOM_META.UNDERSTAND;
                const tagged = reflections[b.question_id];
                const inSm2 = addedToSm2.has(b.question_id);
                return (
                  <div
                    key={b.question_id}
                    className={`p-3.5 rounded-[10px] border text-[13px] space-y-2 ${
                      b.is_correct
                        ? 'bg-success-soft border-emerald-300 dark:border-emerald-800'
                        : b.score_ratio > 0
                          ? 'bg-ai-soft border-amber-300 dark:border-amber-700/80'
                          : 'bg-danger-soft border-red-300 dark:border-red-800'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="font-semibold text-ink flex items-start gap-1.5">
                        {b.is_correct ? (
                          <CheckCircle2
                            size={16}
                            strokeWidth={1.75}
                            className="text-success shrink-0 mt-0.5"
                          />
                        ) : (
                          <XCircle
                            size={16}
                            strokeWidth={1.75}
                            className="text-danger shrink-0 mt-0.5"
                          />
                        )}
                        <div>
                          <span>
                            {(EXAM_PART_META[b.exam_part]?.shortTitle || 'Phần I').split(' · ')[0]} · Câu {i + 1}:{' '}
                          </span>
                          <MathMarkdown content={b.content} inline />
                        </div>
                      </div>
                      <div className="flex flex-wrap items-center gap-1.5 shrink-0">
                        <span
                          className={`text-[10.5px] font-semibold px-2 py-0.5 rounded-full border ${bloomMeta.badgeClass}`}
                        >
                          {bloomMeta.label}
                        </span>
                        <span className="text-[11px] text-ink-muted tabular-nums">
                          {QUESTION_TYPES[b.question_type]?.shortLabel || b.question_type}
                        </span>
                      </div>
                    </div>

                    {b.question_type === 'TRUE_FALSE_GROUP' && Array.isArray(b.sub_results) ? (
                      <div className="space-y-2">
                        <div className="flex flex-wrap items-center gap-2 text-[12px] font-semibold text-ink tabular-nums">
                          <span>Đúng {b.correct_sub_count ?? 0}/4 ý</span>
                          <span>•</span>
                          <span>Hệ số lũy tiến: {b.score_ratio}</span>
                          <span>•</span>
                          <span className="text-primary">
                            Trọng số đạt: {b.earned_weight ?? 0}/{b.weight}
                          </span>
                        </div>
                        <div className="divide-y divide-borderline rounded-lg border border-borderline bg-surface/95 overflow-hidden text-[12px]">
                          {b.sub_results.map((sr) => (
                            <div key={sr.key} className="px-3 py-2 space-y-0.5">
                              <div className="flex flex-wrap items-center justify-between gap-2">
                                <span className="font-semibold text-ink">
                                  Ý {sr.key}) <MathMarkdown content={sr.text} inline />
                                </span>
                                <span
                                  className={`px-2 py-0.5 rounded-full font-bold text-[11px] ${
                                    sr.is_correct
                                      ? 'bg-success-soft text-success'
                                      : 'bg-danger-soft text-danger'
                                  }`}
                                >
                                  Em chọn: {sr.chosen_label} · Chuẩn: {sr.expected_label}
                                </span>
                              </div>
                              {sr.explanation && (
                                <p className="text-ink-secondary">
                                  <MathMarkdown content={sr.explanation} inline />
                                </p>
                              )}
                            </div>
                          ))}
                        </div>
                      </div>
                    ) : (
                      <p className="text-[12.5px] text-ink-secondary">
                        Bài làm của bạn: <b>{b.chosen_display || b.chosen_option || 'Bỏ trống'}</b> •
                        Đáp án đúng:{' '}
                        <b className="text-success">{b.correct_display || b.correct_option}</b>
                      </p>
                    )}

                    <div className="text-[12.5px] text-ink-secondary pt-1 border-t border-borderline">
                      <b className="text-ink">Giải thích: </b>
                      <MathMarkdown content={b.explanation} inline />
                    </div>

                    {/* Chẩn đoán siêu nhận thức nguyên nhân sai + Đưa vào SM-2 */}
                    {!b.is_correct && (
                      <div className="pt-2 border-t border-borderline space-y-2">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="inline-flex items-center gap-1 text-[11.5px] font-semibold text-primary">
                            <Tag size={13} strokeWidth={1.75} />
                            <span>Gắn thẻ nguyên nhân sai (Siêu nhận thức):</span>
                          </span>
                          <button
                            type="button"
                            disabled={inSm2}
                            onClick={() => handleSendToSm2(b.question_id)}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-accent-solid hover:bg-accent-solidhover disabled:opacity-60 text-white text-[11px] font-semibold"
                          >
                            <Brain size={12} strokeWidth={1.75} />
                            <span>{inSm2 ? 'Đã thêm vào SM-2' : 'Đưa vào Ôn tập SM-2'}</span>
                          </button>
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          {Object.values(ERROR_CATEGORY_META).map((ec) => {
                            const selected = tagged === ec.code;
                            return (
                              <button
                                type="button"
                                key={ec.code}
                                onClick={() => handleTagError(b.question_id, ec.code)}
                                className={`px-2.5 py-1 rounded-lg text-[11.5px] font-semibold border transition duration-150 ${
                                  selected
                                    ? 'bg-primary-solid text-white border-primary-solid'
                                    : 'bg-surface text-ink-secondary border-borderline hover:bg-subtle hover:text-ink'
                                }`}
                              >
                                {ec.shortLabel}
                              </button>
                            );
                          })}
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          {/* Thẻ AI Phân loại năng lực & Chấm sao */}
          <aside className="xl:col-span-4 xl:sticky xl:top-20 bg-surface rounded-lg border border-borderline p-5 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-ai">
                <Sparkles size={17} strokeWidth={1.75} />
                <h3 className="font-heading text-[15px] font-bold text-primary">
                  Phân tích & Lộ trình AI
                </h3>
              </div>
              <span className="text-[10.5px] font-mono px-2 py-0.5 rounded bg-subtle border border-borderline text-ink-secondary">
                {result.ai_recommendation.ai_source}
              </span>
            </div>

            <div>
              <span
                className={`inline-block text-[12px] font-semibold px-2.5 py-1 rounded-full border ${
                  (COMPETENCY_META[result.ai_recommendation.competency_level] || COMPETENCY_META.AVERAGE)
                    .badgeClass
                }`}
              >
                Mức năng lực:{' '}
                {
                  (COMPETENCY_META[result.ai_recommendation.competency_level] || COMPETENCY_META.AVERAGE)
                    .label
                }
              </span>
            </div>

            <p className="text-[13px] text-ink bg-ai-soft p-3.5 rounded-lg border border-amber-300 dark:border-amber-700/80 leading-relaxed">
              {result.ai_recommendation.ai_feedback}
            </p>

            <div>
              <p className="text-[12.5px] font-semibold text-primary mb-1.5">
                Đề xuất ôn tập tiếp theo:
              </p>
              <ul className="space-y-1.5 text-[12.5px] text-ink-secondary">
                {result.ai_recommendation.recommended_items.map((item, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    <CheckCircle2 size={14} strokeWidth={1.75} className="text-accent shrink-0 mt-0.5" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="pt-3 border-t border-borderline space-y-2.5">
              <p className="text-[12px] font-medium text-ink-secondary">
                Đánh giá độ hữu ích của gợi ý (1–5 mức):
              </p>
              <div className="flex items-center gap-1.5">
                {[1, 2, 3, 4, 5].map((star) => {
                  const active = (result.ai_recommendation.user_rating || 0) >= star;
                  return (
                    <button
                      type="button"
                      key={star}
                      onClick={() => rateRec(result.ai_recommendation.rec_id, star)}
                      aria-label={`Đánh giá ${star} sao`}
                      className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-[12px] font-semibold border transition duration-150 ${
                        active
                          ? 'bg-ai-soft text-ai border-amber-300 dark:border-amber-700/80'
                          : 'bg-surface text-ink-muted border-borderline hover:bg-subtle'
                      }`}
                    >
                      <Star
                        size={13}
                        strokeWidth={1.75}
                        fill={active ? 'currentColor' : 'none'}
                      />
                      <span>{star}</span>
                    </button>
                  );
                })}
              </div>

              <button
                type="button"
                onClick={() => toggleCompleteRec(result.ai_recommendation.rec_id)}
                className="w-full inline-flex items-center justify-center gap-1.5 py-2 px-3 rounded-lg text-[12.5px] font-semibold bg-primary-solid hover:bg-primary-solidhover text-white transition duration-150"
              >
                <CheckCircle2 size={15} strokeWidth={1.75} />
                <span>
                  {result.ai_recommendation.is_completed
                    ? 'Đã hoàn thành lộ trình gợi ý'
                    : 'Đánh dấu đã hoàn thành lộ trình'}
                </span>
              </button>
            </div>
          </aside>
        </section>
      )}

      {/* Lịch sử lộ trình AI đã lưu */}
      {!isTaking && (
        <section className="bg-surface rounded-lg border border-borderline p-5">
          <h3 className="font-heading text-[15px] font-bold text-primary mb-3">
            Lịch sử đánh giá & gợi ý AI của tôi ({myRecs.length})
          </h3>
          {myRecs.length === 0 ? (
            <p className="text-[13px] text-ink-muted">
              Chưa có bản ghi đánh giá AI nào. Hãy chọn một đề ở chế độ <b>Thi tính giờ</b> để lưu kết quả đầu tiên.
            </p>
          ) : (
            <div className="space-y-2.5">
              {myRecs.map((r) => {
                const cMeta = COMPETENCY_META[r.competency_level] || COMPETENCY_META.AVERAGE;
                return (
                  <div
                    key={r.rec_id}
                    className="p-3.5 rounded-lg border border-borderline bg-subtle/50 flex flex-wrap items-center justify-between gap-3 text-[12.5px]"
                  >
                    <div className="max-w-3xl space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-semibold text-primary">[{r.topic_title}]</span>
                        <span
                          className={`px-2 py-0.5 rounded-full text-[11px] font-semibold border ${cMeta.badgeClass}`}
                        >
                          {cMeta.label}
                        </span>
                        <span className="font-mono text-[11px] text-ink-muted">{r.ai_source}</span>
                      </div>
                      <p className="text-ink-secondary">{r.ai_feedback}</p>
                    </div>

                    <div className="flex items-center gap-2.5 shrink-0">
                      <span className="inline-flex items-center gap-1 text-ai font-semibold tabular-nums">
                        <Star size={14} strokeWidth={1.75} />
                        {r.user_rating ? `${r.user_rating}/5` : 'Chưa đánh giá'}
                      </span>
                      <button
                        type="button"
                        onClick={() => toggleCompleteRec(r.rec_id)}
                        className="px-2.5 py-1 rounded-lg border border-borderline bg-surface hover:bg-subtle text-[11.5px] font-semibold text-ink"
                      >
                        {r.is_completed ? 'Đã hoàn thành' : 'Đánh dấu xong'}
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>
      )}
    </AppShell>
  );
}
