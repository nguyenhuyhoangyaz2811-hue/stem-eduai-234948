/**
 * Bộ tổng hợp Âm thanh Nền thuần Web Audio API cho Phòng Tập trung Pomodoro (STEM-EduAI V8.0-C).
 * - Không tải bất kỳ file .mp3/.wav nào từ ngoài, 0 phụ thuộc bên thứ ba.
 * - An toàn tuyệt đối với chính sách chặn autoplay của trình duyệt (chỉ khởi tạo/resume khi có thao tác người dùng).
 * - 3 chế độ: OFF (Im lặng), RAIN (Pink Noise lọc thông thấp dịu tai), LIBRARY (Brown Noise ấm).
 * - Âm chuông kết thúc phiên 2 nốt sine dịu nhẹ tắt dần trong 0.8s.
 * - Bắt buộc gọi cleanup() khi unmount component để tránh rò rỉ âm thanh nền.
 */

const BUFFER_SECONDS = 4;

function buildPinkNoiseBuffer(ctx) {
  const sampleRate = ctx.sampleRate || 44100;
  const length = sampleRate * BUFFER_SECONDS;
  const buffer = ctx.createBuffer(1, length, sampleRate);
  const out = buffer.getChannelData(0);

  // Bộ lọc Paul Kellet 7 cực tạo Pink Noise tự nhiên giống tiếng mưa rơi đều
  let b0 = 0;
  let b1 = 0;
  let b2 = 0;
  let b3 = 0;
  let b4 = 0;
  let b5 = 0;
  let b6 = 0;
  for (let i = 0; i < length; i += 1) {
    const white = Math.random() * 2 - 1;
    b0 = 0.99886 * b0 + white * 0.0555179;
    b1 = 0.99332 * b1 + white * 0.0750759;
    b2 = 0.96900 * b2 + white * 0.1538520;
    b3 = 0.86650 * b3 + white * 0.3104856;
    b4 = 0.55000 * b4 + white * 0.5329522;
    b5 = -0.7616 * b5 - white * 0.0168980;
    out[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + white * 0.5362) * 0.045;
    b6 = white * 0.115926;
  }

  // Làm mượt mép vòng lặp (cross-fade 0.05s) tránh tiếng tách khi loop
  const fadeSamples = Math.min(2048, Math.floor(length * 0.05));
  for (let i = 0; i < fadeSamples; i += 1) {
    const ratio = i / fadeSamples;
    const endIdx = length - fadeSamples + i;
    out[i] = out[i] * ratio + out[endIdx] * (1 - ratio);
  }
  return buffer;
}

function buildBrownNoiseBuffer(ctx) {
  const sampleRate = ctx.sampleRate || 44100;
  const length = sampleRate * BUFFER_SECONDS;
  const buffer = ctx.createBuffer(1, length, sampleRate);
  const out = buffer.getChannelData(0);

  // Brown Noise trầm ấm giống không gian thư viện yên tĩnh
  let lastOut = 0.0;
  for (let i = 0; i < length; i += 1) {
    const white = Math.random() * 2 - 1;
    lastOut = (lastOut + 0.02 * white) / 1.02;
    out[i] = lastOut * 0.32;
  }

  const fadeSamples = Math.min(2048, Math.floor(length * 0.05));
  for (let i = 0; i < fadeSamples; i += 1) {
    const ratio = i / fadeSamples;
    const endIdx = length - fadeSamples + i;
    out[i] = out[i] * ratio + out[endIdx] * (1 - ratio);
  }
  return buffer;
}

export function isWebAudioSupported() {
  if (typeof window === 'undefined') return false;
  return Boolean(window.AudioContext || window.webkitAudioContext);
}

export function createAmbientAudioEngine() {
  let ctx = null;
  let sourceNode = null;
  let filterNode = null;
  let gainNode = null;
  let currentMode = 'OFF';
  let currentVolumePct = 45;
  let pinkBuffer = null;
  let brownBuffer = null;
  let disposed = false;

  const ensureContext = () => {
    if (disposed || !isWebAudioSupported()) return null;
    try {
      if (!ctx) {
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        ctx = new AudioCtx();
      }
      if (ctx.state === 'suspended') {
        ctx.resume().catch(() => {});
      }
      return ctx;
    } catch {
      return null;
    }
  };

  const computeTargetGain = (mode, volumePct) => {
    const clamped = Math.max(0, Math.min(100, Number(volumePct) || 0)) / 100;
    if (mode === 'RAIN') return clamped * 0.28;
    if (mode === 'LIBRARY') return clamped * 0.34;
    return 0;
  };

  const stopActiveSource = () => {
    if (gainNode && ctx) {
      try {
        gainNode.gain.setTargetAtTime(0, ctx.currentTime, 0.04);
      } catch {
        // Bỏ qua nếu context đã đóng
      }
    }
    const oldSource = sourceNode;
    const oldFilter = filterNode;
    const oldGain = gainNode;
    sourceNode = null;
    filterNode = null;
    gainNode = null;

    if (oldSource) {
      window.setTimeout(() => {
        try {
          oldSource.stop();
        } catch {
          // Đã dừng trước đó
        }
        try {
          oldSource.disconnect();
          oldFilter?.disconnect();
          oldGain?.disconnect();
        } catch {
          // Bỏ qua lỗi disconnect khi đã đóng
        }
      }, 120);
    }
  };

  const setMode = (mode) => {
    const normalized = mode === 'RAIN' || mode === 'LIBRARY' ? mode : 'OFF';
    if (normalized === currentMode && (normalized === 'OFF' || sourceNode)) {
      return true;
    }
    currentMode = normalized;
    stopActiveSource();

    if (normalized === 'OFF') {
      return true;
    }

    const audioCtx = ensureContext();
    if (!audioCtx) return false;

    try {
      const buffer =
        normalized === 'RAIN'
          ? (pinkBuffer ||= buildPinkNoiseBuffer(audioCtx))
          : (brownBuffer ||= buildBrownNoiseBuffer(audioCtx));

      const src = audioCtx.createBufferSource();
      src.buffer = buffer;
      src.loop = true;

      const filter = audioCtx.createBiquadFilter();
      filter.type = 'lowpass';
      filter.frequency.value = normalized === 'RAIN' ? 980 : 420;
      filter.Q.value = normalized === 'RAIN' ? 0.7 : 0.5;

      const gain = audioCtx.createGain();
      const now = audioCtx.currentTime;
      gain.gain.setValueAtTime(0.0001, now);
      gain.gain.setTargetAtTime(computeTargetGain(normalized, currentVolumePct), now, 0.08);

      src.connect(filter);
      filter.connect(gain);
      gain.connect(audioCtx.destination);
      src.start(now);

      sourceNode = src;
      filterNode = filter;
      gainNode = gain;
      return true;
    } catch {
      return false;
    }
  };

  const setVolume = (volumePct) => {
    currentVolumePct = Math.max(0, Math.min(100, Number(volumePct) || 0));
    if (gainNode && ctx && currentMode !== 'OFF') {
      try {
        gainNode.gain.setTargetAtTime(
          computeTargetGain(currentMode, currentVolumePct),
          ctx.currentTime,
          0.05
        );
      } catch {
        // Bỏ qua nếu context đang đóng
      }
    }
  };

  const playCompletionChime = () => {
    const audioCtx = ensureContext();
    if (!audioCtx) return false;
    try {
      const now = audioCtx.currentTime;
      const notes = [
        { freq: 523.25, offset: 0.0, duration: 0.55 }, // C5
        { freq: 659.25, offset: 0.2, duration: 0.6 }, // E5 (kết thúc tổng ~0.8s)
      ];
      notes.forEach(({ freq, offset, duration }) => {
        const osc = audioCtx.createOscillator();
        const env = audioCtx.createGain();
        osc.type = 'sine';
        osc.frequency.setValueAtTime(freq, now + offset);

        env.gain.setValueAtTime(0.0001, now + offset);
        env.gain.linearRampToValueAtTime(0.16, now + offset + 0.03);
        env.gain.exponentialRampToValueAtTime(0.0001, now + offset + duration);

        osc.connect(env);
        env.connect(audioCtx.destination);
        osc.start(now + offset);
        osc.stop(now + offset + duration + 0.02);
      });
      return true;
    } catch {
      return false;
    }
  };

  const cleanup = () => {
    disposed = true;
    currentMode = 'OFF';
    if (sourceNode) {
      try {
        sourceNode.stop();
        sourceNode.disconnect();
      } catch {
        // Bỏ qua
      }
      sourceNode = null;
    }
    try {
      filterNode?.disconnect();
      gainNode?.disconnect();
    } catch {
      // Bỏ qua
    }
    filterNode = null;
    gainNode = null;
    if (ctx) {
      const closing = ctx;
      ctx = null;
      if (closing.state !== 'closed') {
        closing.close().catch(() => {});
      }
    }
  };

  return {
    setMode,
    setVolume,
    playCompletionChime,
    cleanup,
  };
}
