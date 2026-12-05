import React, { useEffect, useRef, useState } from 'react';
import {
  Award,
  CheckCircle2,
  Keyboard,
  Loader2,
  Mic,
  MicOff,
  Send,
  Volume2,
} from 'lucide-react';
import EmptyStateCard from '../UI/EmptyStateCard';
import StemMascot from '../UI/StemMascot';
import { useToast } from '../UI/Toast';
import { formatDateTimeVN, triggerCelebration } from '../../constants/stemConstants';
import { evaluateEnglishSpeaking, getEnglishSpeakingHistory } from '../../services/api';
import { speakText, stopSpeech } from '../../utils/speechHelper';
import {
  isSpeechRecognitionSupported,
  startSpeechRecognition,
} from '../../utils/speechRecognitionHelper';

const WORD_STATUS_CLS = {
  CORRECT:
    'bg-success-soft border-emerald-400/70 text-success',
  CLOSE:
    'bg-ai-soft border-amber-400/70 text-ai',
  MISSED:
    'bg-danger-soft border-red-400/70 text-danger',
};

export default function SpeakingCoachPanel({
  prompts = [],
  lessonId = null,
  accent = 'en-US',
  compact = false,
}) {
  const toast = useToast();
  const recHandleRef = useRef(null);
  const speechRecSupported = isSpeechRecognitionSupported();

  const [activeIdx, setActiveIdx] = useState(0);
  const [listening, setListening] = useState(false);
  const [liveTranscript, setLiveTranscript] = useState('');
  const [fallbackMode, setFallbackMode] = useState(!speechRecSupported);
  const [manualText, setManualText] = useState('');
  const [evaluating, setEvaluating] = useState(false);
  const [result, setResult] = useState(null);
  const [micError, setMicError] = useState('');
  const [history, setHistory] = useState([]);

  const activePrompt = prompts[activeIdx] || prompts[0] || null;

  const refreshHistory = () => {
    getEnglishSpeakingHistory(5)
      .then((data) => {
        setHistory(Array.isArray(data?.items) ? data.items : Array.isArray(data) ? data : []);
      })
      .catch(() => {});
  };

  useEffect(() => {
    refreshHistory();
  }, [lessonId]);

  useEffect(() => {
    setActiveIdx(0);
    setResult(null);
    setLiveTranscript('');
    setManualText('');
    setMicError('');
  }, [lessonId, prompts.length]);

  useEffect(() => {
    return () => {
      recHandleRef.current?.stop();
      stopSpeech();
    };
  }, []);

  const runEvaluation = async (spokenStr) => {
    if (!activePrompt) return;
    setEvaluating(true);
    setMicError('');
    try {
      const data = await evaluateEnglishSpeaking({
        lesson_id: lessonId,
        target_sentence: activePrompt.en,
        spoken_text: spokenStr,
        accent,
      });
      setResult(data);
      refreshHistory();
      if (Number(data.accuracy_pct) >= 75) {
        triggerCelebration();
      }
      if (data.xp_earned > 0) {
        toast.success(`Phát âm đạt ${data.accuracy_pct}%! Bạn nhận +${data.xp_earned} XP.`);
      }
    } catch (err) {
      setMicError(err.response?.data?.detail || 'Không chấm được bài luyện nói lúc này.');
    } finally {
      setEvaluating(false);
    }
  };

  const handleToggleMic = () => {
    if (listening) {
      recHandleRef.current?.stop();
      setListening(false);
      return;
    }
    stopSpeech();
    setMicError('');
    setResult(null);
    setLiveTranscript('');
    let captured = '';
    setListening(true);

    recHandleRef.current = startSpeechRecognition({
      lang: accent,
      onInterim: (text) => {
        captured = text;
        setLiveTranscript(text);
      },
      onResult: (finalText) => {
        captured = finalText;
        setLiveTranscript(finalText);
      },
      onError: (msg) => {
        setMicError(msg);
        setListening(false);
        setFallbackMode(true);
      },
      onEnd: (endedText) => {
        setListening(false);
        const textToGrade = (endedText || captured).trim();
        if (textToGrade) {
          setManualText(textToGrade);
          runEvaluation(textToGrade);
        }
      },
    });
  };

  if (!activePrompt) {
    return (
      <p className="text-[13px] text-ink-muted">
        Chưa có câu luyện nói cho bài học này.
      </p>
    );
  }

  return (
    <div className="space-y-4">
      {/* Chọn câu luyện nói */}
      {prompts.length > 1 && (
        <div className="flex flex-wrap gap-1.5">
          {prompts.map((item, idx) => (
            <button
              key={idx}
              type="button"
              onClick={() => {
                setActiveIdx(idx);
                setResult(null);
                setLiveTranscript('');
                setManualText('');
                setMicError('');
              }}
              className={`px-2.5 py-1 rounded-lg border text-[11.5px] font-semibold tabular-nums transition duration-150 ${
                idx === activeIdx
                  ? 'bg-primary-solid text-white border-primary-solid'
                  : 'bg-surface text-ink-secondary border-borderline hover:bg-subtle hover:text-ink'
              }`}
            >
              {item.tag || `Câu ${idx + 1}`}
            </button>
          ))}
        </div>
      )}

      {/* Khung câu mẫu + IPA + nút nghe chậm/chuẩn */}
      <div className="p-4 rounded-[10px] bg-subtle/60 border border-bordersubtle space-y-2.5">
        <div className="flex flex-wrap items-center justify-between gap-2 text-[11.5px]">
          <span className="font-bold uppercase tracking-wide text-primary">
            Câu mẫu cần đọc to ({accent === 'en-GB' ? 'UK' : 'US'})
          </span>
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => speakText(activePrompt.en, { lang: accent, rate: 0.75 })}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-surface border border-borderline hover:border-primary text-[11.5px] font-semibold text-ink transition duration-150"
            >
              <Volume2 size={13} strokeWidth={1.75} className="text-accent" />
              <span>Mẫu 0.75x</span>
            </button>
            <button
              type="button"
              onClick={() => speakText(activePrompt.en, { lang: accent, rate: 1.0 })}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-surface border border-borderline hover:border-primary text-[11.5px] font-semibold text-ink transition duration-150"
            >
              <Volume2 size={13} strokeWidth={1.75} className="text-primary" />
              <span>Mẫu 1.0x</span>
            </button>
          </div>
        </div>

        <p className={`font-heading font-bold text-ink leading-snug ${compact ? 'text-[15.5px]' : 'text-[17px]'}`}>
          {activePrompt.en}
        </p>
        {activePrompt.ipa && (
          <p className="font-mono text-[12px] text-primary">{activePrompt.ipa}</p>
        )}
        {activePrompt.vi && (
          <p className="text-[12.5px] text-ink-secondary">{activePrompt.vi}</p>
        )}
      </div>

      {/* Khu vực Micro ghi âm + chuyển chế độ dự phòng */}
      <div className="flex flex-wrap items-center justify-between gap-2.5">
        <button
          type="button"
          disabled={evaluating}
          onClick={handleToggleMic}
          className={
            listening
              ? 'btn-tactile-danger px-4 py-2.5 text-[13px]'
              : 'btn-tactile-accent px-4 py-2.5 text-[13px]'
          }
        >
          {listening ? (
            <>
              <MicOff size={16} strokeWidth={1.75} />
              <span>Đang nghe... Bấm để dừng</span>
            </>
          ) : (
            <>
              <Mic size={16} strokeWidth={1.75} />
              <span>Bấm để nói qua Micro</span>
            </>
          )}
        </button>

        <button
          type="button"
          onClick={() => setFallbackMode((v) => !v)}
          className="inline-flex items-center gap-1.5 px-3 py-2 rounded-[10px] border border-borderline bg-surface hover:bg-subtle text-[12px] font-semibold text-ink-secondary hover:text-ink transition duration-150"
        >
          <Keyboard size={14} strokeWidth={1.75} />
          <span>{fallbackMode ? 'Ẩn chế độ gõ dự phòng' : 'Chế độ gõ dự phòng'}</span>
        </button>
      </div>

      {listening && (
        <div className="px-3.5 py-2.5 rounded-[10px] bg-primary-soft/70 border border-primary/30 text-[12.5px] text-primary font-medium flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-danger animate-pulse shrink-0" />
          <span>{liveTranscript || 'Hãy đọc to và rõ từng từ tiếng Anh...'}</span>
        </div>
      )}

      {micError && (
        <div className="p-3 rounded-[10px] bg-ai-soft border border-amber-300 dark:border-amber-700/60 text-[12.5px] text-ink">
          {micError}
        </div>
      )}

      {/* Chế độ dự phòng thân thiện với mọi trình duyệt */}
      {fallbackMode && (
        <div className="p-3.5 rounded-[10px] bg-surface border border-borderline space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2 text-[12px]">
            <span className="font-semibold text-ink-secondary">
              Chế độ dự phòng (nhập lại câu bạn vừa đọc để chấm khớp từng từ)
            </span>
            <button
              type="button"
              onClick={() => setManualText(activePrompt.en)}
              className="text-primary font-semibold hover:underline"
            >
              Điền mẫu thử
            </button>
          </div>
          <div className="flex flex-col sm:flex-row gap-2">
            <input
              type="text"
              value={manualText}
              onChange={(e) => setManualText(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && manualText.trim() && !evaluating) {
                  e.preventDefault();
                  runEvaluation(manualText);
                }
              }}
              placeholder="Gõ lại câu bạn vừa đọc..."
              className="flex-1 px-3 py-2 rounded-[10px] border border-borderline bg-subtle focus:bg-surface text-[13px] text-ink"
            />
            <button
              type="button"
              disabled={evaluating || !manualText.trim()}
              onClick={() => runEvaluation(manualText)}
              className="btn-tactile-primary px-4 py-2 text-[12.5px]"
            >
              {evaluating ? <Loader2 size={14} className="animate-spin" /> : <Send size={14} />}
              <span>Chấm phát âm</span>
            </button>
          </div>
        </div>
      )}

      {/* Kết quả chấm phát âm mức từng từ: Xanh (CORRECT) | Vàng (CLOSE) | Đỏ (MISSED) */}
      {result && (
        <div className="card-tactile p-4 space-y-3.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-3 tabular-nums">
              <StemMascot
                size="sm"
                mood={Number(result.accuracy_pct) >= 75 ? 'cheer' : 'encourage'}
                className="shrink-0"
              />
              <div className="px-3 py-1.5 rounded-[10px] bg-primary-soft border-2 border-primary/30">
                <span className="text-[10.5px] font-bold uppercase text-primary block">Chính xác</span>
                <span className="font-heading text-[18px] font-extrabold text-ink">{result.accuracy_pct}%</span>
              </div>
              <div className="px-3 py-1.5 rounded-lg bg-subtle border border-bordersubtle">
                <span className="text-[10.5px] font-bold uppercase text-ink-muted block">Hoàn chỉnh</span>
                <span className="font-heading text-[18px] font-extrabold text-ink">{result.completeness_pct}%</span>
              </div>
            </div>

            {result.xp_earned > 0 && (
              <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-accent-soft text-accent text-[12px] font-bold tabular-nums">
                <Award size={13.5} />+{result.xp_earned} XP
              </span>
            )}
          </div>

          {/* Từng từ tô màu — bấm vào từ đỏ/vàng để nghe phát âm chậm riêng từ đó */}
          <div className="space-y-1.5">
            <p className="text-[11.5px] font-semibold text-ink-muted">
              Phân tích từng từ (bấm vào từ vàng/đỏ để nghe đọc chậm 0.75x):
            </p>
            <div className="flex flex-wrap gap-1.5">
              {(result.word_analysis || []).map((w, idx) => (
                <button
                  key={`${w.normalized}-${idx}`}
                  type="button"
                  title={w.tip || 'Phát âm chuẩn'}
                  onClick={() => speakText(w.word, { lang: accent, rate: 0.75 })}
                  className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border text-[13px] font-semibold transition duration-150 hover:opacity-85 ${
                    WORD_STATUS_CLS[w.status] || WORD_STATUS_CLS.MISSED
                  }`}
                >
                  {w.status === 'CORRECT' ? (
                    <CheckCircle2 size={12.5} strokeWidth={2} />
                  ) : (
                    <Volume2 size={12.5} strokeWidth={2} />
                  )}
                  <span>{w.word}</span>
                </button>
              ))}
            </div>
          </div>

          <p className="text-[12.5px] text-ink leading-relaxed pt-2 border-t border-bordersubtle">
            <b className="text-primary">Nhận xét: </b>
            {result.feedback_vi}
          </p>
        </div>
      )}

      {/* Lịch sử luyện nói gần đây hoặc Empty State Pando */}
      {!compact && (
        <div className="card-paper p-4 space-y-2.5">
          <div className="flex items-center justify-between text-[13px]">
            <span className="font-heading font-extrabold text-ink">
              Lịch sử luyện nói gần đây ({history.length})
            </span>
          </div>
          {history.length === 0 ? (
            <EmptyStateCard
              compact
              mood="thinking"
              title="Chưa có lịch sử luyện nói"
              description="Bấm nút thu âm giọng nói hoặc nhập câu đọc mẫu phía trên để chấm phát âm từng từ và nhận +15 XP khi đạt từ 75%."
            />
          ) : (
            <div className="divide-y divide-bordersubtle">
              {history.slice(0, 5).map((item) => (
                <div
                  key={item.attempt_id}
                  className="py-2 flex items-center justify-between gap-3 text-[12.5px]"
                >
                  <div className="min-w-0">
                    <p className="font-semibold text-ink truncate">{item.target_sentence}</p>
                    <p className="text-[11px] text-ink-muted tabular-nums">
                      {item.accent || 'en-US'} • {formatDateTimeVN(item.created_at)}
                    </p>
                  </div>
                  <span className="px-2 py-0.5 rounded-md bg-primary-soft text-primary font-mono text-[12px] font-extrabold shrink-0 tabular-nums">
                    {item.accuracy_pct}%
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
