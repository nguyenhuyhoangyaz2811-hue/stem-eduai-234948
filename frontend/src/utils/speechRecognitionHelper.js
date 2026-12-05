/**
 * Tiện ích nhận diện giọng nói Tiếng Anh dựa trên Web Speech Recognition API miễn phí.
 * Phát hiện hỗ trợ trình duyệt an toàn và trả thông báo tiếng Việt thân thiện khi cần dùng chế độ dự phòng.
 */

function getRecognitionCtor() {
  if (typeof window === 'undefined') return null;
  return window.SpeechRecognition || window.webkitSpeechRecognition || null;
}

export function isSpeechRecognitionSupported() {
  return Boolean(getRecognitionCtor());
}

/**
 * Khởi động nhận diện 1 câu nói Tiếng Anh.
 * Trả về đối tượng { stop } hoặc null nếu trình duyệt không hỗ trợ.
 */
export function startSpeechRecognition({
  lang = 'en-US',
  onInterim,
  onResult,
  onError,
  onEnd,
} = {}) {
  const Ctor = getRecognitionCtor();
  if (!Ctor) {
    onError?.('Trình duyệt hiện chưa hỗ trợ Web Speech Recognition. Hãy dùng Chrome/Edge hoặc chuyển sang Chế độ dự phòng bên dưới.');
    return null;
  }

  try {
    const recognition = new Ctor();
    recognition.lang = lang;
    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;

    let finalTranscript = '';

    recognition.onresult = (event) => {
      let interim = '';
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const piece = event.results[i][0]?.transcript || '';
        if (event.results[i].isFinal) {
          finalTranscript += `${piece} `;
        } else {
          interim += piece;
        }
      }
      const combined = `${finalTranscript}${interim}`.trim();
      onInterim?.(combined);
      if (finalTranscript.trim()) {
        onResult?.(finalTranscript.trim());
      }
    };

    recognition.onerror = (event) => {
      const code = event?.error || '';
      if (code === 'not-allowed' || code === 'service-not-allowed') {
        onError?.('Quyền truy cập Micro bị từ chối. Hãy cấp quyền Micro cho trình duyệt hoặc dùng Chế độ dự phòng.');
      } else if (code === 'no-speech') {
        onError?.('Chưa nghe thấy giọng nói. Hãy đọc gần Micro hơn và thử lại.');
      } else if (code === 'network') {
        onError?.('Lỗi kết nối dịch vụ nhận diện giọng nói của trình duyệt. Bạn có thể dùng Chế độ dự phòng bên dưới.');
      } else {
        onError?.('Không thể ghi âm lúc này. Hãy thử lại hoặc dùng Chế độ dự phòng.');
      }
    };

    recognition.onend = () => {
      onEnd?.(finalTranscript.trim());
    };

    recognition.start();
    return {
      stop: () => {
        try {
          recognition.stop();
        } catch {
          // Bỏ qua nếu đã kết thúc
        }
      },
    };
  } catch {
    onError?.('Không khởi động được Micro. Hãy dùng Chế độ dự phòng bên dưới.');
    return null;
  }
}
