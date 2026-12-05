/**
 * Tiện ích phát âm Tiếng Anh miễn phí dựa trên Web Speech API (window.speechSynthesis).
 * Hỗ trợ chọn giọng Anh–Mỹ (en-US) / Anh–Anh (en-GB), tốc độ chậm (0.75x) / chuẩn (1.0x),
 * tự hủy giọng đọc cũ trước khi đọc câu mới và xử lý an toàn nếu trình duyệt không hỗ trợ TTS.
 */

export function isSpeechSupported() {
  return (
    typeof window !== 'undefined' &&
    'speechSynthesis' in window &&
    typeof window.SpeechSynthesisUtterance !== 'undefined'
  );
}

export function stopSpeech() {
  if (!isSpeechSupported()) return;
  try {
    window.speechSynthesis.cancel();
  } catch {
    // Bỏ qua nếu trình duyệt hạn chế cancel() trong nền
  }
}

function pickBestVoice(lang) {
  if (!isSpeechSupported()) return null;
  try {
    const voices = window.speechSynthesis.getVoices() || [];
    const target = String(lang || 'en-US').toLowerCase();
    return (
      voices.find((v) => v.lang?.toLowerCase() === target) ||
      voices.find((v) => v.lang?.toLowerCase().startsWith(target.slice(0, 2))) ||
      null
    );
  } catch {
    return null;
  }
}

/**
 * Đọc một từ hoặc một câu Tiếng Anh.
 * Trả về true nếu phát được, false nếu trình duyệt không hỗ trợ Web Speech API.
 */
export function speakText(text, { lang = 'en-US', rate = 1.0, onEnd, onError } = {}) {
  if (!isSpeechSupported() || !String(text || '').trim()) {
    onError?.('Trình duyệt hiện không hỗ trợ đọc tự động (Web Speech API). Hãy đọc theo phiên âm IPA.');
    return false;
  }
  stopSpeech();
  try {
    const utter = new window.SpeechSynthesisUtterance(String(text).trim());
    utter.lang = lang;
    utter.rate = Number(rate) || 1.0;
    const voice = pickBestVoice(lang);
    if (voice) utter.voice = voice;
    if (onEnd) utter.onend = onEnd;
    if (onError) utter.onerror = () => onError('Không thể phát âm thanh lúc này.');
    window.speechSynthesis.speak(utter);
    return true;
  } catch {
    onError?.('Không khởi tạo được bộ phát âm thanh trình duyệt.');
    return false;
  }
}

/**
 * Đọc tuần tự toàn bộ danh sách câu trong một đoạn hội thoại.
 * Trả về hàm hủy (cancel) để dọn dẹp khi unmount hoặc bấm Dừng.
 */
export function speakSequence(lines, { lang = 'en-US', rate = 1.0, onIndexChange, onEnd } = {}) {
  if (!isSpeechSupported() || !Array.isArray(lines) || lines.length === 0) {
    onEnd?.();
    return () => {};
  }
  let cancelled = false;
  stopSpeech();

  const playNext = (idx) => {
    if (cancelled || idx >= lines.length) {
      onIndexChange?.(-1);
      onEnd?.();
      return;
    }
    onIndexChange?.(idx);
    const text = String(lines[idx] || '').trim();
    if (!text) {
      playNext(idx + 1);
      return;
    }
    const utter = new window.SpeechSynthesisUtterance(text);
    utter.lang = lang;
    utter.rate = Number(rate) || 1.0;
    const voice = pickBestVoice(lang);
    if (voice) utter.voice = voice;
    utter.onend = () => playNext(idx + 1);
    utter.onerror = () => {
      onIndexChange?.(-1);
      onEnd?.();
    };
    window.speechSynthesis.speak(utter);
  };

  playNext(0);
  return () => {
    cancelled = true;
    stopSpeech();
    onIndexChange?.(-1);
  };
}
