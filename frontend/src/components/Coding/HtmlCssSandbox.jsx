import React, { useEffect, useMemo, useState } from 'react';
import { CheckCircle2, Eye, HelpCircle, Loader2, RotateCcw, Send } from 'lucide-react';

/**
 * Làm sạch mã xem trước ngay tại client: gỡ <script>, thẻ nhúng, sự kiện on* và javascript: URI.
 * Kết hợp thuộc tính sandbox="" (trống) trên <iframe> chặn 100% thực thi JS và truy cập trang cha.
 */
function stripUnsafePreview(raw) {
  return String(raw || '')
    .replace(/<\s*script\b[^>]*>[\s\S]*?<\s*\/\s*script\s*>/gi, '')
    .replace(/<\s*\/?\s*(script|iframe|object|embed|form)\b[^>]*>/gi, '')
    .replace(/\bon[a-z]+\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)/gi, '')
    .replace(/(?:javascript|vbscript)\s*:/gi, '');
}

export default function HtmlCssSandbox({
  lessonStarterHtml = '',
  lessonStarterCss = '',
  exercise,
  onSubmitCheck,
  checking = false,
}) {
  // Xác định starter HTML & CSS phù hợp với từng bài tập
  const initialHtml = useMemo(() => {
    const sc = exercise?.starter_code || '';
    if (sc.trim().startsWith('<')) return sc;
    return lessonStarterHtml || '<div class="box">\n  <h1>Xin chào</h1>\n</div>';
  }, [exercise, lessonStarterHtml]);

  const initialCss = useMemo(() => {
    const sc = exercise?.starter_code || '';
    if (sc && !sc.trim().startsWith('<')) return sc;
    return lessonStarterCss || 'body { font-family: system-ui, sans-serif; padding: 14px; }';
  }, [exercise, lessonStarterCss]);

  const [htmlCode, setHtmlCode] = useState(initialHtml);
  const [cssCode, setCssCode] = useState(initialCss);
  const [activeEditorTab, setActiveEditorTab] = useState(() =>
    (exercise?.starter_code || '').trim().startsWith('<') ? 'html' : 'css'
  );
  const [showHint, setShowHint] = useState(false);

  useEffect(() => {
    setHtmlCode(initialHtml);
    setCssCode(initialCss);
    setActiveEditorTab((exercise?.starter_code || '').trim().startsWith('<') ? 'html' : 'css');
    setShowHint(false);
  }, [exercise?.exercise_id, initialHtml, initialCss, exercise?.starter_code]);

  const previewDoc = useMemo(() => {
    const safeHtml = stripUnsafePreview(htmlCode);
    const safeCss = stripUnsafePreview(cssCode);
    return `<!doctype html><html lang="vi"><head><meta charset="utf-8"><style>*{box-sizing:border-box}body{margin:0;padding:12px;font-family:system-ui,sans-serif;color:#14151A;background:#F7F6F2}${safeCss}</style></head><body>${safeHtml}</body></html>`;
  }, [htmlCode, cssCode]);

  const handleReset = () => {
    setHtmlCode(initialHtml);
    setCssCode(initialCss);
  };

  return (
    <div className="space-y-3.5">
      {/* Tiêu chí cần đạt (không lộ đáp án chi tiết) */}
      {exercise?.check_labels?.length > 0 && (
        <div className="p-3 rounded-[10px] bg-subtle/70 border border-bordersubtle space-y-1.5">
          <p className="text-[11.5px] font-bold uppercase tracking-wide text-ink-muted">
            Tiêu chí bài tập cần đạt
          </p>
          <ul className="space-y-1 text-[12.5px] text-ink-secondary">
            {exercise.check_labels.map((lbl, idx) => (
              <li key={idx} className="flex items-start gap-1.5">
                <CheckCircle2 size={13.5} strokeWidth={1.75} className="text-primary shrink-0 mt-0.5" />
                <span>{lbl}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Thanh chuyển tab soạn thảo HTML / CSS + Khôi phục + Gợi ý */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="inline-flex p-0.5 rounded-[10px] bg-subtle border border-borderline">
          <button
            type="button"
            onClick={() => setActiveEditorTab('html')}
            className={`px-3 py-1 rounded-lg text-[12px] font-semibold transition duration-150 ${
              activeEditorTab === 'html' ? 'bg-surface text-primary shadow-sm' : 'text-ink-secondary hover:text-ink'
            }`}
          >
            HTML ({htmlCode.split('\n').length} dòng)
          </button>
          <button
            type="button"
            onClick={() => setActiveEditorTab('css')}
            className={`px-3 py-1 rounded-lg text-[12px] font-semibold transition duration-150 ${
              activeEditorTab === 'css' ? 'bg-surface text-primary shadow-sm' : 'text-ink-secondary hover:text-ink'
            }`}
          >
            CSS ({cssCode.split('\n').length} dòng)
          </button>
        </div>

        <div className="flex items-center gap-1.5">
          {exercise?.hint_text && (
            <button
              type="button"
              onClick={() => setShowHint((v) => !v)}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-borderline bg-surface hover:bg-subtle text-[12px] font-semibold text-ink-secondary hover:text-ink transition duration-150"
            >
              <HelpCircle size={13.5} strokeWidth={1.75} />
              <span>{showHint ? 'Ẩn gợi ý' : 'Xem gợi ý'}</span>
            </button>
          )}
          <button
            type="button"
            onClick={handleReset}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-borderline bg-surface hover:bg-subtle text-[12px] font-semibold text-ink-secondary hover:text-ink transition duration-150"
          >
            <RotateCcw size={13} strokeWidth={1.75} />
            <span>Khôi phục</span>
          </button>
        </div>
      </div>

      {showHint && exercise?.hint_text && (
        <div className="p-3 rounded-[10px] bg-ai-soft border border-amber-300 dark:border-amber-700/60 text-[12.5px] text-ink">
          <span className="font-semibold text-ai">Gợi ý: </span>
          {exercise.hint_text}
        </div>
      )}

      {/* Ô gõ mã HTML / CSS font monospace */}
      {activeEditorTab === 'html' ? (
        <textarea
          aria-label="Trình soạn thảo mã HTML"
          rows={7}
          spellCheck={false}
          value={htmlCode}
          onChange={(e) => setHtmlCode(e.target.value)}
          className="w-full rounded-[10px] border border-borderline bg-canvas p-3 font-mono text-[12.5px] leading-relaxed text-ink resize-y"
        />
      ) : (
        <textarea
          aria-label="Trình soạn thảo mã CSS"
          rows={7}
          spellCheck={false}
          value={cssCode}
          onChange={(e) => setCssCode(e.target.value)}
          className="w-full rounded-[10px] border border-borderline bg-canvas p-3 font-mono text-[12.5px] leading-relaxed text-ink resize-y"
        />
      )}

      {/* Khung Xem trước trực tiếp an toàn tuyệt đối bằng sandbox="" */}
      <div className="rounded-[10px] border border-borderline overflow-hidden bg-surface">
        <div className="px-3 py-2 bg-subtle border-b border-bordersubtle flex items-center justify-between text-[11.5px] text-ink-secondary">
          <span className="inline-flex items-center gap-1.5 font-semibold text-ink">
            <Eye size={13.5} strokeWidth={1.75} className="text-primary" />
            <span>Xem trước trực tiếp (HTML &amp; CSS thuần)</span>
          </span>
          <span className="font-mono text-[10.5px] text-ink-muted">sandbox an toàn</span>
        </div>
        <iframe
          title="Xem trước giao diện HTML và CSS"
          sandbox=""
          srcDoc={previewDoc}
          className="w-full h-48 bg-[#F7F6F2] block border-0"
        />
      </div>

      <button
        type="button"
        disabled={checking}
        onClick={() => onSubmitCheck({ html_code: htmlCode, css_code: cssCode })}
        className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[13.5px] font-semibold transition duration-150 disabled:opacity-60"
      >
        {checking ? (
          <Loader2 size={15} strokeWidth={2} className="animate-spin" />
        ) : (
          <Send size={15} strokeWidth={1.75} />
        )}
        <span>{checking ? 'Đang kiểm tra tiêu chí...' : 'Kiểm tra bài tập'}</span>
      </button>
    </div>
  );
}
