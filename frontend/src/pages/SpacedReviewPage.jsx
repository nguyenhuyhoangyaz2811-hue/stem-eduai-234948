import React, { useCallback, useEffect, useState } from 'react';
import {
  AlertCircle,
  BookMarked,
  Brain,
  CheckCircle2,
  Eye,
  Plus,
  RefreshCw,
  RotateCw,
  Trash2,
} from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import MathMarkdown from '../components/UI/MathMarkdown';
import Modal from '../components/UI/Modal';
import { CardSkeleton } from '../components/UI/Skeleton';
import { useToast } from '../components/UI/Toast';
import api from '../services/api';
import {
  SM2_GRADE_META,
  SUBJECT_META,
  formatDateTimeVN,
} from '../constants/stemConstants';

export default function SpacedReviewPage() {
  const { showToast } = useToast();

  const [subjects, setSubjects] = useState([]);
  const [subjectId, setSubjectId] = useState('');
  const [dueOnly, setDueOnly] = useState(true);
  const [deck, setDeck] = useState({ due_count: 0, total_count: 0, next_upcoming_at: null, cards: [] });
  const [mistakes, setMistakes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [currentIndex, setCurrentIndex] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const [grading, setGrading] = useState(false);
  const [sessionReviewed, setSessionReviewed] = useState(0);

  // Modal tạo thẻ công thức cá nhân
  const [createOpen, setCreateOpen] = useState(false);
  const [previewNew, setPreviewNew] = useState(false);
  const [newCard, setNewCard] = useState({ subject_id: '', front_md: '', back_md: '' });
  const [savingCard, setSavingCard] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [subRes, deckRes, misRes] = await Promise.all([
        api.get('/subjects'),
        api.get('/student/review-cards', {
          params: {
            due_only: dueOnly,
            ...(subjectId && { subject_id: subjectId }),
          },
        }),
        api.get('/student/mistakes', { params: { status: 'pending' } }).catch(() => ({ data: [] })),
      ]);
      setSubjects(subRes.data);
      setDeck(deckRes.data);
      setMistakes(misRes.data || []);
      setCurrentIndex(0);
      setFlipped(false);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không tải được hàng đợi ôn tập SM-2.');
    } finally {
      setLoading(false);
    }
  }, [dueOnly, subjectId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const activeCard = deck.cards[currentIndex] || null;

  const handleGrade = useCallback(
    async (quality) => {
      if (!activeCard || grading) return;
      setGrading(true);
      try {
        const { data } = await api.post(`/student/review-cards/${activeCard.card_id}/grade`, {
          quality,
        });
        setSessionReviewed((prev) => prev + 1);
        showToast(
          `Đã cập nhật lịch SM-2: ôn lại sau ${data.interval_days} ngày (EF = ${data.ease_factor}).`
        );
        setFlipped(false);
        if (dueOnly) {
          setDeck((prev) => {
            const remaining = prev.cards.filter((c) => c.card_id !== activeCard.card_id);
            return {
              ...prev,
              due_count: Math.max(0, prev.due_count - 1),
              cards: remaining,
            };
          });
          setCurrentIndex(0);
        } else {
          setCurrentIndex((prev) => (prev + 1 < deck.cards.length ? prev + 1 : 0));
        }
      } catch (err) {
        showToast(err.response?.data?.detail || 'Không thể chấm mức độ nhớ cho thẻ.', 'error');
      } finally {
        setGrading(false);
      }
    },
    [activeCard, grading, dueOnly, deck.cards.length, showToast]
  );

  // Phím tắt bàn phím: Space lật thẻ, phím 1 / 2 / 3 chấm Quên / Khó / Nhớ chắc
  useEffect(() => {
    const onKeyDown = (e) => {
      if (createOpen || !activeCard) return;
      const tag = document.activeElement?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;

      if (e.code === 'Space') {
        e.preventDefault();
        setFlipped((prev) => !prev);
      } else if (flipped && ['1', '2', '3'].includes(e.key)) {
        e.preventDefault();
        const gradeMap = { 1: 'AGAIN', 2: 'HARD', 3: 'GOOD' };
        handleGrade(gradeMap[e.key]);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [createOpen, activeCard, flipped, handleGrade]);

  const handleCreateCard = async (e) => {
    e.preventDefault();
    setSavingCard(true);
    try {
      await api.post('/student/review-cards', {
        source_type: 'FLASHCARD',
        subject_id: newCard.subject_id ? Number(newCard.subject_id) : null,
        front_md: newCard.front_md,
        back_md: newCard.back_md,
      });
      showToast('Đã thêm thẻ công thức mới vào hàng đợi SM-2.');
      setNewCard({ subject_id: '', front_md: '', back_md: '' });
      setCreateOpen(false);
      setPreviewNew(false);
      loadData();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể tạo thẻ ôn tập.', 'error');
    } finally {
      setSavingCard(false);
    }
  };

  const handleImportMistake = async (m) => {
    try {
      await api.post('/student/review-cards', {
        source_type: 'MISTAKE',
        source_question_id: m.question_id,
        subject_id: m.subject_id,
      });
      showToast(`Đã đưa câu sai #${m.question_id} vào hàng đợi ôn tập SM-2.`);
      loadData();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể thêm câu sai vào SM-2.', 'error');
    }
  };

  const handleDeleteCard = async (cardId) => {
    if (!window.confirm('Xác nhận xóa thẻ ôn tập này?')) return;
    try {
      await api.delete(`/student/review-cards/${cardId}`);
      showToast('Đã xóa thẻ khỏi kho ôn tập.');
      loadData();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể xóa thẻ.', 'error');
    }
  };

  const cardSubjectMeta = activeCard
    ? SUBJECT_META[activeCard.subject_code] || SUBJECT_META.SCI
    : SUBJECT_META.SCI;

  return (
    <AppShell
      title="Ôn tập Ngắt quãng (Spaced Repetition SM-2) & Bộ Thẻ Công thức"
      subtitle="Ghi nhớ bền vững công thức KaTeX và câu hỏi từng làm sai bằng thuật toán lặp lại theo chu kỳ trí nhớ"
      actions={
        <button
          type="button"
          onClick={() => setCreateOpen(true)}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-primary-solid hover:bg-primary-solidhover text-white text-[12px] font-semibold transition duration-150"
        >
          <Plus size={15} strokeWidth={1.75} />
          <span>Tạo thẻ công thức</span>
        </button>
      }
    >
      {/* Thanh điều khiển lọc & chỉ số phiên ôn tập */}
      <div className="bg-surface border border-borderline rounded-lg p-4 mb-5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <select
            aria-label="Lọc theo phân môn"
            value={subjectId}
            onChange={(e) => setSubjectId(e.target.value)}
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
            <button
              type="button"
              onClick={() => setDueOnly(true)}
              className={`px-3 py-1.5 rounded-lg text-[12.5px] font-semibold transition duration-150 ${
                dueOnly ? 'bg-primary-solid text-white' : 'text-ink-secondary hover:text-ink'
              }`}
            >
              Đến hạn hôm nay ({deck.due_count})
            </button>
            <button
              type="button"
              onClick={() => setDueOnly(false)}
              className={`px-3 py-1.5 rounded-lg text-[12.5px] font-semibold transition duration-150 ${
                !dueOnly ? 'bg-primary-solid text-white' : 'text-ink-secondary hover:text-ink'
              }`}
            >
              Ôn tự do toàn bộ ({deck.total_count})
            </button>
          </div>
        </div>

        <div className="flex items-center gap-4 text-[12.5px] text-ink-secondary tabular-nums">
          <span>
            Đã ôn phiên này: <b className="text-accent">{sessionReviewed} thẻ</b>
          </span>
          <span className="hidden sm:inline text-ink-muted">
            Phím tắt: <b>Space</b> lật thẻ • <b>1 / 2 / 3</b> chấm trí nhớ
          </span>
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
            onClick={loadData}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-surface border border-borderline text-[12px] font-semibold text-ink"
          >
            <RefreshCw size={14} strokeWidth={1.75} /> Thử lại
          </button>
        </div>
      )}

      {loading ? (
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
          <div className="xl:col-span-8">
            <CardSkeleton lines={6} />
          </div>
          <div className="xl:col-span-4 space-y-4">
            <CardSkeleton lines={4} />
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
          {/* Cột trái 8/12: Sân khấu ôn thẻ SM-2 */}
          <div className="xl:col-span-8 space-y-4">
            {!activeCard ? (
              <section className="bg-surface border border-borderline rounded-lg p-8 text-center space-y-3.5">
                <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-success-soft border border-emerald-300 dark:border-emerald-800 text-[12.5px] font-semibold text-success">
                  <CheckCircle2 size={16} strokeWidth={1.75} />
                  <span>Hoàn thành mục tiêu ôn tập hôm nay</span>
                </div>
                <h2 className="font-heading text-[20px] font-bold text-primary">
                  Không còn thẻ công thức hay câu sai nào đến hạn trong bộ lọc này
                </h2>
                <p className="text-[13.5px] text-ink-secondary max-w-xl mx-auto">
                  {deck.next_upcoming_at
                    ? `Đợt ôn tập theo chu kỳ SM-2 tiếp theo dự kiến vào: ${formatDateTimeVN(deck.next_upcoming_at)}.`
                    : 'Bạn đã ôn qua toàn bộ các thẻ hiện có.'}
                </p>
                <div className="pt-2 flex flex-wrap justify-center gap-2.5">
                  <button
                    type="button"
                    onClick={() => setDueOnly(false)}
                    className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-primary-solid hover:bg-primary-solidhover text-white text-[13px] font-semibold transition duration-150"
                  >
                    <Brain size={15} strokeWidth={1.75} />
                    <span>Ôn tự do toàn bộ bộ thẻ ({deck.total_count})</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setCreateOpen(true)}
                    className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg border border-borderline bg-subtle hover:bg-surface text-ink text-[13px] font-semibold"
                  >
                    <Plus size={15} strokeWidth={1.75} />
                    <span>Tạo thêm thẻ công thức mới</span>
                  </button>
                </div>
              </section>
            ) : (
              <section
                className="bg-surface border border-borderline rounded-lg p-5 md:p-7 space-y-5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-borderline">
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`text-[11px] font-semibold px-2.5 py-0.5 rounded-full border ${cardSubjectMeta.badgeClass}`}
                    >
                      {activeCard.subject_code}
                    </span>
                    <span className="text-[11px] font-medium px-2.5 py-0.5 rounded-full bg-subtle border border-borderline text-ink-secondary">
                      {activeCard.source_type === 'MISTAKE'
                        ? 'Câu làm sai đồng bộ'
                        : 'Thẻ Công thức STEM'}
                    </span>
                    <span className="text-[12px] text-ink-muted tabular-nums">
                      Thẻ {currentIndex + 1} / {deck.cards.length}
                    </span>
                  </div>

                  <div className="flex items-center gap-3 text-[11.5px] font-mono text-ink-muted tabular-nums">
                    <span>Chu kỳ: {activeCard.interval_days}d</span>
                    <span>Lần nhớ: {activeCard.repetitions}</span>
                    <span>EF: {activeCard.ease_factor}</span>
                  </div>
                </div>

                {/* Mặt trước câu hỏi / tên công thức */}
                <div className="min-h-[130px] flex flex-col justify-center p-5 rounded-lg bg-subtle/60 border border-borderline space-y-2">
                  <span className="text-[11px] font-bold uppercase tracking-wider text-ink-muted">
                    Mặt trước — Câu hỏi gợi nhớ
                  </span>
                  <div className="text-[16px] font-medium text-ink leading-relaxed">
                    <MathMarkdown content={activeCard.front_md} />
                  </div>
                </div>

                {/* Mặt sau công thức & giải thích (chuyển trạng thái gọn 180ms ease-out) */}
                {!flipped ? (
                  <div className="flex justify-center pt-1">
                    <button
                      type="button"
                      onClick={() => setFlipped(true)}
                      className="inline-flex items-center gap-2 px-6 py-3 rounded-lg bg-primary-solid hover:bg-primary-solidhover text-white text-[13.5px] font-semibold transition duration-150 ease-out"
                    >
                      <RotateCw size={16} strokeWidth={1.75} />
                      <span>Lật mặt sau xem công thức (Space)</span>
                    </button>
                  </div>
                ) : (
                  <div className="space-y-4 transition-opacity duration-200 ease-out">
                    <div className="p-5 rounded-lg bg-accent-soft/60 border border-teal-300 dark:border-teal-800 space-y-2">
                      <span className="text-[11px] font-bold uppercase tracking-wider text-accent">
                        Mặt sau — Công thức KaTeX & Ý nghĩa
                      </span>
                      <div className="text-[14.5px] text-ink">
                        <MathMarkdown content={activeCard.back_md} />
                      </div>
                    </div>

                    <div className="space-y-2">
                      <p className="text-[12.5px] font-semibold text-ink-secondary text-center">
                        Em tự đánh giá mức độ ghi nhớ thẻ này:
                      </p>
                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                        {SM2_GRADE_META.map((g) => (
                          <button
                            type="button"
                            key={g.quality}
                            disabled={grading}
                            onClick={() => handleGrade(g.quality)}
                            className={`p-3 rounded-lg border text-center transition duration-150 disabled:opacity-50 ${g.btnClass}`}
                          >
                            <p className="font-heading text-[14px] font-bold">
                              [{g.keyHint}] {g.label}
                            </p>
                            <p className="text-[11.5px] opacity-85 mt-0.5">{g.sublabel}</p>
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>
                )}
              </section>
            )}
          </div>

          {/* Cột phải 4/12: Đưa câu sai vào SM-2 & Danh sách quản lý bộ thẻ */}
          <aside className="xl:col-span-4 space-y-5">
            {/* Đồng bộ câu làm sai vào SM-2 */}
            <section className="bg-surface border border-borderline rounded-lg p-4 space-y-3">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2 text-primary">
                  <BookMarked size={16} strokeWidth={1.75} />
                  <h3 className="font-heading text-[14px] font-bold">
                    Đồng bộ Câu sai vào SM-2
                  </h3>
                </div>
                <span className="text-[11.5px] font-semibold text-ink-muted tabular-nums">
                  {mistakes.length} câu
                </span>
              </div>

              {mistakes.length === 0 ? (
                <p className="text-[12.5px] text-ink-muted">
                  Hiện không có câu làm sai tồn đọng để nạp thêm vào hàng đợi ôn tập.
                </p>
              ) : (
                <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
                  {mistakes.slice(0, 6).map((m) => (
                    <div
                      key={m.question_id}
                      className="p-2.5 rounded-lg bg-subtle border border-borderline flex items-start justify-between gap-2 text-[12px]"
                    >
                      <div className="min-w-0">
                        <span className="font-semibold text-primary">[{m.subject_code}]</span>{' '}
                        <span className="text-ink line-clamp-2">{m.content}</span>
                      </div>
                      <button
                        type="button"
                        onClick={() => handleImportMistake(m)}
                        className="shrink-0 px-2 py-1 rounded-lg bg-accent-solid hover:bg-accent-solidhover text-white text-[11px] font-semibold"
                      >
                        + SM-2
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </section>

            {/* Danh sách thẻ trong bộ lọc hiện tại */}
            <section className="bg-surface border border-borderline rounded-lg p-4 space-y-3">
              <h3 className="font-heading text-[14px] font-bold text-primary">
                Hàng đợi thẻ hiện tại ({deck.cards.length})
              </h3>
              <div className="space-y-1.5 max-h-72 overflow-y-auto pr-1">
                {deck.cards.map((c, idx) => (
                  <div
                    key={c.card_id}
                    className={`p-2.5 rounded-lg border text-[12px] flex items-center justify-between gap-2 transition duration-150 ${
                      idx === currentIndex
                        ? 'bg-accent-soft border-teal-300 dark:border-teal-800'
                        : 'bg-subtle/50 border-borderline hover:bg-subtle'
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => {
                        setCurrentIndex(idx);
                        setFlipped(false);
                      }}
                      className="text-left min-w-0 flex-1"
                    >
                      <p className="font-semibold text-ink truncate">
                        [{c.subject_code}] {c.front_md.replace(/[$*#]/g, '')}
                      </p>
                      <p className="text-[11px] text-ink-muted tabular-nums">
                        Chu kỳ {c.interval_days}d • EF {c.ease_factor}
                      </p>
                    </button>
                    <button
                      type="button"
                      aria-label={`Xóa thẻ ${c.card_id}`}
                      onClick={() => handleDeleteCard(c.card_id)}
                      className="p-1 rounded-lg text-ink-muted hover:text-danger hover:bg-danger-soft"
                    >
                      <Trash2 size={13} strokeWidth={1.75} />
                    </button>
                  </div>
                ))}
              </div>
            </section>
          </aside>
        </div>
      )}

      {/* Modal tạo thẻ công thức cá nhân */}
      <Modal
        open={createOpen}
        title="Tạo thẻ công thức STEM mới (hỗ trợ KaTeX)"
        onClose={() => setCreateOpen(false)}
        maxWidth="max-w-xl"
      >
        <form onSubmit={handleCreateCard} className="space-y-3.5">
          <div className="flex items-center justify-between gap-2">
            <select
              aria-label="Phân môn của thẻ"
              value={newCard.subject_id}
              onChange={(e) => setNewCard({ ...newCard, subject_id: e.target.value })}
              className="px-3 py-2 rounded-lg border border-borderline bg-subtle text-ink text-[13px]"
            >
              <option value="">Liên môn STEM</option>
              {subjects.map((s) => (
                <option key={s.subject_id} value={s.subject_id}>
                  {s.code} • {s.name}
                </option>
              ))}
            </select>

            <button
              type="button"
              onClick={() => setPreviewNew((p) => !p)}
              className="inline-flex items-center gap-1 text-[12px] font-semibold text-primary hover:underline"
            >
              <Eye size={14} strokeWidth={1.75} />
              <span>{previewNew ? 'Quay lại soạn' : 'Xem trước KaTeX'}</span>
            </button>
          </div>

          {previewNew ? (
            <div className="space-y-3 p-3.5 rounded-lg bg-subtle border border-borderline">
              <div>
                <p className="text-[11px] font-bold uppercase text-ink-muted mb-1">Mặt trước:</p>
                <MathMarkdown content={newCard.front_md || '*Chưa nhập mặt trước*'} />
              </div>
              <div className="pt-2 border-t border-borderline">
                <p className="text-[11px] font-bold uppercase text-accent mb-1">Mặt sau:</p>
                <MathMarkdown content={newCard.back_md || '*Chưa nhập mặt sau*'} />
              </div>
            </div>
          ) : (
            <>
              <div>
                <label className="block text-[12px] font-semibold text-ink-secondary mb-1">
                  Mặt trước (Tên khái niệm hoặc câu hỏi gợi nhớ) *
                </label>
                <textarea
                  required
                  minLength={3}
                  rows={2}
                  value={newCard.front_md}
                  onChange={(e) => setNewCard({ ...newCard, front_md: e.target.value })}
                  placeholder="Ví dụ: Công thức tính công suất điện xoay chiều hoặc định luật Ohm?"
                  className="w-full px-3 py-2 rounded-lg border border-borderline bg-subtle focus:bg-surface text-ink text-[13px]"
                />
              </div>

              <div>
                <label className="block text-[12px] font-semibold text-ink-secondary mb-1">
                  Mặt sau (Công thức LaTeX, ý nghĩa đại lượng & ví dụ) *
                </label>
                <textarea
                  required
                  minLength={3}
                  rows={4}
                  value={newCard.back_md}
                  onChange={(e) => setNewCard({ ...newCard, back_md: e.target.value })}
                  placeholder="Ví dụ: $$I = \frac{U}{R}$$ Trong đó $U$ (V) là hiệu điện thế, $R$ ($\Omega$) là điện trở."
                  className="w-full px-3 py-2 rounded-lg border border-borderline bg-subtle focus:bg-surface text-ink text-[13px] font-mono"
                />
              </div>
            </>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setCreateOpen(false)}
              className="px-3.5 py-2 rounded-lg border border-borderline text-[13px] font-semibold text-ink-secondary hover:bg-subtle"
            >
              Hủy
            </button>
            <button
              type="submit"
              disabled={savingCard}
              className="px-4 py-2 rounded-lg bg-accent-solid hover:bg-accent-solidhover disabled:opacity-50 text-white text-[13px] font-semibold"
            >
              {savingCard ? 'Đang lưu...' : 'Lưu thẻ vào SM-2'}
            </button>
          </div>
        </form>
      </Modal>
    </AppShell>
  );
}
