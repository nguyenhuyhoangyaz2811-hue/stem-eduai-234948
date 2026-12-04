import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  BookOpen,
  Brain,
  CheckCircle2,
  Play,
  RefreshCw,
  RotateCcw,
  X,
} from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import QuestionRenderer from '../components/Quiz/QuestionRenderer';
import MathMarkdown from '../components/UI/MathMarkdown';
import { CardSkeleton } from '../components/UI/Skeleton';
import { useToast } from '../components/UI/Toast';
import api from '../services/api';
import {
  DIFFICULTY_META,
  QUESTION_TYPES,
  SUBJECT_META,
  formatDateTimeVN,
} from '../constants/stemConstants';

export default function MistakeNotebookPage() {
  const { showToast } = useToast();

  const [subjects, setSubjects] = useState([]);
  const [subjectId, setSubjectId] = useState('');
  const [statusFilter, setStatusFilter] = useState('pending');
  const [mistakes, setMistakes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Phiên luyện lại các câu sai ngay trên trang (chế độ PRACTICE)
  const [practicing, setPracticing] = useState(false);
  const [practiceAnswers, setPracticeAnswers] = useState({});
  const [practiceFeedbacks, setPracticeFeedbacks] = useState({});
  const [checkingQId, setCheckingQId] = useState(null);

  const loadMistakes = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [subRes, misRes] = await Promise.all([
        api.get('/subjects'),
        api.get('/student/mistakes', {
          params: {
            ...(subjectId && { subject_id: subjectId }),
            ...(statusFilter && { status: statusFilter }),
          },
        }),
      ]);
      setSubjects(subRes.data);
      setMistakes(misRes.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không tải được dữ liệu Sổ tay câu sai.');
    } finally {
      setLoading(false);
    }
  }, [subjectId, statusFilter]);

  useEffect(() => {
    loadMistakes();
  }, [loadMistakes]);

  const toggleMastered = async (questionId, nextMastered) => {
    try {
      await api.patch(`/student/mistakes/${questionId}/master`, { is_mastered: nextMastered });
      showToast(
        nextMastered ? 'Đã đánh dấu nắm vững câu hỏi.' : 'Đã đưa câu hỏi trở lại danh sách cần ôn.'
      );
      loadMistakes();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể cập nhật trạng thái.', 'error');
    }
  };

  const handleAddToSm2 = async (m) => {
    try {
      await api.post('/student/review-cards', {
        source_type: 'MISTAKE',
        source_question_id: m.question_id,
        subject_id: m.subject_id,
      });
      showToast(`Đã đưa câu sai #${m.question_id} vào hàng đợi ôn tập SM-2.`);
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể đưa câu sai vào SM-2.', 'error');
    }
  };

  const startPracticeDrill = () => {
    setPracticeAnswers({});
    setPracticeFeedbacks({});
    setPracticing(true);
  };

  const handlePracticeCheck = async (item) => {
    const qid = item.question_id;
    const rawAns = practiceAnswers[String(qid)];
    setCheckingQId(qid);
    try {
      const { data } = await api.post(`/quizzes/${item.quiz_id}/practice-check`, {
        question_id: qid,
        answer: rawAns,
      });
      setPracticeFeedbacks((prev) => ({ ...prev, [String(qid)]: data }));
      if (data.is_correct && item.is_mastered === 0) {
        await api.patch(`/student/mistakes/${qid}/master`, { is_mastered: true });
        setMistakes((prev) =>
          prev.map((m) => (m.question_id === qid ? { ...m, is_mastered: 1 } : m))
        );
        showToast(`Làm đúng câu #${qid} — hệ thống tự động đánh dấu Đã nắm vững!`);
      }
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không kiểm tra được đáp án.', 'error');
    } finally {
      setCheckingQId(null);
    }
  };

  const pendingItems = mistakes.filter((m) => m.is_mastered === 0);

  return (
    <AppShell
      title="Sổ tay Câu sai & Luyện tập Khắc phục"
      subtitle="Tổng hợp tự động các câu trả lời sai từ lịch sử nộp bài kèm công thức giải chi tiết"
    >
      {/* Thanh bộ lọc & nút mở phiên luyện tập */}
      <div className="bg-surface border border-borderline rounded-lg p-4 mb-5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <select
            aria-label="Lọc theo phân môn"
            value={subjectId}
            onChange={(e) => {
              setSubjectId(e.target.value);
              setPracticing(false);
            }}
            className="px-3 py-2 rounded-lg border border-borderline text-[13px] bg-subtle text-ink"
          >
            <option value="">Tất cả 4 phân môn S–T–E–M</option>
            {subjects.map((s) => (
              <option key={s.subject_id} value={s.subject_id}>
                {s.code} • {s.name}
              </option>
            ))}
          </select>

          <div className="inline-flex p-0.5 rounded-lg bg-subtle border border-borderline">
            {[
              { code: 'pending', label: 'Chưa khắc phục' },
              { code: 'mastered', label: 'Đã nắm vững' },
              { code: '', label: 'Tất cả' },
            ].map((tab) => (
              <button
                type="button"
                key={tab.code}
                onClick={() => {
                  setStatusFilter(tab.code);
                  setPracticing(false);
                }}
                className={`px-3 py-1.5 rounded-lg text-[12.5px] font-semibold transition duration-150 ${
                  statusFilter === tab.code
                    ? 'bg-primary-solid text-white'
                    : 'text-ink-secondary hover:text-ink'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>

        <div className="flex items-center gap-2">
          {practicing ? (
            <button
              type="button"
              onClick={() => setPracticing(false)}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-borderline bg-surface hover:bg-subtle text-[12.5px] font-semibold text-ink"
            >
              <X size={15} strokeWidth={1.75} />
              <span>Đóng phiên luyện tập</span>
            </button>
          ) : (
            pendingItems.length > 0 && (
              <button
                type="button"
                onClick={startPracticeDrill}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-accent-solid hover:bg-accent-solidhover text-white text-[13px] font-semibold transition duration-150"
              >
                <Play size={15} strokeWidth={1.75} />
                <span>Luyện lại {pendingItems.length} câu sai ngay</span>
              </button>
            )
          )}
        </div>
      </div>

      {error && (
        <div className="mb-5 p-4 rounded-lg bg-danger-soft border border-red-300 dark:border-red-800 flex items-center justify-between gap-3">
          <span className="flex items-center gap-2 text-[13px] font-medium text-danger">
            <AlertCircle size={16} strokeWidth={1.75} />
            {error}
          </span>
          <button
            type="button"
            onClick={loadMistakes}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-surface border border-borderline text-[12px] font-semibold text-ink hover:bg-subtle"
          >
            <RefreshCw size={14} strokeWidth={1.75} /> Thử lại
          </button>
        </div>
      )}

      {loading ? (
        <div className="space-y-4">
          <CardSkeleton lines={4} />
          <CardSkeleton lines={4} />
        </div>
      ) : mistakes.length === 0 ? (
        <section className="bg-surface border border-borderline rounded-lg p-8 max-w-2xl space-y-3">
          <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-success-soft border border-emerald-300 dark:border-emerald-800 text-[12px] font-semibold text-success">
            <CheckCircle2 size={15} strokeWidth={1.75} />
            <span>Không còn câu sai tồn đọng</span>
          </div>
          <h2 className="font-heading text-[18px] font-bold text-primary">
            Bạn đã xử lý hết các câu hỏi làm sai trong bộ lọc hiện tại
          </h2>
          <p className="text-[14px] text-ink-secondary">
            Hãy thử sức thêm với các đề kiểm tra có câu hỏi mức Vận dụng cao (HARD) hoặc bài tập tính toán nhập đáp số.
          </p>
          <div className="pt-1">
            <Link
              to="/quizzes"
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-primary-solid hover:bg-primary-solidhover text-white text-[13px] font-semibold"
            >
              <span>Chuyển tới Kho đề Luyện tập & Kiểm tra</span>
              <ArrowRight size={15} strokeWidth={1.75} />
            </Link>
          </div>
        </section>
      ) : practicing ? (
        <div className="space-y-4">
          <div className="p-3.5 rounded-lg bg-accent-soft border border-teal-300 dark:border-teal-800 text-[13px] text-primary font-medium">
            Phiên ôn tập chủ động: trả lời đúng câu nào hệ thống sẽ tự động chuyển câu đó sang mục{' '}
            <b>Đã nắm vững</b>.
          </div>
          {(pendingItems.length > 0 ? pendingItems : mistakes).map((item, idx) => (
            <QuestionRenderer
              key={item.question_id}
              question={item}
              index={idx}
              mode="PRACTICE"
              value={practiceAnswers[String(item.question_id)]}
              onChange={(qid, val) =>
                setPracticeAnswers((prev) => ({ ...prev, [String(qid)]: val }))
              }
              practiceFeedback={practiceFeedbacks[String(item.question_id)]}
              checkingPractice={checkingQId === item.question_id}
              onPracticeCheck={() => handlePracticeCheck(item)}
            />
          ))}
        </div>
      ) : (
        <div className="space-y-4">
          {mistakes.map((m) => {
            const subMeta = SUBJECT_META[m.subject_code] || SUBJECT_META.SCI;
            const diffMeta = DIFFICULTY_META[m.difficulty] || DIFFICULTY_META.MEDIUM;
            const typeMeta = QUESTION_TYPES[m.question_type] || QUESTION_TYPES.MCQ;
            return (
              <article
                key={m.question_id}
                className="bg-surface border border-borderline rounded-lg p-5 space-y-3.5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-borderline">
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`text-[11px] font-semibold px-2 py-0.5 rounded-full border ${subMeta.badgeClass}`}
                    >
                      {m.subject_code}
                    </span>
                    <span className="text-[11.5px] px-2 py-0.5 rounded-full bg-subtle border border-borderline text-ink-secondary font-medium">
                      {typeMeta.shortLabel}
                    </span>
                    <span
                      className={`text-[11px] font-semibold px-2 py-0.5 rounded-full border ${diffMeta.badgeClass}`}
                    >
                      {diffMeta.label}
                    </span>
                    <span className="text-[12px] font-semibold text-danger tabular-nums">
                      Sai {m.wrong_count} lần
                    </span>
                    <span className="text-[12px] text-ink-muted">
                      • Đề: {m.quiz_title} ({formatDateTimeVN(m.last_wrong_at)})
                    </span>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() => handleAddToSm2(m)}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-accent-solid hover:bg-accent-solidhover text-white text-[12px] font-semibold transition duration-150"
                    >
                      <Brain size={13} strokeWidth={1.75} />
                      <span>Đưa vào SM-2</span>
                    </button>

                    <Link
                      to={`/lessons/${m.lesson_id}`}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-borderline text-[12px] font-medium text-ink-secondary hover:text-primary hover:bg-subtle"
                    >
                      <BookOpen size={14} strokeWidth={1.75} />
                      <span>Xem lại lý thuyết</span>
                    </Link>

                    <button
                      type="button"
                      onClick={() => toggleMastered(m.question_id, m.is_mastered !== 1)}
                      className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-lg text-[12px] font-semibold border transition duration-150 ${
                        m.is_mastered === 1
                          ? 'bg-subtle text-ink-secondary border-borderline hover:bg-surface'
                          : 'bg-success-soft text-success border-emerald-300 dark:border-emerald-800 hover:opacity-90'
                      }`}
                    >
                      {m.is_mastered === 1 ? (
                        <>
                          <RotateCcw size={13} strokeWidth={1.75} />
                          <span>Đưa lại mục cần ôn</span>
                        </>
                      ) : (
                        <>
                          <CheckCircle2 size={14} strokeWidth={1.75} />
                          <span>Đánh dấu đã nắm vững</span>
                        </>
                      )}
                    </button>
                  </div>
                </div>

                <div className="text-[14px] font-medium text-ink">
                  <MathMarkdown content={m.content} />
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5 text-[13px]">
                  <div className="p-2.5 rounded-lg bg-danger-soft border border-red-300 dark:border-red-800">
                    <span className="text-ink-secondary">Lần gần nhất bạn trả lời: </span>
                    <b className="text-danger">{m.last_wrong_display || 'Bỏ trống'}</b>
                  </div>
                  <div className="p-2.5 rounded-lg bg-success-soft border border-emerald-300 dark:border-emerald-800">
                    <span className="text-ink-secondary">Đáp án chuẩn: </span>
                    <b className="text-success">{m.correct_display}</b>
                  </div>
                </div>

                <div className="p-3 rounded-lg bg-subtle border border-borderline text-[13px] text-ink-secondary">
                  <span className="font-semibold text-primary">Lời giải & Công thức: </span>
                  <MathMarkdown content={m.explanation} inline />
                </div>
              </article>
            );
          })}
        </div>
      )}
    </AppShell>
  );
}
