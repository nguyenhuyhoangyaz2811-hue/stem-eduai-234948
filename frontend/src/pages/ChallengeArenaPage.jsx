import React, { useCallback, useEffect, useState } from 'react';
import {
  AlertCircle,
  Award,
  CheckCircle2,
  Clock,
  Flame,
  Lock,
  Play,
  RefreshCw,
  Send,
  Trophy,
  XCircle,
} from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import MathMarkdown from '../components/UI/MathMarkdown';
import { CardSkeleton } from '../components/UI/Skeleton';
import StemMascot from '../components/UI/StemMascot';
import { useToast } from '../components/UI/Toast';
import { useAuth } from '../context/AuthContext';
import { BLOOM_META, QUESTION_TYPES, triggerCelebration } from '../constants/stemConstants';
import api from '../services/api';

const ARENA_TABS = [
  { id: 'sprint', label: 'Thử thách 5 phút hôm nay', Icon: Flame },
  { id: 'badges', label: '10 Huy hiệu Khoa học', Icon: Award },
  { id: 'leaderboard', label: 'Bảng Xếp hạng & XP', Icon: Trophy },
];

export default function ChallengeArenaPage() {
  const { user } = useAuth();
  const toast = useToast();

  const [tab, setTab] = useState('sprint');
  const [sprint, setSprint] = useState(null);
  const [gamification, setGamification] = useState(null);
  const [gradeScope, setGradeScope] = useState('ALL');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Trạng thái phiên làm bài Daily Sprint 5 phút
  const [started, setStarted] = useState(false);
  const [answers, setAnswers] = useState({});
  const [secondsLeft, setSecondsLeft] = useState(300);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);

  const loadArena = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const gParams = gradeScope === 'MY_GRADE' && user?.grade_level ? { grade_level: user.grade_level } : {};
      const [spRes, gmRes] = await Promise.all([
        api.get('/arena/daily-sprint'),
        api.get('/student/gamification', { params: gParams }),
      ]);
      setSprint(spRes.data);
      setGamification(gmRes.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không tải được Đấu trường STEM.');
    } finally {
      setLoading(false);
    }
  }, [gradeScope, user?.grade_level]);

  useEffect(() => {
    loadArena();
  }, [loadArena]);

  const handleSubmitSprint = useCallback(async () => {
    if (submitting || result) return;
    setSubmitting(true);
    try {
      const spent = Math.max(1, 300 - secondsLeft);
      const res = await api.post('/arena/daily-sprint/submit', {
        answers,
        time_spent_sec: spent,
      });
      setResult(res.data);
      setStarted(false);
      triggerCelebration();
      toast.success(`Hoàn thành Thử thách 5 phút! Bạn nhận được +${res.data.xp_earned} XP.`);
      loadArena();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Không thể nộp bài Thử thách 5 phút.');
    } finally {
      setSubmitting(false);
    }
  }, [answers, loadArena, result, secondsLeft, submitting, toast]);

  useEffect(() => {
    if (!started || result) return undefined;
    const timer = window.setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          window.clearInterval(timer);
          handleSubmitSprint();
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => window.clearInterval(timer);
  }, [started, result, handleSubmitSprint]);

  const formatTimer = (sec) => {
    const mm = String(Math.floor(sec / 60)).padStart(2, '0');
    const ss = String(sec % 60).padStart(2, '0');
    return `${mm}:${ss}`;
  };

  const level = gamification?.level;
  const totalXp = Number(gamification?.total_xp ?? 0);
  const levelFloorXp = Number(level?.current_level_xp ?? 0);
  const levelCeilXp = Number(level?.next_level_xp ?? levelFloorXp + 120);
  const levelSpanXp = Math.max(1, levelCeilXp - levelFloorXp);
  const xpInLevel = Math.min(levelSpanXp, Math.max(0, totalXp - levelFloorXp));
  const xpProgressPct = level
    ? Math.max(0, Math.min(100, Number(level.progress_pct ?? Math.round((xpInLevel / levelSpanXp) * 100))))
    : 0;
  const xpBarWidth = xpProgressPct > 0 ? Math.max(3, xpProgressPct) : 0;
  const questions = sprint?.questions || [];
  const answeredCount = questions.filter((q) => {
    const v = answers[String(q.question_id)];
    return v !== undefined && String(v).trim() !== '';
  }).length;

  return (
    <AppShell title="Đấu trường STEM & Thành tích XP">
      <div className="space-y-6">
        {/* Thanh trạng thái XP & Cấp bậc học thuật trên cùng */}
        {gamification && level && (
          <section className="card-paper p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
            <div className="space-y-1.5 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="px-2.5 py-0.5 rounded-full bg-accent-soft text-accent text-[11.5px] font-bold tabular-nums">
                  Cấp {level.level_num} • {level.level_title}
                </span>
                <span className="font-mono text-[13px] font-bold text-ink tabular-nums">
                  {totalXp} XP
                </span>
                <span className="text-[12px] text-ink-secondary tabular-nums">
                  Tiến độ Cấp {level.level_num}: <b className="text-ink">{xpProgressPct}%</b> ({xpInLevel}/{levelSpanXp} XP chặng này) · Tổng <b className="text-ink">{totalXp} / {levelCeilXp} XP</b>
                </span>
              </div>
              <div
                role="progressbar"
                aria-valuenow={xpProgressPct}
                aria-valuemin={0}
                aria-valuemax={100}
                aria-label={`Tiến độ XP chặng Cấp ${level.level_num}: ${xpInLevel} trên ${levelSpanXp} XP (${xpProgressPct}%)`}
                className="progress-tactile-track max-w-md"
              >
                <div
                  className="progress-tactile-fill bg-amber-500"
                  style={{ width: `${xpBarWidth}%` }}
                />
              </div>
            </div>

            <div className="flex items-center gap-4 text-[12.5px] tabular-nums">
              <div className="text-right">
                <p className="text-ink-muted text-[11.5px]">Huy hiệu đã mở</p>
                <p className="font-heading font-bold text-[16px] text-ink">
                  {gamification.unlocked_badge_count}/{gamification.total_badge_count}
                </p>
              </div>
              <div className="h-8 w-px bg-borderline" />
              <div className="text-right">
                <p className="text-ink-muted text-[11.5px]">Thử thách hôm nay</p>
                <p className="font-heading font-bold text-[15px] text-success">
                  {sprint?.already_completed_today ? 'Đã xong (+50 XP)' : 'Chưa làm (+50 XP)'}
                </p>
              </div>
            </div>
          </section>
        )}

        {/* Thanh 3 Tab gọn gàng */}
        <div role="tablist" aria-label="Phân mục Đấu trường STEM" className="flex flex-wrap items-center gap-2 border-b border-borderline pb-3">
          {ARENA_TABS.map((t) => {
            const IconComp = t.Icon;
            const active = tab === t.id;
            return (
              <button
                key={t.id}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => setTab(t.id)}
                className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-[10px] border text-[13px] font-semibold cursor-pointer transition duration-150 ${
                  active
                    ? 'bg-primary-solid text-white border-transparent'
                    : 'bg-surface text-ink-secondary border-borderline hover:text-ink hover:bg-subtle'
                }`}
              >
                <IconComp size={15} strokeWidth={1.75} aria-hidden="true" />
                <span>{t.label}</span>
              </button>
            );
          })}
        </div>

        {error && (
          <div className="p-4 rounded-[10px] bg-danger-soft border border-red-300 dark:border-red-800 flex items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-[13px] font-medium text-danger">
              <AlertCircle size={17} strokeWidth={1.75} />
              <span>{error}</span>
            </div>
            <button
              type="button"
              onClick={loadArena}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-surface border border-borderline text-[12px] font-semibold text-ink hover:bg-subtle"
            >
              <RefreshCw size={14} strokeWidth={1.75} /> Thử lại
            </button>
          </div>
        )}

        {loading ? (
          <CardSkeleton lines={6} />
        ) : (
          <>
            {/* TAB 1: THỬ THÁCH STEM 5 PHÚT HẰNG NGÀY */}
            {tab === 'sprint' && sprint && (
              <section className="space-y-5">
                {result ? (
                  <div className="card-paper p-6 space-y-5">
                    <div className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b-2 border-bordersubtle">
                      <div className="flex items-center gap-3.5">
                        <StemMascot size="md" mood="cheer" className="shrink-0" />
                        <div className="space-y-1">
                          <span className="pill-playful px-2.5 py-0.5 bg-success-soft border-emerald-400/70 text-success text-[11.5px]">
                            Hoàn thành Thử thách ngày {result.sprint_date}
                          </span>
                          <h2 className="font-heading text-[21px] font-extrabold text-ink">
                            Kết quả: {result.score}/{result.total_questions} câu đúng
                          </h2>
                          <p className="text-[13px] text-ink-secondary tabular-nums">
                            Thời gian: {result.time_spent_sec} giây • Nhận thưởng{' '}
                            <b className="text-accent">+{result.xp_earned} XP</b> (Tổng: {result.total_xp} XP)
                          </p>
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={() => setTab('leaderboard')}
                        className="btn-tactile-primary px-4 py-2 text-[13px]"
                      >
                        Xem Bảng Xếp hạng
                      </button>
                    </div>

                    <div className="space-y-3">
                      {result.breakdown.map((item, idx) => (
                        <div
                          key={item.question_id}
                          className={`p-4 rounded-[10px] border space-y-2 ${
                            item.is_correct
                              ? 'bg-success-soft/60 border-emerald-300 dark:border-emerald-800'
                              : 'bg-danger-soft/60 border-red-300 dark:border-red-800'
                          }`}
                        >
                          <div className="flex items-start justify-between gap-2">
                            <p className="text-[12px] font-semibold text-ink-secondary">
                              Câu {idx + 1} • {item.discipline_name}
                            </p>
                            <span
                              className={`inline-flex items-center gap-1 text-[11.5px] font-bold ${
                                item.is_correct ? 'text-success' : 'text-danger'
                              }`}
                            >
                              {item.is_correct ? <CheckCircle2 size={14} /> : <XCircle size={14} />}
                              <span>{item.is_correct ? 'Chính xác' : 'Chưa đúng'}</span>
                            </span>
                          </div>
                          <MathMarkdown content={item.content} className="inline-math-md text-[13.5px] font-medium text-ink" />
                          <p className="text-[12.5px] text-ink-secondary">
                            Bạn chọn: <b className="text-ink">{item.chosen_display}</b> • Đáp án chuẩn:{' '}
                            <b className="text-success">{item.correct_display}</b>
                          </p>
                          <div className="pt-2 border-t border-bordersubtle text-[12.5px] text-ink-secondary">
                            <MathMarkdown content={item.explanation} className="inline-math-md" />
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ) : sprint.already_completed_today ? (
                  <div className="card-tactile p-7 text-center max-w-2xl mx-auto space-y-3">
                    <div className="flex justify-center">
                      <StemMascot size="md" mood="cheer" />
                    </div>
                    <h2 className="font-heading text-[20px] font-extrabold text-ink">
                      Bạn đã hoàn thành Thử thách 5 phút hôm nay ({sprint.sprint_date})
                    </h2>
                    <p className="text-[13.5px] text-ink-secondary tabular-nums">
                      Kết quả hôm nay: <b>{sprint.completed_record?.score}/{sprint.completed_record?.total_questions}</b> câu đúng •
                      Đã cộng <b className="text-accent">+{sprint.completed_record?.xp_earned} XP</b>.
                      Hẹn gặp lại bạn ở bộ 5 câu hỏi mới vào ngày mai!
                    </p>
                    <div className="pt-2 flex justify-center gap-3">
                      <button
                        type="button"
                        onClick={() => setTab('badges')}
                        className="btn-tactile-secondary px-4 py-2 text-[13px]"
                      >
                        Xem 10 Huy hiệu
                      </button>
                      <button
                        type="button"
                        onClick={() => setTab('leaderboard')}
                        className="btn-tactile-primary px-4 py-2 text-[13px]"
                      >
                        Xem Bảng Xếp hạng
                      </button>
                    </div>
                  </div>
                ) : !started ? (
                  <div className="card-tactile bg-dot-notebook p-6 md:p-8 grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
                    <div className="lg:col-span-8 space-y-3">
                      <span className="pill-playful px-2.5 py-0.5 bg-surface border-orange-300 dark:border-orange-500/40 text-accent text-[12px]">
                        <Flame size={14} strokeWidth={2.2} />
                        <span>Daily STEM Sprint • Ngày {sprint.sprint_date}</span>
                      </span>
                      <div className="flex items-center gap-4">
                        <StemMascot size="md" mood="wave" className="hidden sm:inline-flex shrink-0" />
                        <h2 className="font-heading text-[22px] font-extrabold text-ink leading-tight">
                          Thử thách 5 phút liên môn — Chinh phục 5 câu hỏi chọn lọc
                        </h2>
                      </div>
                      <p className="text-[14px] text-ink-secondary leading-relaxed">
                        Hệ thống tự động chọn ngẫu nhiên 5 câu hỏi đa định dạng từ nhiều môn học (Vật lý, Hóa học, Sinh học, Thiên văn, Tin học, Robotics, Toán học) để rèn phản xạ tư duy mỗi ngày.
                      </p>
                      <div className="pt-2">
                        <button
                          type="button"
                          onClick={() => {
                            setSecondsLeft(300);
                            setAnswers({});
                            setStarted(true);
                          }}
                          className="btn-tactile-accent px-5 py-2.5 text-[14.5px]"
                        >
                          <Play size={16} strokeWidth={2.2} fill="currentColor" />
                          <span>Bắt đầu Thử thách 5 phút (+50 XP)</span>
                        </button>
                      </div>
                    </div>

                    <div className="lg:col-span-4 bg-surface border-2 border-borderline rounded-[14px] p-4 space-y-2.5 text-[13px] text-ink-secondary">
                      <p className="font-heading font-extrabold text-ink">Thể lệ nhanh</p>
                      <p>• Số lượng: <b>{questions.length} câu hỏi</b> đa định dạng.</p>
                      <p>• Thời gian giới hạn: <b>05:00 phút</b> đếm ngược.</p>
                      <p>• Phần thưởng hoàn thành: <b className="text-accent">+50 XP</b> & mở huy hiệu Chiến Binh 5 Phút.</p>
                    </div>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {/* Thanh đếm giờ và tiến độ câu hỏi */}
                    <div className="sticky top-16 z-10 card-tactile px-4 py-3 flex flex-wrap items-center justify-between gap-3">
                      <div className="flex items-center gap-3 flex-1 min-w-[200px]">
                        <span className="text-[13px] font-heading font-extrabold text-ink tabular-nums shrink-0">
                          Đã trả lời: {answeredCount}/{questions.length}
                        </span>
                        <div className="progress-tactile-track max-w-[180px]">
                          <div
                            className="progress-tactile-fill bg-emerald-500"
                            style={{ width: `${Math.max(4, (answeredCount / Math.max(1, questions.length)) * 100)}%` }}
                          />
                        </div>
                      </div>
                      <div className="flex items-center gap-3">
                        <span
                          className={`pill-playful font-mono text-[14px] px-3 py-1 ${
                            secondsLeft <= 60
                              ? 'bg-danger-soft text-danger border-red-400'
                              : 'bg-subtle text-ink border-borderline'
                          }`}
                        >
                          <Clock size={14} strokeWidth={2.2} />
                          <span>{formatTimer(secondsLeft)}</span>
                        </span>
                        <button
                          type="button"
                          disabled={submitting}
                          onClick={handleSubmitSprint}
                          className="btn-tactile-accent px-4 py-1.5 text-[13px]"
                        >
                          <Send size={14} strokeWidth={2.1} />
                          <span>{submitting ? 'Đang chấm...' : 'Nộp bài Sprint'}</span>
                        </button>
                      </div>
                    </div>

                    {questions.map((q, idx) => {
                      const qKey = String(q.question_id);
                      const val = answers[qKey] ?? '';
                      const bloomMeta = BLOOM_META[q.bloom_level] || BLOOM_META.UNDERSTAND;
                      const typeMeta = QUESTION_TYPES[q.question_type] || QUESTION_TYPES.MCQ;

                      return (
                        <article key={q.question_id} className="card-paper p-5 space-y-3.5">
                          <div className="flex flex-wrap items-center justify-between gap-2 text-[11.5px]">
                            <span className="font-bold text-primary">
                              Câu {idx + 1} • {q.discipline_name} (Khối {q.grade_level})
                            </span>
                            <div className="flex items-center gap-1.5">
                              <span className="px-2 py-0.5 rounded-full bg-subtle border border-borderline text-ink-secondary font-medium">
                                {typeMeta.shortLabel}
                              </span>
                              <span className={`px-2 py-0.5 rounded-full border font-semibold ${bloomMeta.badgeClass}`}>
                                {bloomMeta.shortLabel}
                              </span>
                            </div>
                          </div>

                          <MathMarkdown content={q.content} className="inline-math-md text-[14px] font-medium text-ink" />

                          {q.question_type === 'MCQ' ? (
                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                              {['A', 'B', 'C', 'D'].map((opt) => {
                                const text = q[`option_${opt.toLowerCase()}`];
                                const active = val === opt;
                                return (
                                  <button
                                    key={opt}
                                    type="button"
                                    onClick={() => setAnswers((prev) => ({ ...prev, [qKey]: opt }))}
                                    className={`choice-tactile p-3 text-left text-[13px] flex items-start gap-2.5 ${
                                      active ? 'choice-tactile-selected text-ink font-semibold' : 'text-ink-secondary'
                                    }`}
                                  >
                                    <span
                                      className={`w-6 h-6 rounded-lg flex items-center justify-center font-heading text-[12px] font-extrabold shrink-0 border-2 ${
                                        active
                                          ? 'bg-primary-solid text-white border-primary-lip'
                                          : 'bg-subtle text-primary border-borderline'
                                      }`}
                                    >
                                      {opt}
                                    </span>
                                    <MathMarkdown content={text} className="inline-math-md flex-1" />
                                  </button>
                                );
                              })}
                            </div>
                          ) : q.question_type === 'TRUE_FALSE' ? (
                            <div className="flex gap-3">
                              {[
                                { v: 'TRUE', label: 'Đúng' },
                                { v: 'FALSE', label: 'Sai' },
                              ].map((opt) => (
                                <button
                                  key={opt.v}
                                  type="button"
                                  onClick={() => setAnswers((prev) => ({ ...prev, [qKey]: opt.v }))}
                                  className={`choice-tactile px-5 py-2.5 text-[13.5px] font-heading font-extrabold ${
                                    val === opt.v ? 'choice-tactile-selected text-primary' : 'text-ink'
                                  }`}
                                >
                                  {opt.label}
                                </button>
                              ))}
                            </div>
                          ) : (
                            <div className="flex items-center gap-2 max-w-sm">
                              <input
                                type="text"
                                value={val}
                                onChange={(e) =>
                                  setAnswers((prev) => ({ ...prev, [qKey]: e.target.value }))
                                }
                                placeholder={
                                  q.question_type === 'NUMERIC'
                                    ? 'Nhập đáp số (hỗ trợ dấu phẩy, số thập phân)...'
                                    : 'Điền từ hoặc khái niệm chính xác...'
                                }
                                className="flex-1 px-3.5 py-2 rounded-[10px] border border-borderline text-[13.5px]"
                              />
                              {q.unit && (
                                <span className="text-[12.5px] font-mono text-ink-muted">{q.unit}</span>
                              )}
                            </div>
                          )}
                        </article>
                      );
                    })}
                  </div>
                )}
              </section>
            )}

            {/* TAB 2: 10 HUY HIỆU KHOA HỌC */}
            {tab === 'badges' && gamification && (
              <section className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {gamification.badges.map((b) => (
                  <div
                    key={b.code}
                    className={`card-paper p-4 flex items-start gap-3.5 ${
                      b.unlocked ? '' : 'opacity-70'
                    }`}
                  >
                    <div
                      className={`w-10 h-10 rounded-[10px] flex items-center justify-center shrink-0 ${
                        b.unlocked
                          ? 'bg-accent-soft text-accent border border-accent/30'
                          : 'bg-subtle text-ink-muted border border-borderline'
                      }`}
                    >
                      {b.unlocked ? (
                        <Award size={20} strokeWidth={1.75} />
                      ) : (
                        <Lock size={17} strokeWidth={1.75} />
                      )}
                    </div>
                    <div className="min-w-0 flex-1 space-y-1">
                      <div className="flex items-center justify-between gap-2">
                        <h3 className="font-heading text-[14.5px] font-bold text-ink">{b.title}</h3>
                        <span
                          className={`text-[11px] font-semibold px-2 py-0.5 rounded-full ${
                            b.unlocked
                              ? 'bg-success-soft text-success'
                              : 'bg-subtle text-ink-muted'
                          }`}
                        >
                          {b.unlocked ? 'Đã đạt' : 'Chưa mở'}
                        </span>
                      </div>
                      <p className="text-[12.5px] text-ink-secondary leading-relaxed">{b.desc}</p>
                    </div>
                  </div>
                ))}
              </section>
            )}

            {/* TAB 3: BẢNG XẾP HẠNG LỚP / TRƯỜNG & NHẬT KÝ XP */}
            {tab === 'leaderboard' && gamification && (
              <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
                <section className="xl:col-span-8 card-paper overflow-hidden">
                  <div className="px-5 py-4 border-b border-bordersubtle flex flex-wrap items-center justify-between gap-3">
                    <h2 className="font-heading text-[15.5px] font-bold text-ink">
                      Bảng Xếp hạng Thi đua STEM
                    </h2>
                    <div className="inline-flex p-1 rounded-[10px] bg-subtle border border-borderline text-[12px]">
                      <button
                        type="button"
                        onClick={() => setGradeScope('ALL')}
                        className={`px-3 py-1 rounded-lg font-semibold ${
                          gradeScope === 'ALL' ? 'bg-surface text-ink shadow-sm' : 'text-ink-secondary'
                        }`}
                      >
                        Toàn trường
                      </button>
                      {user?.grade_level && (
                        <button
                          type="button"
                          onClick={() => setGradeScope('MY_GRADE')}
                          className={`px-3 py-1 rounded-lg font-semibold ${
                            gradeScope === 'MY_GRADE'
                              ? 'bg-surface text-ink shadow-sm'
                              : 'text-ink-secondary'
                          }`}
                        >
                          Khối {user.grade_level}
                        </button>
                      )}
                    </div>
                  </div>

                  <div className="divide-y divide-bordersubtle">
                    {gamification.leaderboard.map((row) => (
                      <div
                        key={row.user_id}
                        className={`px-5 py-3.5 flex items-center justify-between gap-3 tabular-nums ${
                          row.is_me ? 'bg-primary-soft/60' : 'bg-surface'
                        }`}
                      >
                        <div className="flex items-center gap-3 min-w-0">
                          <span
                            className={`w-7 h-7 rounded-lg flex items-center justify-center font-mono text-[12.5px] font-bold shrink-0 ${
                              row.rank === 1
                                ? 'bg-accent text-white'
                                : row.rank === 2
                                ? 'bg-primary-soft text-primary border border-primary/30'
                                : row.rank === 3
                                ? 'bg-success-soft text-success border border-success/30'
                                : 'bg-subtle text-ink-muted'
                            }`}
                          >
                            {row.rank}
                          </span>
                          <div className="min-w-0">
                            <p className="text-[13.5px] font-semibold text-ink truncate">
                              {row.full_name}
                              {row.is_me && (
                                <span className="ml-1.5 text-[11px] font-bold text-primary">(Bạn)</span>
                              )}
                            </p>
                            <p className="text-[11.5px] text-ink-muted">
                              {row.level_title} • Khối {row.grade_level || '—'} • {row.lessons_done} bài • {row.sim_sessions} phiên Lab
                            </p>
                          </div>
                        </div>
                        <span className="font-mono text-[14px] font-bold text-accent shrink-0">
                          {row.total_xp} XP
                        </span>
                      </div>
                    ))}
                  </div>
                </section>

                <aside className="xl:col-span-4 card-paper p-5 space-y-3">
                  <h3 className="font-heading text-[14.5px] font-bold text-ink">
                    Nhật ký Điểm XP gần đây
                  </h3>
                  {gamification.recent_xp?.length > 0 ? (
                    <div className="divide-y divide-bordersubtle">
                      {gamification.recent_xp.map((ev) => (
                        <div key={ev.event_id} className="py-2.5 flex items-start justify-between gap-2 text-[12.5px]">
                          <span className="text-ink-secondary leading-snug">{ev.description}</span>
                          <span className="font-mono font-bold text-success shrink-0 tabular-nums">
                            +{ev.xp_amount}
                          </span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-[12.5px] text-ink-muted">
                      Hoàn thành bài học 5E, thí nghiệm ảo hoặc Daily Sprint để bắt đầu tích lũy XP.
                    </p>
                  )}
                </aside>
              </div>
            )}
          </>
        )}
      </div>
    </AppShell>
  );
}
