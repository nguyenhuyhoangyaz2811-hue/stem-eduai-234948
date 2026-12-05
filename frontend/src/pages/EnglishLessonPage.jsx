import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Award,
  BookOpen,
  CheckCircle2,
  Clock,
  Eye,
  EyeOff,
  Headphones,
  HelpCircle,
  Lightbulb,
  Loader2,
  Mic,
  Play,
  RefreshCw,
  Send,
  Square,
  Volume2,
  XCircle,
} from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import SentenceOrderExercise from '../components/English/SentenceOrderExercise';
import SpeakingCoachPanel from '../components/English/SpeakingCoachPanel';
import MathMarkdown from '../components/UI/MathMarkdown';
import { LessonWorkspaceSkeleton } from '../components/UI/Skeleton';
import StemMascot from '../components/UI/StemMascot';
import { useToast } from '../components/UI/Toast';
import { triggerCelebration } from '../constants/stemConstants';
import {
  checkEnglishExercise,
  completeEnglishLesson,
  getEnglishLessonDetail,
  updateEnglishPreferences,
} from '../services/api';
import { isSpeechSupported, speakSequence, speakText, stopSpeech } from '../utils/speechHelper';

const EX_TYPE_META = {
  MCQ: { label: 'Trắc nghiệm 4 đáp án' },
  FILL_BLANK: { label: 'Điền từ vào chỗ trống' },
  SENTENCE_ORDER: { label: 'Sắp xếp từ thành câu' },
  LISTEN_PICK: { label: 'Luyện nghe chọn đáp án' },
};

const FORMULA_TONE_CLS = {
  primary: 'bg-primary-soft border-primary/35 text-primary',
  accent: 'bg-accent-soft border-orange-300 dark:border-orange-700/60 text-accent',
  success: 'bg-success-soft border-emerald-300 dark:border-emerald-700/60 text-success',
};

export default function EnglishLessonPage() {
  const { slug } = useParams();
  const toast = useToast();
  const cancelSeqRef = useRef(null);

  const [lesson, setLesson] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Cấu hình phát âm Web Speech API (US/UK + tốc độ 0.75x / 1.0x)
  const [accent, setAccent] = useState('en-US');
  const [rate, setRate] = useState(1.0);
  const [showViTranslation, setShowViTranslation] = useState(true);
  const [speakingDialogueIdx, setSpeakingDialogueIdx] = useState(-1);
  const [ttsNotice, setTtsNotice] = useState('');

  // Trạng thái 3 bài tập thực hành & Tab Luyện nói phát âm
  const [rightTab, setRightTab] = useState('exercises');
  const [activeExIdx, setActiveExIdx] = useState(0);
  const [answersByEx, setAnswersByEx] = useState({});
  const [resultsByEx, setResultsByEx] = useState({});
  const [showHintByEx, setShowHintByEx] = useState({});
  const [checkingId, setCheckingId] = useState(null);
  const [completing, setCompleting] = useState(false);

  const speechReady = isSpeechSupported();

  const stopAllAudio = useCallback(() => {
    if (cancelSeqRef.current) {
      cancelSeqRef.current();
      cancelSeqRef.current = null;
    }
    stopSpeech();
    setSpeakingDialogueIdx(-1);
  }, []);

  useEffect(() => () => stopAllAudio(), [stopAllAudio]);

  const loadLesson = useCallback(async () => {
    stopAllAudio();
    setLoading(true);
    setError('');
    setActiveExIdx(0);
    setAnswersByEx({});
    setResultsByEx({});
    setShowHintByEx({});
    try {
      const data = await getEnglishLessonDetail(slug);
      setLesson(data);
      if (data.accent) setAccent(data.accent);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không tải được bài học Tiếng Anh.');
    } finally {
      setLoading(false);
    }
  }, [slug, stopAllAudio]);

  useEffect(() => {
    loadLesson();
  }, [loadLesson]);

  const handleSpeak = (text, customRate = rate) => {
    stopAllAudio();
    const ok = speakText(text, {
      lang: accent,
      rate: customRate,
      onError: (msg) => setTtsNotice(msg),
    });
    if (ok) setTtsNotice('');
  };

  const handlePlayDialogueAll = () => {
    if (speakingDialogueIdx >= 0) {
      stopAllAudio();
      return;
    }
    const lines = (lesson?.dialogue || []).map((d) => d.en);
    if (lines.length === 0) return;
    if (!speechReady) {
      setTtsNotice('Trình duyệt hiện không hỗ trợ đọc tự động (Web Speech API).');
      return;
    }
    setTtsNotice('');
    cancelSeqRef.current = speakSequence(lines, {
      lang: accent,
      rate,
      onIndexChange: (idx) => setSpeakingDialogueIdx(idx),
      onEnd: () => {
        cancelSeqRef.current = null;
        setSpeakingDialogueIdx(-1);
      },
    });
  };

  const handleSwitchAccent = (nextAccent) => {
    setAccent(nextAccent);
    updateEnglishPreferences({ accent: nextAccent }).catch(() => {});
  };

  const exercises = lesson?.exercises || [];
  const speakingPrompts = [
    ...(lesson?.dialogue || []).map((d, idx) => ({
      tag: `Hội thoại ${idx + 1}`,
      en: d.en,
      vi: d.vi,
    })),
    ...(lesson?.vocab || []).slice(0, 2).map((v) => ({
      tag: `Ví dụ: ${v.word}`,
      en: v.example_en,
      vi: v.example_vi,
      ipa: v.ipa,
    })),
  ];
  const activeEx = exercises[activeExIdx] || null;
  const activeResult = activeEx ? resultsByEx[activeEx.exercise_id] : null;
  const activeAnswer = activeEx ? answersByEx[activeEx.exercise_id] : '';
  const showHint = activeEx ? Boolean(showHintByEx[activeEx.exercise_id]) : false;

  const handleCheck = async () => {
    if (!activeEx) return;
    const eid = activeEx.exercise_id;
    setCheckingId(eid);
    try {
      const payloadAnswer =
        activeEx.exercise_type === 'SENTENCE_ORDER'
          ? Array.isArray(activeAnswer)
            ? activeAnswer
            : []
          : String(activeAnswer || '');
      const data = await checkEnglishExercise(eid, payloadAnswer);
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
        toast.success(data.xp_earned > 0 ? `Chính xác! +${data.xp_earned} XP.` : 'Chính xác!');
      }
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Lỗi khi chấm đáp án.');
    } finally {
      setCheckingId(null);
    }
  };

  const handleCompleteLesson = async () => {
    if (!lesson || completing) return;
    setCompleting(true);
    try {
      const data = await completeEnglishLesson(lesson.slug);
      setLesson((prev) => (prev ? { ...prev, is_completed: true } : prev));
      triggerCelebration();
      toast.success(
        data.xp_earned > 0
          ? `Hoàn thành bài học Tiếng Anh! Bạn nhận +${data.xp_earned} XP.`
          : 'Bài học này đã được đánh dấu hoàn thành.'
      );
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Chưa cập nhật được trạng thái hoàn thành.');
    } finally {
      setCompleting(false);
    }
  };

  return (
    <AppShell title={lesson ? lesson.title : 'Bài học Tiếng Anh'}>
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
          {/* Thanh tiêu đề bài học + Bộ điều khiển Giọng đọc US/UK & Tốc độ 0.75x / 1.0x */}
          <section className="card-paper p-5 space-y-4">
            <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-4">
              <div className="space-y-2 min-w-0">
                <div className="flex flex-wrap items-center gap-2 text-[12px]">
                  <Link
                    to="/english"
                    className="inline-flex items-center gap-1 font-semibold text-primary hover:underline"
                  >
                    <ArrowLeft size={14} strokeWidth={1.75} />
                    <span>English Studio</span>
                  </Link>
                  <span className="text-ink-muted">•</span>
                  <span className="px-2 py-0.5 rounded-full bg-primary-soft text-primary font-mono font-bold">
                    CEFR {lesson.cefr_level}
                  </span>
                  {lesson.grade_number && (
                    <span className="px-2 py-0.5 rounded-full bg-subtle border border-borderline text-ink-secondary font-semibold tabular-nums">
                      Lớp {lesson.grade_number}
                    </span>
                  )}
                  {lesson.cert_code && (
                    <span className="px-2 py-0.5 rounded-full bg-accent-soft text-accent font-bold">
                      {lesson.cert_code}
                    </span>
                  )}
                  <span className="inline-flex items-center gap-1 text-ink-muted tabular-nums">
                    <Clock size={13} strokeWidth={1.75} />
                    <span>{lesson.duration_min} phút</span>
                  </span>
                </div>

                <h2 className="font-heading text-[21px] md:text-[23px] font-extrabold text-ink leading-snug">
                  {lesson.title}
                </h2>
                <p className="text-[13.5px] text-ink-secondary leading-relaxed">{lesson.summary}</p>
              </div>

              <button
                type="button"
                disabled={completing}
                onClick={handleCompleteLesson}
                className={
                  lesson.is_completed
                    ? 'btn-tactile-success shrink-0 px-4 py-2.5 text-[13px]'
                    : 'btn-tactile-primary shrink-0 px-4 py-2.5 text-[13px]'
                }
              >
                {completing ? (
                  <Loader2 size={15} className="animate-spin" />
                ) : (
                  <CheckCircle2 size={15.5} strokeWidth={2} />
                )}
                <span>{lesson.is_completed ? 'Đã hoàn thành bài học' : 'Đánh dấu hoàn thành (+25 XP)'}</span>
              </button>
            </div>

            {/* Thanh điều khiển giọng phát âm US / UK & tốc độ */}
            <div className="pt-3 border-t border-bordersubtle flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-3 text-[12px]">
                <span className="inline-flex items-center gap-1.5 font-semibold text-ink">
                  <Volume2 size={15} strokeWidth={1.75} className="text-primary" />
                  <span>Giọng phát âm:</span>
                </span>
                <div className="inline-flex p-0.5 rounded-[10px] bg-subtle border border-borderline">
                  {[
                    { code: 'en-US', label: 'Anh – Mỹ (US)' },
                    { code: 'en-GB', label: 'Anh – Anh (UK)' },
                  ].map((ac) => (
                    <button
                      key={ac.code}
                      type="button"
                      onClick={() => handleSwitchAccent(ac.code)}
                      className={`px-2.5 py-1 rounded-lg font-semibold transition duration-150 ${
                        accent === ac.code ? 'bg-surface text-primary shadow-sm' : 'text-ink-secondary hover:text-ink'
                      }`}
                    >
                      {ac.label}
                    </button>
                  ))}
                </div>

                <div className="inline-flex p-0.5 rounded-[10px] bg-subtle border border-borderline tabular-nums">
                  {[
                    { val: 0.75, label: 'Chậm 0.75x' },
                    { val: 1.0, label: 'Chuẩn 1.0x' },
                  ].map((sp) => (
                    <button
                      key={sp.val}
                      type="button"
                      onClick={() => setRate(sp.val)}
                      className={`px-2.5 py-1 rounded-lg font-semibold transition duration-150 ${
                        rate === sp.val ? 'bg-surface text-primary shadow-sm' : 'text-ink-secondary hover:text-ink'
                      }`}
                    >
                      {sp.label}
                    </button>
                  ))}
                </div>
              </div>

              {(!speechReady || ttsNotice) && (
                <span className="text-[12px] text-ink-muted">
                  {ttsNotice || 'Trình duyệt không hỗ trợ Web Speech API — hãy luyện đọc theo phiên âm IPA.'}
                </span>
              )}
            </div>
          </section>

          {/* Bố cục 2 cột thoáng sạch: Trái (7/12 Từ vựng, Công thức, Hội thoại) | Phải (5/12 3 Bài tập) */}
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
            {/* CỘT TRÁI */}
            <div className="xl:col-span-7 space-y-5">
              {/* 1. Từ vựng Cốt lõi có Phát âm & IPA */}
              <section className="card-paper p-5 space-y-3.5">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="font-heading text-[16px] font-bold text-ink">
                    1. Từ vựng Cốt lõi &amp; Phiên âm IPA
                  </h3>
                  <span className="text-[12px] text-ink-muted tabular-nums">
                    {lesson.vocab?.length || 0} từ trọng tâm
                  </span>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {(lesson.vocab || []).map((v, idx) => (
                    <div
                      key={idx}
                      className="p-3.5 rounded-[10px] bg-subtle/50 border border-bordersubtle flex flex-col justify-between gap-2.5"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div className="min-w-0">
                          <div className="flex flex-wrap items-baseline gap-1.5">
                            <span className="font-heading text-[15px] font-bold text-ink">{v.word}</span>
                            <span className="text-[11px] font-semibold px-1.5 py-0.2 rounded bg-surface border border-borderline text-ink-muted">
                              {v.pos}
                            </span>
                          </div>
                          <p className="font-mono text-[12px] text-primary mt-0.5">{v.ipa}</p>
                        </div>
                        <button
                          type="button"
                          onClick={() => handleSpeak(v.word)}
                          aria-label={`Nghe phát âm từ ${v.word}`}
                          title="Nghe phát âm từ này"
                          className="p-1.5 rounded-lg bg-surface border border-borderline text-primary hover:bg-primary-soft transition duration-150 shrink-0"
                        >
                          <Volume2 size={15} strokeWidth={1.75} />
                        </button>
                      </div>

                      <p className="text-[13px] font-semibold text-ink">{v.meaning}</p>

                      <div className="pt-2 border-t border-bordersubtle space-y-0.5 text-[12px]">
                        <div className="flex items-start justify-between gap-2">
                          <p className="text-ink font-medium leading-snug">{v.example_en}</p>
                          <button
                            type="button"
                            onClick={() => handleSpeak(v.example_en)}
                            aria-label="Nghe câu ví dụ"
                            title="Nghe cả câu ví dụ"
                            className="p-1 rounded text-ink-muted hover:text-primary shrink-0"
                          >
                            <Volume2 size={13.5} strokeWidth={1.75} />
                          </button>
                        </div>
                        <p className="text-ink-secondary">{v.example_vi}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </section>

              {/* 2. Công thức Cấu trúc Khối màu + Giải thích + Lỗi người Việt hay mắc */}
              <section className="card-paper p-5 space-y-4">
                <h3 className="font-heading text-[16px] font-bold text-ink">
                  2. Công thức Cấu trúc &amp; Bản chất Ngữ pháp
                </h3>

                {lesson.formula?.length > 0 && (
                  <div className="flex flex-wrap items-center gap-2">
                    {lesson.formula.map((blk, i) => (
                      <React.Fragment key={i}>
                        <div
                          className={`px-3 py-2 rounded-[10px] border space-y-0.5 ${
                            FORMULA_TONE_CLS[blk.tone] || FORMULA_TONE_CLS.primary
                          }`}
                        >
                          <p className="text-[10.5px] font-bold uppercase tracking-wide opacity-80">{blk.label}</p>
                          <p className="font-heading text-[13.5px] font-bold text-ink">{blk.value}</p>
                        </div>
                        {i < lesson.formula.length - 1 && (
                          <span className="font-bold text-ink-muted text-[15px]">+</span>
                        )}
                      </React.Fragment>
                    ))}
                  </div>
                )}

                <div className="academic-prose text-[14px] leading-relaxed">
                  <MathMarkdown content={lesson.grammar_md} />
                </div>

                {/* Khối Lỗi người Việt hay mắc (Sai vs Đúng) */}
                {lesson.common_mistakes?.length > 0 && (
                  <div className="pt-3 border-t border-bordersubtle space-y-2.5">
                    <p className="inline-flex items-center gap-1.5 font-heading text-[14px] font-bold text-accent">
                      <AlertTriangle size={15.5} strokeWidth={1.75} />
                      <span>Lỗi người Việt hay mắc (Common Pitfalls)</span>
                    </p>
                    <div className="space-y-2.5">
                      {lesson.common_mistakes.map((m, idx) => (
                        <div
                          key={idx}
                          className="p-3.5 rounded-[10px] bg-subtle/50 border border-bordersubtle space-y-2 text-[13px]"
                        >
                          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                            <div className="p-2.5 rounded-lg bg-danger-soft/70 border border-red-300 dark:border-red-800">
                              <span className="text-[11px] font-bold uppercase text-danger block">Sai (✗)</span>
                              <span className="font-medium text-ink line-through decoration-danger/70">{m.wrong}</span>
                            </div>
                            <div className="p-2.5 rounded-lg bg-success-soft/70 border border-emerald-300 dark:border-emerald-700/60">
                              <span className="text-[11px] font-bold uppercase text-success block">Đúng (✓)</span>
                              <span className="font-semibold text-ink">{m.right}</span>
                            </div>
                          </div>
                          <p className="text-[12.5px] text-ink-secondary leading-relaxed">
                            <b className="text-ink">Lý do: </b>
                            {m.reason}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </section>

              {/* 3. Hội thoại Thực tế / Đoạn đọc mẫu song ngữ */}
              <section className="card-paper overflow-hidden">
                <div className="px-5 py-3.5 bg-subtle border-b border-borderline flex flex-wrap items-center justify-between gap-2">
                  <h3 className="font-heading text-[15px] font-bold text-ink">
                    3. Hội thoại Thực tế / Đoạn đọc mẫu
                  </h3>
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setShowViTranslation((v) => !v)}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-borderline bg-surface hover:bg-subtle text-[12px] font-semibold text-ink-secondary hover:text-ink"
                    >
                      {showViTranslation ? <EyeOff size={13.5} /> : <Eye size={13.5} />}
                      <span>{showViTranslation ? 'Ẩn dịch Việt' : 'Hiện dịch Việt'}</span>
                    </button>
                    <button
                      type="button"
                      onClick={handlePlayDialogueAll}
                      className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-primary-solid hover:bg-primary-solidhover text-white text-[12px] font-semibold transition duration-150"
                    >
                      {speakingDialogueIdx >= 0 ? (
                        <>
                          <Square size={12.5} fill="currentColor" />
                          <span>Dừng nghe</span>
                        </>
                      ) : (
                        <>
                          <Play size={12.5} fill="currentColor" />
                          <span>Nghe cả đoạn</span>
                        </>
                      )}
                    </button>
                  </div>
                </div>

                <div className="divide-y divide-bordersubtle">
                  {(lesson.dialogue || []).map((line, idx) => {
                    const isSpeaking = speakingDialogueIdx === idx;
                    return (
                      <div
                        key={idx}
                        className={`px-5 py-3.5 flex items-start justify-between gap-3 transition-colors duration-150 ${
                          isSpeaking ? 'bg-primary-soft/60' : 'bg-surface'
                        }`}
                      >
                        <div className="space-y-1 min-w-0 flex-1">
                          <span className="text-[11px] font-bold uppercase tracking-wide text-primary">
                            {line.speaker}
                          </span>
                          <p className="text-[14px] font-semibold text-ink leading-snug">{line.en}</p>
                          {showViTranslation && (
                            <p className="text-[12.5px] text-ink-secondary leading-snug">{line.vi}</p>
                          )}
                        </div>
                        <button
                          type="button"
                          onClick={() => handleSpeak(line.en)}
                          aria-label={`Nghe câu của ${line.speaker}`}
                          className="p-2 rounded-lg border border-borderline bg-subtle hover:bg-primary-soft text-primary shrink-0 transition duration-150"
                        >
                          <Volume2 size={15} strokeWidth={1.75} />
                        </button>
                      </div>
                    );
                  })}
                </div>
              </section>

              {/* Điều hướng bài trước / bài kế tiếp */}
              <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                {lesson.prev_lesson ? (
                  <Link
                    to={`/english/lessons/${lesson.prev_lesson.slug}`}
                    className="inline-flex items-center gap-2 px-3.5 py-2 rounded-[10px] border border-borderline bg-surface hover:bg-subtle text-[13px] font-semibold text-ink"
                  >
                    <ArrowLeft size={14.5} />
                    <span>Bài trước</span>
                  </Link>
                ) : (
                  <span />
                )}
                {lesson.next_lesson && (
                  <Link
                    to={`/english/lessons/${lesson.next_lesson.slug}`}
                    className="inline-flex items-center gap-2 px-4 py-2 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[13px] font-semibold"
                  >
                    <span>Tiếp theo: {lesson.next_lesson.title}</span>
                    <ArrowRight size={14.5} />
                  </Link>
                )}
              </div>
            </div>

            {/* CỘT PHẢI: 3 BÀI TẬP THỰC HÀNH & TAB LUYỆN NÓI CHẤM PHÁT ÂM */}
            <aside className="xl:col-span-5 xl:sticky xl:top-[72px]">
              <section className="card-paper overflow-hidden">
                <div className="px-4 py-3 bg-subtle border-b border-borderline space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="inline-flex p-0.5 rounded-[10px] bg-surface border border-borderline">
                      <button
                        type="button"
                        onClick={() => setRightTab('exercises')}
                        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[12px] font-semibold transition duration-150 ${
                          rightTab === 'exercises'
                            ? 'bg-primary-solid text-white'
                            : 'text-ink-secondary hover:text-ink'
                        }`}
                      >
                        <BookOpen size={13.5} strokeWidth={1.75} />
                        <span>Bài tập ({exercises.length})</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => setRightTab('speaking')}
                        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[12px] font-semibold transition duration-150 ${
                          rightTab === 'speaking'
                            ? 'bg-accent-solid text-white'
                            : 'text-ink-secondary hover:text-ink'
                        }`}
                      >
                        <Mic size={13.5} strokeWidth={1.75} />
                        <span>Luyện nói &amp; Phát âm</span>
                      </button>
                    </div>
                    <span className="text-[12px] font-mono font-semibold text-ink-muted tabular-nums">
                      {lesson.solved_exercise_ids?.length || 0}/{exercises.length} đạt
                    </span>
                  </div>

                  {rightTab === 'exercises' && (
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
                            <span>Bài {idx + 1}</span>
                          </button>
                        );
                      })}
                    </div>
                  )}
                </div>

                {rightTab === 'speaking' && (
                  <div className="p-4 md:p-5">
                    <SpeakingCoachPanel
                      prompts={speakingPrompts}
                      lessonId={lesson.lesson_id}
                      accent={accent}
                      compact
                    />
                  </div>
                )}

                {rightTab === 'exercises' && activeEx && (
                  <div className="p-4 md:p-5 space-y-4">
                    <div className="flex items-center justify-between gap-2">
                      <span className="px-2.5 py-0.5 rounded-full bg-primary-soft text-primary text-[11.5px] font-bold">
                        {EX_TYPE_META[activeEx.exercise_type]?.label || activeEx.exercise_type}
                      </span>
                      <span className="text-[11.5px] font-mono font-semibold text-accent tabular-nums">
                        +15 XP khi đúng
                      </span>
                    </div>

                    <div className="text-[13.5px] text-ink leading-relaxed">
                      <MathMarkdown content={activeEx.prompt_text} />
                    </div>

                    {/* Khung phát âm thanh cho LISTEN_PICK (tuyệt đối không lộ transcript trước khi chấm) */}
                    {activeEx.exercise_type === 'LISTEN_PICK' && (
                      <div className="p-4 rounded-[10px] bg-subtle border border-borderline space-y-2.5">
                        <div className="flex items-center gap-2 text-[12.5px] font-semibold text-ink">
                          <Headphones size={16} strokeWidth={1.75} className="text-primary" />
                          <span>Bấm nghe đoạn âm thanh rồi chọn đáp án đúng bên dưới</span>
                        </div>
                        <div className="flex flex-wrap gap-2">
                          <button
                            type="button"
                            onClick={() => handleSpeak(activeEx.tts_payload || '', 1.0)}
                            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[12.5px] font-semibold"
                          >
                            <Volume2 size={15} strokeWidth={1.75} />
                            <span>Nghe chuẩn (1.0x)</span>
                          </button>
                          <button
                            type="button"
                            onClick={() => handleSpeak(activeEx.tts_payload || '', 0.75)}
                            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-[10px] border border-borderline bg-surface hover:bg-subtle text-ink text-[12.5px] font-semibold"
                          >
                            <Volume2 size={15} strokeWidth={1.75} className="text-accent" />
                            <span>Nghe chậm (0.75x)</span>
                          </button>
                        </div>
                      </div>
                    )}

                    {/* Các phương án chọn cho MCQ và LISTEN_PICK */}
                    {(activeEx.exercise_type === 'MCQ' || activeEx.exercise_type === 'LISTEN_PICK') && (
                      <div className="space-y-2.5">
                        {(activeEx.options || []).map((opt) => {
                          const picked = activeAnswer === opt;
                          return (
                            <button
                              key={opt}
                              type="button"
                              onClick={() =>
                                setAnswersByEx((prev) => ({ ...prev, [activeEx.exercise_id]: opt }))
                              }
                              className={`choice-tactile w-full text-left px-3.5 py-2.5 text-[13.5px] font-medium ${
                                picked ? 'choice-tactile-selected text-primary font-semibold' : 'text-ink'
                              }`}
                            >
                              {opt}
                            </button>
                          );
                        })}
                      </div>
                    )}

                    {/* Ô điền từ FILL_BLANK */}
                    {activeEx.exercise_type === 'FILL_BLANK' && (
                      <div className="space-y-1.5">
                        <label
                          htmlFor="english-fill-input"
                          className="text-[12px] font-semibold text-ink-secondary"
                        >
                          Nhập từ / cụm từ cần điền (chấp nhận viết tắt tương đương như don&apos;t / do not)
                        </label>
                        <input
                          id="english-fill-input"
                          type="text"
                          value={String(activeAnswer || '')}
                          onChange={(e) =>
                            setAnswersByEx((prev) => ({ ...prev, [activeEx.exercise_id]: e.target.value }))
                          }
                          onKeyDown={(e) => {
                            if (e.key === 'Enter' && !checkingId) {
                              e.preventDefault();
                              handleCheck();
                            }
                          }}
                          placeholder="Gõ đáp án Tiếng Anh của bạn..."
                          className="w-full px-3.5 py-2.5 rounded-[10px] border border-borderline bg-surface text-[13.5px] text-ink"
                        />
                      </div>
                    )}

                    {/* Khung sắp xếp từ SENTENCE_ORDER */}
                    {activeEx.exercise_type === 'SENTENCE_ORDER' && (
                      <SentenceOrderExercise
                        words={activeEx.options || []}
                        exerciseKey={activeEx.exercise_id}
                        onChange={(selectedWords) =>
                          setAnswersByEx((prev) => ({ ...prev, [activeEx.exercise_id]: selectedWords }))
                        }
                      />
                    )}

                    {/* Gợi ý trước khi nộp */}
                    {activeEx.hint_text && (
                      <div className="space-y-2">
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
                          <span>{showHint ? 'Ẩn gợi ý' : 'Xem gợi ý nhanh'}</span>
                        </button>
                        {showHint && (
                          <div className="p-3 rounded-[10px] bg-ai-soft border border-amber-300 dark:border-amber-700/60 text-[12.5px] text-ink">
                            <span className="font-semibold text-ai">Gợi ý: </span>
                            {activeEx.hint_text}
                          </div>
                        )}
                      </div>
                    )}

                    <button
                      type="button"
                      disabled={checkingId === activeEx.exercise_id}
                      onClick={handleCheck}
                      className="btn-tactile-primary w-full py-2.5 text-[13.5px]"
                    >
                      {checkingId === activeEx.exercise_id ? (
                        <Loader2 size={15} className="animate-spin" />
                      ) : (
                        <Send size={15} strokeWidth={2.1} />
                      )}
                      <span>{checkingId === activeEx.exercise_id ? 'Đang kiểm tra...' : 'Kiểm tra đáp án'}</span>
                    </button>

                    {/* Phản hồi giải thích chi tiết bằng tiếng Việt + Gấu trúc Pando */}
                    {activeResult && (
                      <div
                        className={`p-4 rounded-[14px] border-2 space-y-2.5 ${
                          activeResult.is_correct
                            ? 'bg-success-soft/70 border-emerald-400 dark:border-emerald-700/70'
                            : 'bg-danger-soft/70 border-red-300 dark:border-red-800'
                        }`}
                      >
                        <div className="flex items-center gap-2.5">
                          <StemMascot
                            size="sm"
                            mood={activeResult.is_correct ? 'cheer' : 'encourage'}
                            className="shrink-0"
                          />
                          <span
                            className={`font-heading text-[14px] font-extrabold ${
                              activeResult.is_correct ? 'text-success' : 'text-danger'
                            }`}
                          >
                            {activeResult.is_correct
                              ? 'Tuyệt vời! Bạn trả lời chính xác.'
                              : 'Chưa chuẩn lắm — xem giải thích bên dưới để nhớ lâu nhé!'}
                          </span>
                        </div>
                        <div className="flex items-center justify-between gap-2">
                          <span
                            className={`inline-flex items-center gap-1.5 font-heading text-[14px] font-bold ${
                              activeResult.is_correct ? 'text-success' : 'text-danger'
                            }`}
                          >
                            {activeResult.is_correct ? <CheckCircle2 size={17} /> : <XCircle size={17} />}
                            <span>{activeResult.is_correct ? 'Chính xác!' : 'Chưa chính xác'}</span>
                          </span>
                          {activeResult.xp_earned > 0 && (
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-accent-soft text-accent text-[11.5px] font-bold tabular-nums">
                              <Award size={12.5} />+{activeResult.xp_earned} XP
                            </span>
                          )}
                        </div>

                        <p className="text-[12.5px] text-ink">{activeResult.feedback}</p>

                        <div className="p-2.5 rounded-lg bg-surface border border-borderline text-[12.5px]">
                          <span className="text-ink-muted font-semibold">Đáp án chuẩn: </span>
                          <span className="font-bold text-primary">{activeResult.correct_answer}</span>
                        </div>

                        {activeResult.audio_transcript && (
                          <div className="p-2.5 rounded-lg bg-surface border border-borderline text-[12px] space-y-0.5">
                            <span className="text-ink-muted font-semibold block">Nội dung câu vừa nghe:</span>
                            <span className="italic text-ink">{activeResult.audio_transcript}</span>
                          </div>
                        )}

                        <div className="space-y-1.5 pt-1 border-t border-bordersubtle text-[12.5px] leading-relaxed">
                          <p className="text-ink">
                            <b className="text-primary">Tại sao chọn đáp án này? </b>
                            {activeResult.why_correct}
                          </p>
                          <p className="inline-flex items-start gap-1.5 text-ink">
                            <Lightbulb size={14} className="text-ai shrink-0 mt-0.5" />
                            <span>
                              <b className="text-ai">Mẹo ghi nhớ: </b>
                              {activeResult.grammar_tip}
                            </span>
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
