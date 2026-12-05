import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Award,
  Bell,
  BookOpen,
  CheckCircle2,
  Circle,
  Clock,
  CloudRain,
  Coffee,
  Flame,
  Headphones,
  ListChecks,
  Pause,
  Play,
  Plus,
  RotateCcw,
  Sparkles,
  Target,
  Timer,
  Trash2,
  Volume2,
  VolumeX,
} from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import EmptyStateCard from '../components/UI/EmptyStateCard';
import PageSkeleton from '../components/UI/PageSkeleton';
import StemMascot from '../components/UI/StemMascot';
import { useToast } from '../components/UI/Toast';
import { createFocusSession, getFocusStats } from '../services/api';
import { createAmbientAudioEngine, isWebAudioSupported } from '../utils/ambientAudioHelper';

const FOCUS_MODES = [
  {
    id: 'POMODORO_25',
    label: '25/5 Chuẩn',
    shortDesc: '25 phút tập trung • 5 phút nghỉ',
    focusMinutes: 25,
    breakMinutes: 5,
    xpReward: 20,
  },
  {
    id: 'DEEP_50',
    label: '50/10 Ôn sâu',
    shortDesc: '50 phút tập trung • 10 phút nghỉ',
    focusMinutes: 50,
    breakMinutes: 10,
    xpReward: 35,
  },
  {
    id: 'SPRINT_15',
    label: '15/3 Nhanh',
    shortDesc: '15 phút khởi động • 3 phút nghỉ',
    focusMinutes: 15,
    breakMinutes: 3,
    xpReward: 20,
  },
];

const SUBJECT_TAGS = [
  'Vật lý',
  'Hóa học',
  'Sinh học',
  'Thiên văn & KHTĐ',
  'Tin học & Thuật toán',
  'Kỹ thuật Điện – Điện tử',
  'Cơ khí & Robotics',
  'Toán học Ứng dụng',
  'Học Lập trình',
  'Tiếng Anh',
  'Tự học STEM',
];

const AMBIENT_OPTIONS = [
  { id: 'OFF', label: 'Im lặng', Icon: VolumeX },
  { id: 'RAIN', label: 'Mưa nhẹ', Icon: CloudRain },
  { id: 'LIBRARY', label: 'Thư viện ấm', Icon: Headphones },
];

const MODE_BADGE_MAP = {
  POMODORO_25: '25/5 Chuẩn',
  DEEP_50: '50/10 Ôn sâu',
  SPRINT_15: '15/3 Nhanh',
  CUSTOM: 'Tùy chỉnh',
};

function formatClock(totalSeconds) {
  const safe = Math.max(0, Math.floor(totalSeconds));
  const mins = Math.floor(safe / 60);
  const secs = safe % 60;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

function formatSessionTime(raw) {
  if (!raw) return 'Vừa xong';
  const str = String(raw).replace('T', ' ').slice(0, 16);
  const [datePart, timePart] = str.split(' ');
  if (!datePart) return str;
  const [y, m, d] = datePart.split('-');
  return d && m && y ? `${d}/${m}/${y}${timePart ? ` • ${timePart}` : ''}` : str;
}

export default function StudyFocusPage() {
  const toast = useToast();
  const [searchParams] = useSearchParams();
  const audioRef = useRef(null);
  const webAudioOk = useMemo(() => isWebAudioSupported(), []);

  const [selectedModeId, setSelectedModeId] = useState('POMODORO_25');
  const currentMode = useMemo(
    () => FOCUS_MODES.find((m) => m.id === selectedModeId) || FOCUS_MODES[0],
    [selectedModeId]
  );

  const [phase, setPhase] = useState('FOCUS'); // 'FOCUS' | 'BREAK'
  const [secondsLeft, setSecondsLeft] = useState(currentMode.focusMinutes * 60);
  const [isRunning, setIsRunning] = useState(false);
  const [justCompleted, setJustCompleted] = useState(false);

  const [ambientMode, setAmbientMode] = useState('OFF');
  const [ambientVolume, setAmbientVolume] = useState(45);

  const [subjectTag, setSubjectTag] = useState('Vật lý');
  const [goalText, setGoalText] = useState('');
  const [newTaskText, setNewTaskText] = useState('');
  const [tasks, setTasks] = useState([
    { id: 1, text: 'Đọc kỹ trọng tâm lý thuyết 5E & ghi chú Cornell', done: false },
    { id: 2, text: 'Giải tối thiểu 3 câu hỏi Vận dụng không xem đáp án', done: false },
  ]);

  const [showEarlyLog, setShowEarlyLog] = useState(false);
  const [earlyMinutes, setEarlyMinutes] = useState(25);
  const [savingSession, setSavingSession] = useState(false);
  const [lastXpBanner, setLastXpBanner] = useState(null);

  const [stats, setStats] = useState(null);
  const [loadingStats, setLoadingStats] = useState(true);

  // Tự động đọc query params (?minutes=25&subject=...) từ nút Tool-Calling của Pando AI Tutor Pro (V8.2)
  useEffect(() => {
    const rawMin = Number(searchParams.get('minutes'));
    const rawSubj = (searchParams.get('subject') || '').trim();
    if (Number.isFinite(rawMin) && rawMin >= 5 && rawMin <= 180) {
      const matchedPreset = FOCUS_MODES.find((m) => m.focusMinutes === rawMin);
      if (matchedPreset) {
        setSelectedModeId(matchedPreset.id);
      }
      setPhase('FOCUS');
      setIsRunning(false);
      setSecondsLeft(Math.round(rawMin) * 60);
      setEarlyMinutes(Math.round(rawMin));
    }
    if (rawSubj) {
      const exact = SUBJECT_TAGS.find((t) => t.toLowerCase() === rawSubj.toLowerCase());
      const partial = exact || SUBJECT_TAGS.find((t) => t.toLowerCase().includes(rawSubj.toLowerCase()) || rawSubj.toLowerCase().includes(t.toLowerCase()));
      if (partial) {
        setSubjectTag(partial);
      }
    }
  }, [searchParams]);

  const tasksCompletedCount = useMemo(
    () => tasks.filter((item) => item.done).length,
    [tasks]
  );

  // Khởi tạo & dọn dẹp bắt buộc Web Audio API khi rời trang
  useEffect(() => {
    const engine = createAmbientAudioEngine();
    audioRef.current = engine;
    return () => {
      engine.cleanup();
      audioRef.current = null;
    };
  }, []);

  const fetchStats = useCallback(async () => {
    try {
      const data = await getFocusStats();
      setStats(data);
    } catch {
      // Giữ trạng thái hiện tại nếu mạng chập chờn
    } finally {
      setLoadingStats(false);
    }
  }, []);

  useEffect(() => {
    fetchStats();
  }, [fetchStats]);

  const recordSession = useCallback(
    async ({ minutes, status = 'COMPLETED', modeLabel = selectedModeId }) => {
      if (savingSession) return;
      setSavingSession(true);
      try {
        const res = await createFocusSession({
          mode_label: modeLabel,
          focus_minutes: Math.max(5, Math.min(180, Math.round(minutes))),
          subject_tag: subjectTag,
          goal_text: goalText.trim() || `Tập trung môn ${subjectTag}`,
          tasks_completed: tasksCompletedCount,
          status,
        });
        setLastXpBanner({
          xp: res.xp_awarded,
          reason: res.xp_reason,
          status,
        });
        if (status === 'COMPLETED') {
          setJustCompleted(true);
          audioRef.current?.playCompletionChime();
          window.dispatchEvent(new CustomEvent('stem:celebrate'));
          toast.success(
            res.xp_awarded > 0
              ? `Hoàn thành phiên tập trung! +${res.xp_awarded} XP`
              : 'Đã lưu phiên tập trung vào Bản đồ nhiệt 12 tuần!'
          );
        } else {
          toast.info('Đã ghi nhận phiên dừng sớm vào nhật ký tập trung.');
        }
        setShowEarlyLog(false);
        await fetchStats();
      } catch (err) {
        const msg = err?.response?.data?.detail || 'Không thể lưu phiên tập trung. Vui lòng thử lại.';
        toast.error(typeof msg === 'string' ? msg : 'Dữ liệu thời lượng chưa hợp lệ (5–180 phút).');
      } finally {
        setSavingSession(false);
      }
    },
    [savingSession, selectedModeId, subjectTag, goalText, tasksCompletedCount, toast, fetchStats]
  );

  // Bộ đếm Pomodoro 1 giây chính xác
  useEffect(() => {
    if (!isRunning) return undefined;
    const timer = window.setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          window.clearInterval(timer);
          setIsRunning(false);
          if (phase === 'FOCUS') {
            recordSession({
              minutes: currentMode.focusMinutes,
              status: 'COMPLETED',
              modeLabel: currentMode.id,
            });
            setPhase('BREAK');
            return currentMode.breakMinutes * 60;
          }
          audioRef.current?.playCompletionChime();
          toast.info('Hết giờ nghỉ ngắn! Sẵn sàng cho phiên tập trung mới.');
          setPhase('FOCUS');
          return currentMode.focusMinutes * 60;
        }
        return prev - 1;
      });
    }, 1000);
    return () => window.clearInterval(timer);
  }, [isRunning, phase, currentMode, recordSession, toast]);

  const handleSelectMode = (mode) => {
    setSelectedModeId(mode.id);
    setPhase('FOCUS');
    setIsRunning(false);
    setJustCompleted(false);
    setSecondsLeft(mode.focusMinutes * 60);
    setEarlyMinutes(mode.focusMinutes);
  };

  const handleToggleRun = () => {
    setJustCompleted(false);
    setIsRunning((prev) => !prev);
  };

  const handleReset = () => {
    setIsRunning(false);
    setJustCompleted(false);
    setPhase('FOCUS');
    setSecondsLeft(currentMode.focusMinutes * 60);
  };

  const handleAmbientChange = (nextMode) => {
    setAmbientMode(nextMode);
    if (!audioRef.current) return;
    audioRef.current.setVolume(ambientVolume);
    const ok = audioRef.current.setMode(nextMode);
    if (!ok && nextMode !== 'OFF') {
      toast.info('Trình duyệt hiện tại chưa hỗ trợ Web Audio API.');
    }
  };

  const handleVolumeChange = (e) => {
    const val = Number(e.target.value);
    setAmbientVolume(val);
    audioRef.current?.setVolume(val);
  };

  const handleAddTask = (e) => {
    e.preventDefault();
    const cleaned = newTaskText.trim();
    if (!cleaned) return;
    setTasks((prev) => [...prev, { id: Date.now(), text: cleaned, done: false }]);
    setNewTaskText('');
  };

  const handleToggleTask = (id) => {
    setTasks((prev) =>
      prev.map((item) => (item.id === id ? { ...item, done: !item.done } : item))
    );
  };

  const handleRemoveTask = (id) => {
    setTasks((prev) => prev.filter((item) => item.id !== id));
  };

  const handleOpenEarlyLog = () => {
    const elapsedMin = Math.floor((currentMode.focusMinutes * 60 - secondsLeft) / 60);
    setEarlyMinutes(elapsedMin >= 10 ? elapsedMin : Math.max(10, Math.min(currentMode.focusMinutes, 25)));
    setShowEarlyLog((prev) => !prev);
  };

  const totalPhaseSeconds = (phase === 'FOCUS' ? currentMode.focusMinutes : currentMode.breakMinutes) * 60;
  const elapsedSeconds = Math.max(0, totalPhaseSeconds - secondsLeft);
  const progressRatio = totalPhaseSeconds > 0 ? Math.min(1, elapsedSeconds / totalPhaseSeconds) : 0;
  const progressPct = Math.round(progressRatio * 100);

  const ringRadius = 100;
  const ringCircumference = 2 * Math.PI * ringRadius;
  const strokeDashoffset = ringCircumference * (1 - progressRatio);

  const mascotMood = justCompleted ? 'cheer' : isRunning ? 'focus' : 'wave';
  const mascotMessage = justCompleted
    ? 'Xuất sắc! Pando đã ghi nhận phiên tập trung này lên Bản đồ nhiệt 12 tuần!'
    : isRunning
      ? phase === 'FOCUS'
        ? `Đang tập trung môn ${subjectTag}. Giữ nhịp đều nhé!`
        : 'Giờ nghỉ ngắn: hãy thả lỏng mắt và uống một ngụm nước!'
      : 'Chọn khung giờ Pomodoro, bật tiếng mưa nhẹ nếu thích rồi nhấn Bắt đầu nhé!';

  const recentFive = (stats?.recent_sessions || []).slice(0, 5);
  const topSubjects = (stats?.by_subject || []).slice(0, 4);
  const maxSubjectMinutes = Math.max(1, ...topSubjects.map((s) => s.total_minutes || 0));

  return (
    <AppShell
      title="Phòng Tập trung Pomodoro"
      actions={
        <div className="no-print flex items-center gap-2">
          <span className="pill-playful px-3 py-1 text-[12px] bg-amber-50 text-amber-800 border-amber-300 dark:bg-amber-500/20 dark:text-amber-200 dark:border-amber-400/50">
            <Award size={14} strokeWidth={2.2} aria-hidden="true" />
            <span>
              XP Pomodoro hôm nay: {stats?.daily_xp_slots_used ?? 0}/{stats?.daily_xp_slots_max ?? 4}
            </span>
          </span>
        </div>
      }
    >
      <div className="space-y-5">
        {/* Banner giới thiệu gọn chuẩn Tactile Playful Craft */}
        <section className="card-tactile p-4 sm:p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="inline-flex items-center gap-2 px-2.5 py-0.5 rounded-full text-[11.5px] font-heading font-extrabold bg-primary-soft text-primary border border-primary/30">
              <Timer size={13} strokeWidth={2.2} aria-hidden="true" />
              <span>Tự học sâu • Web Audio API • Liên thông Bản đồ nhiệt 12 tuần</span>
            </div>
            <h2 className="font-heading text-[20px] sm:text-[22px] font-extrabold text-ink">
              Phòng Tập trung Tự học Pomodoro
            </h2>
            <p className="text-[13.5px] text-ink-secondary max-w-2xl">
              Hoàn thành mỗi phiên từ 10 phút nhận ngay <strong className="text-ink">+20 XP</strong> (phiên từ 45 phút nhận{' '}
              <strong className="text-ink">+35 XP</strong>, tối đa 4 lượt XP/ngày) và tự động thắp sáng ô chuyên cần trên Học bạ STEM.
            </p>
          </div>
          <div className="shrink-0">
            <StemMascot size="md" mood={mascotMood} message={mascotMessage} />
          </div>
        </section>

        {lastXpBanner && (
          <div
            role="status"
            className={`card-tactile p-3.5 px-4 flex items-center justify-between gap-3 border-2 ${
              lastXpBanner.xp > 0
                ? 'bg-emerald-50/90 border-emerald-300 text-emerald-900 dark:bg-emerald-500/15 dark:border-emerald-400/50 dark:text-emerald-200'
                : 'bg-sky-50/90 border-sky-300 text-sky-900 dark:bg-sky-500/15 dark:border-sky-400/50 dark:text-sky-200'
            }`}
          >
            <div className="flex items-center gap-2.5 text-[13.5px] font-medium">
              <Sparkles size={17} strokeWidth={2.2} className="shrink-0" aria-hidden="true" />
              <span>{lastXpBanner.reason}</span>
            </div>
            <button
              type="button"
              onClick={() => setLastXpBanner(null)}
              className="text-[12px] font-heading font-bold underline underline-offset-2 shrink-0 cursor-pointer"
            >
              Ẩn
            </button>
          </div>
        )}

        {/* Bố cục 2 cột cân đối: Cột trái Đồng hồ + Web Audio (7/12), Cột phải Mục tiêu + Checklist + KPI (5/12) */}
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
          {/* CỘT TRÁI: Vòng đồng hồ SVG, Chế độ, Nút điều khiển & Web Audio */}
          <section className="xl:col-span-7 card-tactile p-5 sm:p-6 space-y-6">
            {/* 3 nút chọn chế độ Pomodoro */}
            <div className="no-print flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Chọn khung giờ Pomodoro">
                {FOCUS_MODES.map((mode) => {
                  const active = mode.id === selectedModeId;
                  return (
                    <button
                      key={mode.id}
                      type="button"
                      onClick={() => handleSelectMode(mode)}
                      className={`px-3.5 py-2 rounded-[12px] text-[13px] font-heading font-extrabold border-2 transition cursor-pointer ${
                        active
                          ? 'bg-primary-solid text-white border-primary-lip shadow-[0_3px_0_0_var(--color-primary-lip)]'
                          : 'bg-subtle text-ink-secondary border-borderline hover:text-ink hover:border-borderstrong'
                      }`}
                    >
                      <span>{mode.label}</span>
                      <span className={`ml-1.5 text-[11px] font-bold ${active ? 'text-white/90' : 'text-ink-muted'}`}>
                        +{mode.xpReward} XP
                      </span>
                    </button>
                  );
                })}
              </div>
              <span
                className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[12px] font-heading font-extrabold border ${
                  phase === 'FOCUS'
                    ? 'bg-primary-soft text-primary border-primary/35'
                    : 'bg-emerald-50 text-emerald-700 border-emerald-300 dark:bg-emerald-500/20 dark:text-emerald-300 dark:border-emerald-400/50'
                }`}
              >
                {phase === 'FOCUS' ? (
                  <>
                    <Flame size={13} strokeWidth={2.2} aria-hidden="true" />
                    <span>Phiên tập trung</span>
                  </>
                ) : (
                  <>
                    <Coffee size={13} strokeWidth={2.2} aria-hidden="true" />
                    <span>Giờ nghỉ ngắn</span>
                  </>
                )}
              </span>
            </div>

            {/* Vòng đồng hồ tiến độ SVG sắc nét */}
            <div className="flex flex-col items-center justify-center py-2">
              <div className="relative w-[240px] h-[240px] sm:w-[264px] sm:h-[264px] flex items-center justify-center">
                <svg
                  viewBox="0 0 240 240"
                  className="w-full h-full -rotate-90"
                  role="img"
                  aria-label={`Đồng hồ tập trung còn ${formatClock(secondsLeft)}, tiến độ ${progressPct}%`}
                >
                  <circle
                    cx="120"
                    cy="120"
                    r={ringRadius}
                    fill="none"
                    stroke="var(--border-default)"
                    strokeWidth="14"
                  />
                  <circle
                    cx="120"
                    cy="120"
                    r={ringRadius}
                    fill="none"
                    stroke={phase === 'FOCUS' ? 'var(--color-primary)' : 'var(--color-success)'}
                    strokeWidth="14"
                    strokeLinecap="round"
                    strokeDasharray={ringCircumference}
                    strokeDashoffset={strokeDashoffset}
                    className="transition-[stroke-dashoffset] duration-300 ease-out"
                  />
                </svg>

                <div className="absolute inset-0 flex flex-col items-center justify-center text-center px-6">
                  <span className="text-[11.5px] font-heading font-extrabold uppercase tracking-wider text-ink-muted">
                    {subjectTag}
                  </span>
                  <span className="font-heading text-[48px] sm:text-[54px] font-extrabold leading-none tracking-tight text-ink tabular-nums my-1.5">
                    {formatClock(secondsLeft)}
                  </span>
                  <span className="text-[12.5px] font-semibold text-ink-secondary tabular-nums">
                    {isRunning ? `Đang chạy • ${progressPct}%` : currentMode.shortDesc}
                  </span>
                </div>
              </div>

              {/* Thanh nút điều khiển chính */}
              <div className="no-print mt-5 flex flex-wrap items-center justify-center gap-3">
                <button
                  type="button"
                  onClick={handleToggleRun}
                  className={`inline-flex items-center gap-2 px-6 py-2.5 rounded-[14px] text-[14.5px] font-heading font-extrabold border-2 cursor-pointer ${
                    isRunning ? 'btn-tactile-amber' : 'btn-tactile-primary'
                  }`}
                >
                  {isRunning ? (
                    <>
                      <Pause size={18} strokeWidth={2.3} aria-hidden="true" />
                      <span>Tạm dừng</span>
                    </>
                  ) : (
                    <>
                      <Play size={18} strokeWidth={2.3} aria-hidden="true" />
                      <span>{elapsedSeconds > 0 ? 'Tiếp tục' : 'Bắt đầu tập trung'}</span>
                    </>
                  )}
                </button>

                <button
                  type="button"
                  onClick={handleReset}
                  className="btn-tactile-secondary inline-flex items-center gap-2 px-4 py-2.5 rounded-[14px] text-[13.5px] font-heading font-extrabold border-2 cursor-pointer"
                >
                  <RotateCcw size={16} strokeWidth={2.2} aria-hidden="true" />
                  <span>Đặt lại</span>
                </button>

                <button
                  type="button"
                  onClick={handleOpenEarlyLog}
                  className="btn-tactile-success inline-flex items-center gap-2 px-4 py-2.5 rounded-[14px] text-[13.5px] font-heading font-extrabold border-2 cursor-pointer"
                >
                  <CheckCircle2 size={16} strokeWidth={2.2} aria-hidden="true" />
                  <span>Hoàn thành sớm</span>
                </button>
              </div>

              {/* Hộp xác nhận gọn ghi nhận phiên thực tế / hoàn thành sớm (>= 10 phút) */}
              {showEarlyLog && (
                <div className="no-print mt-4 w-full max-w-lg rounded-[14px] bg-subtle border-2 border-borderline p-4 space-y-3">
                  <div className="flex items-center justify-between gap-2">
                    <p className="font-heading text-[13.5px] font-extrabold text-ink">
                      Ghi nhận phiên tập trung thực tế vào SQLite
                    </p>
                    <button
                      type="button"
                      onClick={() => setShowEarlyLog(false)}
                      className="text-[12px] font-semibold text-ink-muted hover:text-ink cursor-pointer"
                    >
                      Đóng
                    </button>
                  </div>
                  <div className="flex flex-wrap items-center gap-3">
                    <label htmlFor="focus-early-min" className="text-[13px] font-medium text-ink-secondary">
                      Số phút đã tập trung (5–180):
                    </label>
                    <input
                      id="focus-early-min"
                      type="number"
                      min={5}
                      max={180}
                      value={earlyMinutes}
                      onChange={(e) => setEarlyMinutes(Number(e.target.value))}
                      className="w-24 px-3 py-1.5 rounded-[10px] bg-surface border-2 border-borderline text-[13.5px] font-bold text-ink tabular-nums focus:outline-none focus:border-primary"
                    />
                    <span className="text-[12px] text-ink-muted">
                      {earlyMinutes >= 45
                        ? 'Nhận +35 XP (nếu còn lượt)'
                        : earlyMinutes >= 10
                          ? 'Nhận +20 XP (nếu còn lượt)'
                          : 'Dưới 10 phút: lưu lịch sử, +0 XP'}
                    </span>
                  </div>
                  <div className="flex flex-wrap items-center gap-2 pt-1">
                    <button
                      type="button"
                      disabled={savingSession}
                      onClick={() =>
                        recordSession({
                          minutes: earlyMinutes,
                          status: 'COMPLETED',
                          modeLabel: earlyMinutes === currentMode.focusMinutes ? currentMode.id : 'CUSTOM',
                        })
                      }
                      className="btn-tactile-primary px-4 py-1.5 rounded-[10px] text-[13px] font-heading font-extrabold border-2 cursor-pointer"
                    >
                      {savingSession ? 'Đang lưu...' : 'Xác nhận hoàn thành'}
                    </button>
                    <button
                      type="button"
                      disabled={savingSession}
                      onClick={() =>
                        recordSession({
                          minutes: Math.max(5, Math.min(180, earlyMinutes || 5)),
                          status: 'ABANDONED',
                          modeLabel: currentMode.id,
                        })
                      }
                      className="btn-tactile-secondary px-3.5 py-1.5 rounded-[10px] text-[12.5px] font-heading font-bold border-2 cursor-pointer"
                    >
                      Lưu dừng sớm (0 XP)
                    </button>
                  </div>
                </div>
              )}
            </div>

            {/* Bộ điều khiển Âm thanh nền thuần Web Audio API */}
            <div className="no-print rounded-[16px] bg-subtle border-2 border-borderline p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Volume2 size={17} strokeWidth={2.2} className="text-primary" aria-hidden="true" />
                  <h3 className="font-heading text-[14px] font-extrabold text-ink">
                    Âm thanh Nền Tập trung (Web Audio API)
                  </h3>
                </div>
                <button
                  type="button"
                  onClick={() => audioRef.current?.playCompletionChime()}
                  className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-[10px] bg-surface border border-borderline text-[12px] font-heading font-bold text-ink-secondary hover:text-ink cursor-pointer"
                >
                  <Bell size={13} strokeWidth={2.1} aria-hidden="true" />
                  <span>Nghe thử chuông</span>
                </button>
              </div>

              <div className="grid grid-cols-3 gap-2">
                {AMBIENT_OPTIONS.map(({ id, label, Icon }) => {
                  const active = ambientMode === id;
                  return (
                    <button
                      key={id}
                      type="button"
                      disabled={!webAudioOk && id !== 'OFF'}
                      onClick={() => handleAmbientChange(id)}
                      className={`flex items-center justify-center gap-2 px-3 py-2 rounded-[12px] text-[13px] font-heading font-extrabold border-2 transition cursor-pointer ${
                        active
                          ? 'bg-primary-soft text-primary border-primary shadow-[0_2px_0_0_var(--color-primary)]'
                          : 'bg-surface text-ink-secondary border-borderline hover:text-ink hover:border-borderstrong'
                      }`}
                    >
                      <Icon size={15} strokeWidth={2.1} aria-hidden="true" />
                      <span>{label}</span>
                    </button>
                  );
                })}
              </div>

              <div className="flex items-center gap-3 pt-1">
                <label htmlFor="ambient-vol-slider" className="text-[12.5px] font-semibold text-ink-secondary shrink-0">
                  Âm lượng:
                </label>
                <input
                  id="ambient-vol-slider"
                  type="range"
                  min={0}
                  max={100}
                  value={ambientVolume}
                  onChange={handleVolumeChange}
                  disabled={ambientMode === 'OFF'}
                  className="flex-1 accent-blue-600 cursor-pointer disabled:opacity-45"
                />
                <span className="w-10 text-right text-[12.5px] font-heading font-extrabold text-ink tabular-nums">
                  {ambientVolume}%
                </span>
              </div>
            </div>
          </section>

          {/* CỘT PHẢI: Mục tiêu môn học + Checklist + 3 KPI + Lịch sử 5 phiên gần nhất */}
          <div className="xl:col-span-5 space-y-5">
            {/* Mục tiêu & Checklist trong phiên */}
            <section className="card-tactile p-5 space-y-4">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Target size={18} strokeWidth={2.2} className="text-primary" aria-hidden="true" />
                  <h3 className="font-heading text-[15.5px] font-extrabold text-ink">
                    Mục tiêu &amp; Danh sách việc cần làm
                  </h3>
                </div>
                <span className="text-[12px] font-heading font-extrabold text-ink-muted tabular-nums">
                  {tasksCompletedCount}/{tasks.length} xong
                </span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label htmlFor="focus-subject-select" className="block text-[12px] font-bold text-ink-secondary mb-1">
                    Môn học mục tiêu
                  </label>
                  <select
                    id="focus-subject-select"
                    value={subjectTag}
                    onChange={(e) => setSubjectTag(e.target.value)}
                    className="w-full px-3 py-2 rounded-[12px] bg-subtle border-2 border-borderline text-[13px] font-semibold text-ink focus:outline-none focus:border-primary"
                  >
                    {SUBJECT_TAGS.map((subj) => (
                      <option key={subj} value={subj}>
                        {subj}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label htmlFor="focus-goal-input" className="block text-[12px] font-bold text-ink-secondary mb-1">
                    Mục tiêu chính của phiên
                  </label>
                  <input
                    id="focus-goal-input"
                    type="text"
                    maxLength={200}
                    value={goalText}
                    onChange={(e) => setGoalText(e.target.value)}
                    placeholder="VD: Ôn bài 5E & làm 5 câu Đúng/Sai..."
                    className="w-full px-3 py-2 rounded-[12px] bg-subtle border-2 border-borderline text-[13px] text-ink placeholder:text-ink-muted focus:outline-none focus:border-primary"
                  />
                </div>
              </div>

              {/* Checklist việc cần làm */}
              <div className="space-y-2">
                <form onSubmit={handleAddTask} className="no-print flex items-center gap-2">
                  <input
                    type="text"
                    maxLength={140}
                    value={newTaskText}
                    onChange={(e) => setNewTaskText(e.target.value)}
                    placeholder="Thêm đầu việc nhỏ cho phiên này..."
                    className="flex-1 px-3 py-2 rounded-[12px] bg-subtle border-2 border-borderline text-[13px] text-ink placeholder:text-ink-muted focus:outline-none focus:border-primary"
                  />
                  <button
                    type="submit"
                    aria-label="Thêm đầu việc"
                    className="btn-tactile-primary px-3 py-2 rounded-[12px] border-2 inline-flex items-center gap-1 text-[13px] font-heading font-extrabold cursor-pointer"
                  >
                    <Plus size={16} strokeWidth={2.4} aria-hidden="true" />
                    <span>Thêm</span>
                  </button>
                </form>

                <ul className="space-y-1.5 max-h-[190px] overflow-y-auto pr-0.5">
                  {tasks.length === 0 ? (
                    <li className="text-[12.5px] text-ink-muted py-3 text-center bg-subtle/60 rounded-[12px] border border-dashed border-borderline">
                      Chưa có đầu việc nào — thêm 1–3 mục tiêu nhỏ để tập trung hiệu quả hơn.
                    </li>
                  ) : (
                    tasks.map((item) => (
                      <li
                        key={item.id}
                        className={`flex items-center justify-between gap-2 px-3 py-2 rounded-[12px] border transition ${
                          item.done
                            ? 'bg-emerald-50/70 border-emerald-200 dark:bg-emerald-500/15 dark:border-emerald-400/40'
                            : 'bg-subtle border-borderline'
                        }`}
                      >
                        <button
                          type="button"
                          onClick={() => handleToggleTask(item.id)}
                          className="flex items-center gap-2 text-left min-w-0 flex-1 cursor-pointer"
                        >
                          {item.done ? (
                            <CheckCircle2
                              size={17}
                              strokeWidth={2.2}
                              className="text-emerald-600 dark:text-emerald-400 shrink-0"
                              aria-hidden="true"
                            />
                          ) : (
                            <Circle size={17} strokeWidth={2} className="text-ink-muted shrink-0" aria-hidden="true" />
                          )}
                          <span
                            className={`text-[13px] leading-snug ${
                              item.done ? 'line-through text-ink-muted' : 'text-ink font-medium'
                            }`}
                          >
                            {item.text}
                          </span>
                        </button>
                        <button
                          type="button"
                          onClick={() => handleRemoveTask(item.id)}
                          aria-label="Xóa đầu việc"
                          className="no-print p-1 rounded-lg text-ink-muted hover:text-danger hover:bg-surface cursor-pointer"
                        >
                          <Trash2 size={14} strokeWidth={2} aria-hidden="true" />
                        </button>
                      </li>
                    ))
                  )}
                </ul>
              </div>
            </section>

            {/* 3 KPI Tập trung + Phân bổ môn học */}
            {loadingStats ? (
              <PageSkeleton variant="table" />
            ) : (
              <>
                <section className="grid grid-cols-3 gap-3">
                  <div className="card-tactile p-3.5 text-center">
                    <div className="inline-flex items-center justify-center w-8 h-8 rounded-[10px] bg-blue-50 text-blue-600 border border-blue-200 dark:bg-blue-500/20 dark:text-blue-300 dark:border-blue-400/40 mb-1.5">
                      <Clock size={16} strokeWidth={2.2} aria-hidden="true" />
                    </div>
                    <p className="font-heading text-[20px] font-extrabold text-ink tabular-nums">
                      {stats?.today_minutes ?? 0}p
                    </p>
                    <p className="text-[11.5px] font-semibold text-ink-muted">Hôm nay</p>
                  </div>

                  <div className="card-tactile p-3.5 text-center">
                    <div className="inline-flex items-center justify-center w-8 h-8 rounded-[10px] bg-emerald-50 text-emerald-700 border border-emerald-200 dark:bg-emerald-500/20 dark:text-emerald-300 dark:border-emerald-400/40 mb-1.5">
                      <Flame size={16} strokeWidth={2.2} aria-hidden="true" />
                    </div>
                    <p className="font-heading text-[20px] font-extrabold text-ink tabular-nums">
                      {stats?.week_minutes ?? 0}p
                    </p>
                    <p className="text-[11.5px] font-semibold text-ink-muted">Tuần này</p>
                  </div>

                  <div className="card-tactile p-3.5 text-center">
                    <div className="inline-flex items-center justify-center w-8 h-8 rounded-[10px] bg-amber-50 text-amber-700 border border-amber-200 dark:bg-amber-500/20 dark:text-amber-300 dark:border-amber-400/40 mb-1.5">
                      <ListChecks size={16} strokeWidth={2.2} aria-hidden="true" />
                    </div>
                    <p className="font-heading text-[20px] font-extrabold text-ink tabular-nums">
                      {stats?.completed_sessions ?? 0}
                    </p>
                    <p className="text-[11.5px] font-semibold text-ink-muted">Tổng phiên</p>
                  </div>
                </section>

                {/* Phân bổ thời lượng theo môn */}
                {topSubjects.length > 0 && (
                  <section className="card-tactile p-4 space-y-2.5">
                    <div className="flex items-center gap-2">
                      <BookOpen size={16} strokeWidth={2.2} className="text-primary" aria-hidden="true" />
                      <h3 className="font-heading text-[14px] font-extrabold text-ink">
                        Thời lượng tập trung theo môn
                      </h3>
                    </div>
                    <div className="space-y-2">
                      {topSubjects.map((item) => {
                        const widthPct = Math.max(8, Math.round((item.total_minutes / maxSubjectMinutes) * 100));
                        return (
                          <div key={item.subject_tag} className="space-y-1">
                            <div className="flex items-center justify-between text-[12.5px]">
                              <span className="font-semibold text-ink truncate">{item.subject_tag}</span>
                              <span className="font-heading font-extrabold text-ink-secondary tabular-nums">
                                {item.total_minutes} phút ({item.sessions_count} phiên)
                              </span>
                            </div>
                            <div className="progress-tactile-track">
                              <div
                                className="progress-tactile-fill bg-primary-solid"
                                style={{ width: `${widthPct}%` }}
                              />
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </section>
                )}

                {/* Bảng lịch sử 5 phiên gần nhất */}
                <section className="card-tactile p-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <h3 className="font-heading text-[14.5px] font-extrabold text-ink">
                      5 phiên tập trung gần nhất
                    </h3>
                    <span className="text-[12px] font-semibold text-ink-muted tabular-nums">
                      Tổng: {stats?.total_minutes ?? 0} phút
                    </span>
                  </div>

                  {recentFive.length === 0 ? (
                    <EmptyStateCard
                      compact
                      mood="thinking"
                      title="Chưa có phiên Pomodoro nào được lưu"
                      description="Hoàn thành phiên đầu tiên ngay hôm nay để nhận +20 XP và thắp sáng Bản đồ nhiệt 12 tuần!"
                    />
                  ) : (
                    <div className="divide-y divide-bordersubtle">
                      {recentFive.map((s) => (
                        <div key={s.session_id} className="py-2.5 flex items-start justify-between gap-3">
                          <div className="min-w-0 space-y-0.5">
                            <div className="flex flex-wrap items-center gap-1.5">
                              <span className="font-heading text-[13px] font-extrabold text-ink">
                                {s.subject_tag || 'Tự học STEM'}
                              </span>
                              <span className="px-1.5 py-0.5 rounded-md text-[10.5px] font-bold bg-subtle text-ink-secondary border border-borderline">
                                {MODE_BADGE_MAP[s.mode_label] || s.mode_label}
                              </span>
                              {s.status === 'ABANDONED' && (
                                <span className="px-1.5 py-0.5 rounded-md text-[10.5px] font-bold bg-rose-50 text-rose-700 border border-rose-200 dark:bg-rose-500/20 dark:text-rose-300 dark:border-rose-400/40">
                                  Dừng sớm
                                </span>
                              )}
                            </div>
                            {s.goal_text && (
                              <p className="text-[12px] text-ink-secondary truncate">{s.goal_text}</p>
                            )}
                            <p className="text-[11px] text-ink-muted tabular-nums">
                              {formatSessionTime(s.completed_at)}
                              {s.tasks_completed > 0 ? ` • ${s.tasks_completed} việc hoàn thành` : ''}
                            </p>
                          </div>
                          <div className="text-right shrink-0 space-y-0.5">
                            <span className="block font-heading text-[13px] font-extrabold text-ink tabular-nums">
                              {s.focus_minutes} phút
                            </span>
                            <span
                              className={`inline-block text-[11px] font-heading font-extrabold tabular-nums ${
                                s.xp_awarded > 0 ? 'text-emerald-600 dark:text-emerald-400' : 'text-ink-muted'
                              }`}
                            >
                              {s.xp_awarded > 0 ? `+${s.xp_awarded} XP` : '0 XP'}
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </section>
              </>
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}
