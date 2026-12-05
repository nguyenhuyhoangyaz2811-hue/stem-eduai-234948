import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight, BookOpen, MessageSquareText, Send, Sparkles, X } from 'lucide-react';
import api from '../../services/api';
import MathMarkdown from './MathMarkdown';

const QUICK_PROMPTS = [
  'Giải thích công thức bài này bằng ví dụ đời sống',
  'Cho em 1 câu hỏi vận dụng nhanh',
  'Sai lầm hay gặp ở chủ đề này là gì?',
];

export default function StudyCompanionDrawer({
  contextType = 'GENERAL',
  contextId = null,
  contextTitle = 'Học tập STEM',
}) {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');
  const scrollRef = useRef(null);

  const loadHistory = useCallback(async () => {
    setLoadingHistory(true);
    setError('');
    try {
      const params = { context_type: contextType };
      if (contextId) params.context_id = contextId;
      const res = await api.get('/companion/history', { params });
      setMessages(Array.isArray(res.data) ? res.data : []);
    } catch {
      setMessages([]);
    } finally {
      setLoadingHistory(false);
    }
  }, [contextType, contextId]);

  useEffect(() => {
    if (open) {
      loadHistory();
    }
  }, [open, loadHistory]);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, sending]);

  const sendQuestion = async (rawText) => {
    const text = (rawText ?? input).trim();
    if (!text || sending) return;
    setSending(true);
    setError('');
    setInput('');

    const optimisticUser = {
      message_id: `tmp-u-${Date.now()}`,
      role: 'user',
      content: text,
      source: 'USER',
    };
    setMessages((prev) => [...prev, optimisticUser]);

    try {
      const res = await api.post('/companion/ask', {
        context_type: contextType,
        context_id: contextId || null,
        message: text,
      });
      setMessages((prev) => [
        ...prev,
        {
          message_id: res.data.assistant_message_id || `tmp-a-${Date.now()}`,
          role: 'assistant',
          content: res.data.reply_md,
          source: res.data.source,
          rag_source: res.data.rag_source,
          citations: Array.isArray(res.data.citations) ? res.data.citations : [],
          retrieval_ms: res.data.retrieval_ms,
        },
      ]);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không thể kết nối Trợ lý STEM lúc này.');
    } finally {
      setSending(false);
    }
  };

  return (
    <>
      {/* Nút mở gọn ở góc dưới phải (không che nội dung) */}
      {!open && (
        <button
          type="button"
          onClick={() => setOpen(true)}
          className="no-print fixed bottom-5 right-5 z-40 inline-flex items-center gap-2 px-4 py-2.5 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[13px] font-semibold shadow-lg transition duration-150"
        >
          <MessageSquareText size={16} strokeWidth={1.75} />
          <span>Hỏi Trợ lý STEM</span>
        </button>
      )}

      {/* Slide-over Drawer 400px bên phải không che mất nội dung bài học */}
      <aside
        aria-label="Trợ lý AI Hỏi–Đáp STEM"
        className={`no-print fixed inset-y-0 right-0 z-50 w-full sm:w-[400px] bg-surface border-l border-borderline shadow-xl flex flex-col transition-transform duration-200 ease-out ${
          open ? 'translate-x-0' : 'translate-x-full pointer-events-none'
        }`}
      >
        <div className="px-4 py-3.5 border-b border-borderline flex items-center justify-between gap-3 bg-subtle/50">
          <div className="min-w-0">
            <div className="flex items-center gap-1.5 text-primary">
              <Sparkles size={15} strokeWidth={1.75} />
              <h2 className="font-heading text-[14.5px] font-bold text-ink">
                Trợ lý AI Hỏi–Đáp STEM
              </h2>
            </div>
            <p className="text-[11.5px] text-ink-muted truncate mt-0.5">
              Ngữ cảnh: {contextTitle}
            </p>
          </div>
          <button
            type="button"
            onClick={() => setOpen(false)}
            aria-label="Đóng Trợ lý STEM"
            className="p-1.5 rounded-lg text-ink-muted hover:text-ink hover:bg-subtle"
          >
            <X size={17} strokeWidth={1.75} />
          </button>
        </div>

        {/* 3 gợi ý câu hỏi nhanh theo ngữ cảnh */}
        <div className="px-4 py-2.5 border-b border-bordersubtle flex flex-wrap gap-1.5 bg-surface">
          {QUICK_PROMPTS.map((q) => (
            <button
              key={q}
              type="button"
              disabled={sending}
              onClick={() => sendQuestion(q)}
              className="text-[11.5px] px-2.5 py-1 rounded-lg border border-borderline bg-subtle hover:bg-surface text-ink-secondary hover:text-primary font-medium transition duration-150 text-left"
            >
              {q}
            </button>
          ))}
        </div>

        {/* Khu vực hội thoại */}
        <div ref={scrollRef} className="flex-1 overflow-y-auto p-4 space-y-3.5">
          {loadingHistory ? (
            <div className="space-y-2.5 py-1" role="status" aria-busy="true">
              <div className="skeleton-shimmer h-10 w-4/5 rounded-[10px]" />
              <div className="skeleton-shimmer h-14 w-11/12 rounded-[10px]" />
              <div className="skeleton-shimmer h-10 w-2/3 rounded-[10px] ml-auto" />
            </div>
          ) : messages.length === 0 ? (
            <div className="p-4 rounded-[10px] bg-subtle border border-borderline space-y-1.5 text-[13px] text-ink-secondary">
              <p className="font-semibold text-ink">Chào bạn, mình là Trợ lý STEM!</p>
              <p>
                Bạn có thể bấm một trong 3 gợi ý phía trên hoặc đặt câu hỏi về công thức, hiện tượng
                thí nghiệm đang mở. Mình sẽ dẫn dắt từng bước kèm công thức KaTeX.
              </p>
            </div>
          ) : (
            messages.map((msg) => {
              const isUser = msg.role === 'user';
              return (
                <div
                  key={msg.message_id}
                  className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}
                >
                  <div
                    className={`max-w-[90%] rounded-[10px] px-3.5 py-2.5 text-[13px] ${
                      isUser
                        ? 'bg-primary-solid text-white'
                        : 'bg-subtle border border-borderline text-ink'
                    }`}
                  >
                    {isUser ? (
                      <p className="whitespace-pre-wrap">{msg.content}</p>
                    ) : (
                      <div className="space-y-2">
                        <MathMarkdown content={msg.content} className="academic-prose text-[13px]" />
                        {Array.isArray(msg.citations) && msg.citations.length > 0 && (
                          <div className="pt-2 border-t border-bordersubtle space-y-1.5">
                            <p className="inline-flex items-center gap-1 text-[10.5px] font-heading font-extrabold uppercase tracking-wide text-primary">
                              <BookOpen size={11.5} strokeWidth={2.2} />
                              <span>Nguồn trích dẫn học liệu (RAG)</span>
                            </p>
                            <div className="space-y-1.5">
                              {msg.citations.slice(0, 3).map((cit, idx) => (
                                <Link
                                  key={`${cit.source_type}-${cit.source_id}-${idx}`}
                                  to={cit.route || '/curriculum'}
                                  onClick={() => setOpen(false)}
                                  className="group flex items-start justify-between gap-2 p-2 rounded-[10px] bg-surface border-2 border-borderline hover:border-primary/60 transition duration-150"
                                >
                                  <div className="min-w-0 flex-1">
                                    <p className="text-[12px] font-heading font-bold text-ink group-hover:text-primary leading-snug line-clamp-1">
                                      {cit.title}
                                    </p>
                                    <p className="text-[10.5px] text-ink-muted truncate mt-0.5">
                                      {cit.subtitle}
                                    </p>
                                  </div>
                                  <span className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded-md bg-primary-soft text-primary font-mono text-[10px] font-bold shrink-0 tabular-nums">
                                    <span>{cit.similarity_pct}%</span>
                                    <ArrowUpRight size={10.5} strokeWidth={2.2} />
                                  </span>
                                </Link>
                              ))}
                            </div>
                          </div>
                        )}
                        {(msg.rag_source || msg.source) && (
                          <p className="text-[10px] font-mono text-ink-muted pt-1 border-t border-bordersubtle tabular-nums">
                            Nguồn: {msg.rag_source || msg.source}
                            {typeof msg.retrieval_ms === 'number' ? ` · Truy hồi ${msg.retrieval_ms} ms` : ''}
                          </p>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              );
            })
          )}
          {sending && (
            <div className="text-[12px] text-ink-muted italic">
              Trợ lý STEM đang tổng hợp lời giải...
            </div>
          )}
          {error && <p className="text-[12px] text-danger font-medium">{error}</p>}
        </div>

        {/* Ô nhập câu hỏi */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendQuestion();
          }}
          className="p-3 border-t border-borderline bg-surface flex items-center gap-2"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Đặt câu hỏi về công thức hoặc bài đang học..."
            className="flex-1 px-3 py-2 rounded-[10px] border border-borderline text-[13px] text-ink"
          />
          <button
            type="submit"
            disabled={sending || !input.trim()}
            aria-label="Gửi câu hỏi tới Trợ lý STEM"
            className="p-2.5 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover disabled:opacity-50 text-white transition duration-150"
          >
            <Send size={15} strokeWidth={1.75} />
          </button>
        </form>
      </aside>
    </>
  );
}
