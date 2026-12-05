import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import {
  ArrowUpRight,
  Award,
  Bell,
  BookmarkPlus,
  BookOpen,
  BrainCircuit,
  CalendarCheck,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Circle,
  ClipboardCheck,
  Clock,
  Copy,
  FileText,
  HelpCircle,
  Loader2,
  Maximize2,
  MessageSquare,
  Mic,
  MicOff,
  Minimize2,
  RotateCcw,
  Save,
  Send,
  ShieldCheck,
  Sparkles,
  ThumbsDown,
  ThumbsUp,
  Timer,
  Trash2,
  Volume2,
  VolumeX,
  X,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import EmptyStateCard from './EmptyStateCard';
import MathMarkdown from './MathMarkdown';
import StemMascot from './StemMascot';
import { useToast } from './Toast';
import {
  answerTutorMiniQuiz,
  chatWithPandoTutor,
  clearTutorHistory,
  createTutorQuickFlashcard,
  createTutorTeacherDraft,
  createTutorTeacherQuickAssignment,
  deleteTutorTeacherDraft,
  generateTutorPlan,
  getTutorActivePlan,
  getTutorHistory,
  getTutorReminders,
  getTutorTeacherDrafts,
  submitTutorFeedback,
  toggleTutorPlanItem,
} from '../../services/api';

const DRAFT_TYPE_LABELS = {
  LESSON_5E: { label: 'Giáo án 5E', cls: 'bg-primary-soft text-primary border-primary/35' },
  EXAM_2025_MATRIX: { label: 'Ma trận Đề 2025', cls: 'bg-ai-soft text-ai border-amber-300 dark:border-amber-600/70' },
  INTERVENTION_PLAN: { label: 'Kèm cặp 1-1', cls: 'bg-danger-soft text-danger border-red-300 dark:border-red-700' },
  CLASS_REPORT: { label: 'Báo cáo Lớp', cls: 'bg-success-soft text-success border-emerald-300 dark:border-emerald-700' },
};

const TEACHER_QUICK_CHIPS = [
  'Phân tích lớp & điểm TT22',
  'Học sinh nào đang cảnh báo đỏ ML?',
  'Soạn khung giáo án 5E / Đề 2025',
  'Lập kế hoạch kèm cặp HS yếu',
];

const PRIORITY_STYLES = {
  HIGH: {
    badge: 'bg-danger-soft text-danger border-red-300 dark:border-red-700',
    label: 'Cao',
  },
  MEDIUM: {
    badge: 'bg-ai-soft text-ai border-amber-300 dark:border-amber-600/70',
    label: 'Trung bình',
  },
  LOW: {
    badge: 'bg-primary-soft text-primary border-primary/35',
    label: 'Gợi ý',
  },
};

const QUICK_PLAN_PRESETS = [
  { label: 'Hôm nay (1 ngày)', days: 1, focus: 'BALANCED' },
  { label: 'Ôn gấp (3 ngày)', days: 3, focus: 'EXAM_PREP' },
  { label: 'Lộ trình tuần (7 ngày)', days: 7, focus: 'BALANCED' },
];

function stripMarkdownForSpeech(md) {
  return String(md || '')
    .replace(/\$\$[\s\S]*?\$\$/g, ' công thức toán học ')
    .replace(/\$[^$\n]+\$/g, ' công thức ')
    .replace(/[#*_`>|[\]()]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, 600);
}

/**
 * Siêu Chatbox Gia sư AI Agentic Pro "Pando AI Tutor" (STEM-EduAI V8.2).
 * - Nút nổi góc dưới phải (ẩn khi in A4 & Trình chiếu), phím tắt Alt + P, mở rộng 420px <-> 680px.
 * - Nhập giọng nói Tiếng Việt (Web Speech API vi-VN) & Đọc câu trả lời (TTS).
 * - Mini-Quiz tương tác ngay trong bong bóng chat (+10 XP), Tool-Calling 1 chạm (Lưu SM-2 / Mở Pomodoro),
 *   Hộp mở gọn "Cách Pando suy luận" (Reasoning Trace) & Phản hồi Hữu ích/Chưa đúng ý (Active Learning).
 */
export default function PandoTutorWidget({ pageTitle = '' }) {
  const { user } = useAuth();
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const toast = useToast();

  const userRole = String(user?.role || 'STUDENT').toUpperCase();
  const isTeacherOrAdmin = userRole === 'TEACHER' || userRole === 'ADMIN';
  const isAdmin = userRole === 'ADMIN';

  const [open, setOpen] = useState(false);
  const [expanded, setExpanded] = useState(false);
  const [activeTab, setActiveTab] = useState('chat'); // 'chat' | 'plan' (hoặc Kho Bản nháp với GV) | 'reminders'
  const [pandoMood, setPandoMood] = useState(isTeacherOrAdmin ? 'focus' : 'wave');

  // Trò chuyện + Trạng thái Agentic Pro & Teacher Copilot (V8.3)
  const [messages, setMessages] = useState([]);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [inputText, setInputText] = useState('');
  const [sending, setSending] = useState(false);
  const [confirmClear, setConfirmClear] = useState(false);
  const [openTraces, setOpenTraces] = useState({});
  const [quizStates, setQuizStates] = useState({}); // { [msgId]: { submitting, result } }
  const [savedCards, setSavedCards] = useState({}); // { [cardKey]: 'saving' | 'saved' }
  const [savedDrafts, setSavedDrafts] = useState({}); // { [msgId]: 'saving' | 'saved' }
  const [sentAssignments, setSentAssignments] = useState({}); // { [msgId]: { status, route, classCode } }
  const [speakingMsgId, setSpeakingMsgId] = useState(null);
  const [listeningVoice, setListeningVoice] = useState(false);

  // Kế hoạch học tập (STUDENT)
  const [activePlan, setActivePlan] = useState(null);
  const [planXpSlots, setPlanXpSlots] = useState({ used: 0, max: 5 });
  const [loadingPlan, setLoadingPlan] = useState(false);
  const [generatingPlan, setGeneratingPlan] = useState(false);
  const [togglingItemId, setTogglingItemId] = useState(null);

  // Kho Bản nháp & Giáo án (TEACHER / ADMIN — V8.3)
  const [teacherDrafts, setTeacherDrafts] = useState([]);
  const [loadingDrafts, setLoadingDrafts] = useState(false);
  const [expandedDraftId, setExpandedDraftId] = useState(null);
  const [deletingDraftId, setDeletingDraftId] = useState(null);

  // Nhắc nhở chủ động
  const [reminders, setReminders] = useState([]);
  const [urgentCount, setUrgentCount] = useState(0);
  const [loadingReminders, setLoadingReminders] = useState(false);

  const chatBottomRef = useRef(null);
  const inputRef = useRef(null);
  const recognitionRef = useRef(null);

  const speechRecAvailable = useMemo(
    () => typeof window !== 'undefined' && Boolean(window.SpeechRecognition || window.webkitSpeechRecognition),
    []
  );
  const ttsAvailable = useMemo(
    () => typeof window !== 'undefined' && 'speechSynthesis' in window,
    []
  );

  const contextLabel = pageTitle || 'STEM-EduAI';

  const quickChips = useMemo(() => {
    if (isTeacherOrAdmin) {
      return TEACHER_QUICK_CHIPS;
    }
    const isContentDetail =
      pathname.startsWith('/lessons/') ||
      pathname.startsWith('/coding/lessons/') ||
      pathname.startsWith('/english/lessons/') ||
      pathname.startsWith('/simulations/');
    return [
      'Đố mình 1 câu Vật lý',
      'Hôm nay mình cần làm gì?',
      'So sánh Python và C++',
      isContentDetail ? 'Giải thích bài này giúp mình' : 'Trang này dùng làm sao?',
    ];
  }, [pathname, isTeacherOrAdmin]);

  const copilotHeaderTitle = isAdmin
    ? 'Trợ lý Quản trị Pando'
    : isTeacherOrAdmin
      ? 'Trợ lý Sư phạm Pando'
      : 'Gia sư AI Pando Pro';

  const copilotFabTitle = isAdmin
    ? 'Trợ lý Quản trị Pando'
    : isTeacherOrAdmin
      ? 'Trợ lý Sư phạm Pando'
      : 'Hỏi Gia sư Pando';

  const copilotFabSubtitle = isAdmin
    ? 'Admin Copilot • Alt+P'
    : isTeacherOrAdmin
      ? 'Teacher Copilot • Alt+P'
      : 'AI Pro • Alt+P';

  // Dọn dẹp sạch giọng đọc TTS & micro khi unmount
  useEffect(() => {
    return () => {
      try {
        recognitionRef.current?.stop();
      } catch {
        // Bỏ qua
      }
      if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  const loadReminders = useCallback(async () => {
    setLoadingReminders(true);
    try {
      const data = await getTutorReminders();
      setReminders(Array.isArray(data?.reminders) ? data.reminders : []);
      setUrgentCount(Number(data?.urgent_count || 0));
    } catch {
      // Giữ trạng thái an toàn
    } finally {
      setLoadingReminders(false);
    }
  }, []);

  const loadHistory = useCallback(async () => {
    setLoadingHistory(true);
    try {
      const data = await getTutorHistory(30);
      const list = Array.isArray(data?.items) ? data.items : [];
      setMessages(list);
      const lastAi = [...list].reverse().find((m) => m.role === 'assistant');
      if (lastAi?.pando_mood) {
        setPandoMood(lastAi.pando_mood);
      }
    } catch {
      // Bỏ qua lỗi mạng tạm thời
    } finally {
      setLoadingHistory(false);
    }
  }, []);

  const loadActivePlan = useCallback(async () => {
    if (isTeacherOrAdmin) return;
    setLoadingPlan(true);
    try {
      const data = await getTutorActivePlan();
      setActivePlan(data?.active_plan || null);
      setPlanXpSlots({
        used: Number(data?.daily_xp_slots_used || 0),
        max: Number(data?.daily_xp_slots_max || 5),
      });
    } catch {
      // Bỏ qua
    } finally {
      setLoadingPlan(false);
    }
  }, [isTeacherOrAdmin]);

  const loadTeacherDrafts = useCallback(async () => {
    if (!isTeacherOrAdmin) return;
    setLoadingDrafts(true);
    try {
      const data = await getTutorTeacherDrafts(40);
      setTeacherDrafts(Array.isArray(data?.items) ? data.items : []);
    } catch {
      // Bỏ qua
    } finally {
      setLoadingDrafts(false);
    }
  }, [isTeacherOrAdmin]);

  useEffect(() => {
    loadReminders();
  }, [loadReminders, pathname]);

  useEffect(() => {
    if (!open) return;
    loadHistory();
    if (isTeacherOrAdmin) {
      loadTeacherDrafts();
    } else {
      loadActivePlan();
    }
    loadReminders();
    window.setTimeout(() => {
      if (activeTab === 'chat') {
        inputRef.current?.focus();
      }
    }, 120);
  }, [open, isTeacherOrAdmin, loadHistory, loadActivePlan, loadTeacherDrafts, loadReminders, activeTab]);

  useEffect(() => {
    if (open && activeTab === 'chat') {
      chatBottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
    }
  }, [messages, sending, open, activeTab]);

  useEffect(() => {
    const handleKey = (e) => {
      if (e.altKey && !e.ctrlKey && !e.metaKey && e.key.toLowerCase() === 'p') {
        e.preventDefault();
        setOpen((prev) => !prev);
      } else if (e.key === 'Escape' && open) {
        setOpen(false);
      }
    };
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [open]);

  const handleActionRoute = (route) => {
    if (!route) return;
    if (route === '#tutor:plan' || route === '#tutor:drafts') {
      setActiveTab('plan');
      if (isTeacherOrAdmin) {
        loadTeacherDrafts();
      } else {
        loadActivePlan();
      }
      return;
    }
    if (route === '#tutor:reminders') {
      setActiveTab('reminders');
      loadReminders();
      return;
    }
    if (route.startsWith('/')) {
      navigate(route);
    }
  };

  const handleSendMessage = async (rawText) => {
    const text = (rawText ?? inputText).trim();
    if (!text || sending) return;

    const optimisticUser = {
      msg_id: `tmp-u-${Date.now()}`,
      role: 'user',
      content: text,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUser]);
    setInputText('');
    setSending(true);
    setActiveTab('chat');
    setPandoMood('thinking');

    try {
      const res = await chatWithPandoTutor({
        message: text,
        current_route: pathname,
        context_title: contextLabel,
      });
      const aiMsg = {
        msg_id: res.message_id || `tmp-a-${Date.now()}`,
        role: 'assistant',
        content: res.reply_markdown,
        intent: res.intent,
        intent_label_vi: res.intent_label_vi,
        confidence: res.confidence,
        pando_mood: res.pando_mood || 'wave',
        ai_source: res.ai_source,
        latency_ms: res.latency_ms,
        action_links: res.action_links || [],
        citations: res.citations || [],
        interactive_quiz: res.interactive_quiz || null,
        tool_cards: res.tool_cards || [],
        teacher_draft_preview: res.teacher_draft_preview || null,
        quick_assignment_payload: res.quick_assignment_payload || null,
        rbac_guarded: Boolean(res.rbac_guarded),
        reasoning_trace: res.reasoning_trace || null,
        user_rating: null,
        isFresh: true,
      };
      setMessages((prev) => [...prev, aiMsg]);
      setPandoMood(res.pando_mood || 'wave');

      if (res.generated_plan_id) {
        await Promise.all([loadActivePlan(), loadReminders()]);
        toast.success('Pando đã lưu kế hoạch học tập mới vào tab Kế hoạch!');
      }
    } catch (err) {
      const errMsg = err?.response?.data?.detail || 'Không kết nối được Gia sư Pando lúc này. Bạn thử lại nhé!';
      toast.error(typeof errMsg === 'string' ? errMsg : 'Gửi tin nhắn thất bại.');
      setPandoMood('encourage');
    } finally {
      setSending(false);
    }
  };

  const handleToggleVoiceInput = () => {
    if (!speechRecAvailable) {
      toast.info('Trình duyệt hiện tại chưa hỗ trợ nhận diện giọng nói Web Speech API.');
      return;
    }
    if (listeningVoice) {
      try {
        recognitionRef.current?.stop();
      } catch {
        // Bỏ qua
      }
      setListeningVoice(false);
      return;
    }
    try {
      const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
      const rec = new SpeechRec();
      rec.lang = 'vi-VN';
      rec.interimResults = false;
      rec.maxAlternatives = 1;
      rec.onresult = (event) => {
        const transcript = event.results?.[0]?.[0]?.transcript || '';
        if (transcript.trim()) {
          setInputText((prev) => (prev ? `${prev} ${transcript.trim()}` : transcript.trim()));
          inputRef.current?.focus();
        }
      };
      rec.onerror = () => {
        setListeningVoice(false);
      };
      rec.onend = () => {
        setListeningVoice(false);
      };
      recognitionRef.current = rec;
      setListeningVoice(true);
      rec.start();
    } catch {
      setListeningVoice(false);
      toast.info('Không thể bật micro lúc này. Bạn có thể gõ trực tiếp vào khung chat.');
    }
  };

  const handleSpeakMessage = (msg) => {
    if (!ttsAvailable) return;
    if (speakingMsgId === msg.msg_id) {
      window.speechSynthesis.cancel();
      setSpeakingMsgId(null);
      return;
    }
    try {
      window.speechSynthesis.cancel();
      const plain = stripMarkdownForSpeech(msg.content);
      if (!plain) return;
      const utter = new SpeechSynthesisUtterance(plain);
      utter.lang = 'vi-VN';
      utter.rate = 1.02;
      utter.onend = () => setSpeakingMsgId(null);
      utter.onerror = () => setSpeakingMsgId(null);
      setSpeakingMsgId(msg.msg_id);
      window.speechSynthesis.speak(utter);
    } catch {
      setSpeakingMsgId(null);
    }
  };

  const handleAnswerMiniQuiz = async (msgId, quiz, selectedKey) => {
    const existing = quizStates[msgId];
    if (existing?.submitting || existing?.result) return;
    setQuizStates((prev) => ({ ...prev, [msgId]: { submitting: true, result: null } }));
    try {
      const res = await answerTutorMiniQuiz(quiz.question_id, selectedKey);
      setQuizStates((prev) => ({ ...prev, [msgId]: { submitting: false, result: res } }));
      setPandoMood(res.pando_mood || (res.is_correct ? 'cheer' : 'encourage'));
      if (res.is_correct) {
        window.dispatchEvent(new CustomEvent('stem:celebrate'));
        toast.success(
          res.xp_awarded > 0
            ? `Chính xác! +${res.xp_awarded} XP (${res.daily_xp_slots_used}/${res.daily_xp_slots_max} hôm nay)`
            : 'Chính xác! Bạn nắm rất chắc kiến thức này.'
        );
      } else {
        toast.info(`Chưa đúng rồi — đáp án chuẩn là ${res.correct_option}. Xem giải thích nhé!`);
      }
    } catch {
      setQuizStates((prev) => ({ ...prev, [msgId]: { submitting: false, result: null } }));
      toast.error('Không chấm được câu hỏi Mini-Quiz lúc này.');
    }
  };

  const handleQuickFlashcard = async (cardKey, tool) => {
    if (savedCards[cardKey]) return;
    setSavedCards((prev) => ({ ...prev, [cardKey]: 'saving' }));
    try {
      const res = await createTutorQuickFlashcard({
        front_md: tool.front_md,
        back_md: tool.back_md,
        subject_id: tool.subject_id || 1,
      });
      setSavedCards((prev) => ({ ...prev, [cardKey]: 'saved' }));
      toast.success(res.message_vi || 'Đã lưu thẻ ôn SM-2!');
      loadReminders();
    } catch {
      setSavedCards((prev) => {
        const next = { ...prev };
        delete next[cardKey];
        return next;
      });
      toast.error('Không thể lưu thẻ SM-2 lúc này.');
    }
  };

  const handleCopyMarkdown = async (markdownText) => {
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(String(markdownText || ''));
        toast.success('Đã sao chép Markdown vào bộ nhớ tạm!');
      } else {
        toast.info('Trình duyệt không hỗ trợ sao chép tự động.');
      }
    } catch {
      toast.error('Không sao chép được Markdown lúc này.');
    }
  };

  const handleSaveTeacherDraft = async (msgId, draftPreview) => {
    if (!draftPreview || savedDrafts[msgId]) return;
    setSavedDrafts((prev) => ({ ...prev, [msgId]: 'saving' }));
    try {
      const res = await createTutorTeacherDraft(draftPreview);
      setSavedDrafts((prev) => ({ ...prev, [msgId]: 'saved' }));
      toast.success(res?.message_vi || 'Đã lưu vào Kho Bản nháp Sư phạm!');
      await Promise.all([loadTeacherDrafts(), loadReminders()]);
    } catch (err) {
      setSavedDrafts((prev) => {
        const next = { ...prev };
        delete next[msgId];
        return next;
      });
      toast.error(err?.response?.data?.detail || 'Không lưu được bản nháp lúc này.');
    }
  };

  const handleDeleteTeacherDraft = async (draftId) => {
    if (deletingDraftId) return;
    setDeletingDraftId(draftId);
    try {
      await deleteTutorTeacherDraft(draftId);
      setTeacherDrafts((prev) => prev.filter((d) => d.draft_id !== draftId));
      if (expandedDraftId === draftId) setExpandedDraftId(null);
      toast.info('Đã xóa bản nháp khỏi kho lưu trữ.');
      loadReminders();
    } catch (err) {
      toast.error(err?.response?.data?.detail || 'Không xóa được bản nháp.');
    } finally {
      setDeletingDraftId(null);
    }
  };

  const handleQuickTeacherAssignment = async (msgId, payload) => {
    if (!payload || sentAssignments[msgId]?.status) return;
    setSentAssignments((prev) => ({ ...prev, [msgId]: { status: 'sending' } }));
    try {
      const res = await createTutorTeacherQuickAssignment({
        classroom_id: payload.classroom_id,
        title: payload.title,
        description: payload.description || '',
        due_days: payload.due_days || 3,
        linked_lesson_id: payload.linked_lesson_id || null,
        linked_sim_id: payload.linked_sim_id || null,
        linked_quiz_id: payload.linked_quiz_id || null,
        semester: payload.semester || 1,
        assessment_type: payload.assessment_type || 'TX',
      });
      setSentAssignments((prev) => ({
        ...prev,
        [msgId]: {
          status: 'sent',
          route: res?.classroom_route || `/classrooms/${payload.classroom_id}`,
          classCode: res?.class_code || payload.class_code,
        },
      }));
      toast.success(res?.message_vi || `Đã giao nhiệm vụ cho lớp ${payload.class_code}!`);
      loadReminders();
    } catch (err) {
      setSentAssignments((prev) => {
        const next = { ...prev };
        delete next[msgId];
        return next;
      });
      toast.error(err?.response?.data?.detail || 'Không thể giao nhiệm vụ cho lớp lúc này.');
    }
  };

  const handleRateMessage = async (msgId, rating) => {
    if (typeof msgId !== 'number') return;
    try {
      const res = await submitTutorFeedback({ msg_id: msgId, rating });
      setMessages((prev) =>
        prev.map((m) => (m.msg_id === msgId ? { ...m, user_rating: rating } : m))
      );
      if (rating === 1) {
        toast.success('Cảm ơn bạn đã đánh giá Hữu ích cho Pando!');
      } else {
        toast.info(
          res.queued_for_active_learning
            ? 'Đã ghi nhận góp ý vào hàng đợi Active Learning để Pando thông minh hơn!'
            : 'Đã ghi nhận đánh giá của bạn.'
        );
      }
    } catch {
      toast.error('Không gửi được đánh giá lúc này.');
    }
  };

  const handleConfirmClearHistory = async () => {
    try {
      await clearTutorHistory();
      setMessages([]);
      setQuizStates({});
      setOpenTraces({});
      setConfirmClear(false);
      setPandoMood('wave');
      toast.info('Đã làm mới lịch sử trò chuyện cùng Pando.');
    } catch {
      toast.error('Không xóa được lịch sử hội thoại.');
    }
  };

  const handleGeneratePlan = async (days, focus = 'BALANCED') => {
    if (generatingPlan) return;
    setGeneratingPlan(true);
    try {
      const data = await generateTutorPlan({ duration_days: days, goal_focus: focus });
      setActivePlan(data?.active_plan || null);
      setPandoMood('cheer');
      await loadReminders();
      toast.success(`Đã tạo lộ trình học ${days} ngày cá nhân hóa!`);
    } catch {
      toast.error('Không thể tạo kế hoạch học tập lúc này.');
    } finally {
      setGeneratingPlan(false);
    }
  };

  const handleToggleItem = async (item) => {
    if (togglingItemId) return;
    setTogglingItemId(item.item_id);
    try {
      const nextDone = !item.is_completed;
      const res = await toggleTutorPlanItem(item.item_id, nextDone);
      if (res?.active_plan) {
        setActivePlan(res.active_plan);
      }
      setPlanXpSlots({
        used: Number(res?.daily_xp_slots_used ?? planXpSlots.used),
        max: Number(res?.daily_xp_slots_max ?? planXpSlots.max),
      });
      if (nextDone) {
        setPandoMood('cheer');
        window.dispatchEvent(new CustomEvent('stem:celebrate'));
        toast.success(
          res?.xp_awarded > 0
            ? `Hoàn thành nhiệm vụ! +${res.xp_awarded} XP`
            : 'Đã tick hoàn thành nhiệm vụ trong kế hoạch!'
        );
      }
      loadReminders();
    } catch {
      toast.error('Không cập nhật được trạng thái nhiệm vụ.');
    } finally {
      setTogglingItemId(null);
    }
  };

  const groupedPlanDays = useMemo(() => {
    const items = activePlan?.items || [];
    const groups = new Map();
    items.forEach((it) => {
      const day = Number(it.day_number || 1);
      if (!groups.has(day)) groups.set(day, []);
      groups.get(day).push(it);
    });
    return Array.from(groups.entries()).sort((a, b) => a[0] - b[0]);
  }, [activePlan]);

  return (
    <div className="no-print fixed bottom-4 right-4 sm:bottom-5 sm:right-5 z-40 flex flex-col items-end">
      {/* Cửa sổ Chatbox Gia sư Agentic Pro (420px <-> 680px) */}
      {open && (
        <section
          role="dialog"
          aria-label="Hộp thoại Gia sư AI Pando Pro"
          className={`modal-enter mb-3 w-[calc(100vw-24px)] ${
            expanded ? 'sm:w-[680px] h-[min(720px,86vh)]' : 'sm:w-[420px] h-[min(640px,82vh)]'
          } bg-surface border-2 border-borderstrong rounded-[20px] shadow-[0_14px_34px_-10px_rgba(15,23,42,0.28)] flex flex-col overflow-hidden transition-[width,height] duration-150`}
        >
          {/* Header có Pando cử động + nút Mở rộng 420px <-> 680px */}
          <header className="px-4 py-3 bg-subtle border-b-2 border-borderline flex items-center justify-between gap-2 shrink-0">
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="w-11 h-11 rounded-[14px] bg-surface border-2 border-primary/35 flex items-center justify-center shrink-0 overflow-hidden">
                <StemMascot size="sm" mood={sending ? 'thinking' : pandoMood} />
              </div>
              <div className="min-w-0">
                <div className="flex items-center gap-1.5">
                  <h2 className="font-heading text-[15px] font-extrabold text-ink truncate">
                    {copilotHeaderTitle}
                  </h2>
                  <span className="px-1.5 py-0.5 rounded-full text-[10px] font-heading font-extrabold bg-primary-soft text-primary border border-primary/35 shrink-0">
                    16-Intent · RRF
                  </span>
                </div>
                <p className="text-[11.5px] text-ink-secondary truncate">
                  Đang xem: <span className="font-semibold text-ink">{contextLabel}</span>
                </p>
              </div>
            </div>

            <div className="flex items-center gap-1 shrink-0">
              <button
                type="button"
                onClick={() => setExpanded((prev) => !prev)}
                title={expanded ? 'Thu gọn cửa sổ (420px)' : 'Mở rộng cửa sổ xem bảng & công thức (680px)'}
                aria-label={expanded ? 'Thu gọn cửa sổ chatbox' : 'Mở rộng cửa sổ chatbox'}
                className="hidden sm:inline-flex p-1.5 rounded-[10px] text-ink-muted hover:text-primary hover:bg-surface cursor-pointer transition"
              >
                {expanded ? <Minimize2 size={15} strokeWidth={2.1} /> : <Maximize2 size={15} strokeWidth={2.1} />}
              </button>
              {activeTab === 'chat' && messages.length > 0 && !confirmClear && (
                <button
                  type="button"
                  onClick={() => setConfirmClear(true)}
                  title="Làm mới lịch sử hội thoại"
                  aria-label="Làm mới lịch sử hội thoại"
                  className="p-1.5 rounded-[10px] text-ink-muted hover:text-danger hover:bg-surface cursor-pointer transition"
                >
                  <Trash2 size={15} strokeWidth={2} aria-hidden="true" />
                </button>
              )}
              <button
                type="button"
                onClick={() => setOpen(false)}
                title="Đóng hộp chat (Esc hoặc Alt+P)"
                aria-label="Đóng hộp thoại Gia sư Pando"
                className="p-1.5 rounded-[10px] text-ink-muted hover:text-ink hover:bg-surface cursor-pointer transition"
              >
                <X size={17} strokeWidth={2.2} aria-hidden="true" />
              </button>
            </div>
          </header>

          {confirmClear && (
            <div className="px-4 py-2 bg-danger-soft border-b border-red-300 dark:border-red-800 flex items-center justify-between gap-2 text-[12px]">
              <span className="font-semibold text-danger">Xóa toàn bộ lịch sử trò chuyện Pando?</span>
              <div className="flex items-center gap-1.5 shrink-0">
                <button
                  type="button"
                  onClick={handleConfirmClearHistory}
                  className="px-2.5 py-1 rounded-lg bg-danger text-white font-heading font-bold cursor-pointer"
                >
                  Xóa sạch
                </button>
                <button
                  type="button"
                  onClick={() => setConfirmClear(false)}
                  className="px-2.5 py-1 rounded-lg bg-surface border border-borderline text-ink font-semibold cursor-pointer"
                >
                  Hủy
                </button>
              </div>
            </div>
          )}

          {/* 3 Tab chức năng: Trò chuyện | Kế hoạch | Nhắc nhở */}
          <div
            role="tablist"
            aria-label="Chức năng Gia sư Pando"
            className="grid grid-cols-3 gap-1.5 px-3 py-2 bg-canvas/70 border-b border-borderline shrink-0"
          >
            {[
              { id: 'chat', label: 'Trò chuyện', Icon: MessageSquare, badge: 0 },
              isTeacherOrAdmin
                ? {
                    id: 'plan',
                    label: 'Bản nháp',
                    Icon: FileText,
                    badge: teacherDrafts.length,
                  }
                : {
                    id: 'plan',
                    label: 'Kế hoạch',
                    Icon: CalendarCheck,
                    badge: activePlan ? Math.max(0, activePlan.total_items - activePlan.done_items) : 0,
                  },
              { id: 'reminders', label: 'Nhắc nhở', Icon: Bell, badge: urgentCount },
            ].map(({ id, label, Icon, badge }) => {
              const active = activeTab === id;
              return (
                <button
                  key={id}
                  role="tab"
                  type="button"
                  aria-selected={active}
                  onClick={() => setActiveTab(id)}
                  className={`flex items-center justify-center gap-1.5 px-2 py-1.5 rounded-[11px] text-[12.5px] font-heading font-extrabold border-2 transition cursor-pointer ${
                    active
                      ? 'bg-primary-solid text-white border-primary-lip shadow-[0_2px_0_0_var(--color-primary-lip)]'
                      : 'bg-surface text-ink-secondary border-borderline hover:text-ink'
                  }`}
                >
                  <Icon size={14} strokeWidth={2.2} aria-hidden="true" />
                  <span>{label}</span>
                  {badge > 0 && (
                    <span
                      className={`px-1.5 py-0.2 rounded-full text-[10.5px] font-extrabold tabular-nums ${
                        active ? 'bg-white/25 text-white' : 'bg-accent text-white'
                      }`}
                    >
                      {badge}
                    </span>
                  )}
                </button>
              );
            })}
          </div>

          {/* ================= TAB 1: TRÒ CHUYỆN PRO ================= */}
          {activeTab === 'chat' && (
            <div className="flex-1 flex flex-col min-h-0">
              <div className="px-3 py-2 bg-subtle/60 border-b border-bordersubtle flex flex-wrap gap-1.5 shrink-0">
                {quickChips.map((chip) => (
                  <button
                    key={chip}
                    type="button"
                    disabled={sending}
                    onClick={() => handleSendMessage(chip)}
                    className="px-2.5 py-1 rounded-full bg-surface border border-borderline hover:border-primary/60 hover:bg-primary-soft text-[11.5px] font-semibold text-ink-secondary hover:text-primary transition cursor-pointer disabled:opacity-50"
                  >
                    {chip}
                  </button>
                ))}
              </div>

              <div className="flex-1 overflow-y-auto px-3.5 py-3 space-y-3.5">
                {loadingHistory ? (
                  <div className="space-y-2.5" role="status" aria-busy="true">
                    <div className="skeleton-shimmer h-12 w-4/5 rounded-[12px]" />
                    <div className="skeleton-shimmer h-16 w-11/12 rounded-[12px]" />
                    <div className="skeleton-shimmer h-10 w-2/3 rounded-[12px] ml-auto" />
                  </div>
                ) : messages.length === 0 ? (
                  <div className="rounded-[16px] bg-subtle border-2 border-borderline p-4 space-y-2.5 text-[13px] text-ink-secondary">
                    <div className="flex items-center gap-2 text-primary font-heading font-extrabold">
                      <Sparkles size={15} strokeWidth={2.2} aria-hidden="true" />
                      <span>
                        {isTeacherOrAdmin
                          ? `${copilotHeaderTitle} (V8.3) sẵn sàng!`
                          : 'Pando AI Tutor Pro (V8.3) sẵn sàng!'}
                      </span>
                    </div>
                    <p className="leading-relaxed">
                      {isTeacherOrAdmin ? (
                        <>
                          Hãy hỏi phân tích lớp <b>&ldquo;Lớp NCT-10A1 học thế nào?&rdquo;</b>, lập kế hoạch kèm cặp 1-1 cho{' '}
                          <b>&ldquo;Đặng Quốc Bảo&rdquo;</b>, soạn nhanh <b>Giáo án 5E / Ma trận Đề 2025</b> hoặc giao nhiệm vụ 1 chạm cho lớp!
                        </>
                      ) : (
                        <>
                          Thử hỏi nối tiếp nhiều lượt (VD: <b>&ldquo;Định luật Ôm là gì?&rdquo;</b> → <b>&ldquo;Cho ví dụ thực tế đi&rdquo;</b>),
                          bấm <b>&ldquo;Đố mình 1 câu Vật lý&rdquo;</b> để làm Mini-Quiz ngay tại đây hoặc so sánh 2 khái niệm bằng bảng Markdown!
                        </>
                      )}
                    </p>
                  </div>
                ) : (
                  messages.map((msg) => {
                    const isUser = msg.role === 'user';
                    const qState = quizStates[msg.msg_id] || {};
                    const qResult = qState.result;
                    const traceOpen = Boolean(openTraces[msg.msg_id]);
                    const trace = msg.reasoning_trace;

                    return (
                      <div
                        key={msg.msg_id}
                        className={`flex flex-col ${isUser ? 'items-end' : 'items-start'} space-y-1.5 ${
                          !isUser && msg.isFresh ? 'tutor-reveal' : ''
                        }`}
                      >
                        <div
                          className={`max-w-[94%] rounded-[14px] px-3.5 py-2.5 text-[13px] leading-relaxed ${
                            isUser
                              ? 'bg-primary-solid text-white border-2 border-primary-lip shadow-[0_2px_0_0_var(--color-primary-lip)] font-medium'
                              : 'bg-subtle text-ink border-2 border-borderline'
                          }`}
                        >
                          {isUser ? (
                            <p className="whitespace-pre-wrap break-words">{msg.content}</p>
                          ) : (
                            <MathMarkdown content={msg.content} className="text-[13px]" />
                          )}
                        </div>

                        {/* THẺ MINI-QUIZ TƯƠNG TÁC NGAY TRONG BONG BÓNG CHAT (V8.2) */}
                        {!isUser && msg.interactive_quiz && (
                          <div className="w-[94%] rounded-[14px] bg-surface border-2 border-primary/40 p-3.5 space-y-2.5">
                            <div className="flex items-center justify-between gap-2 text-[11px]">
                              <span className="inline-flex items-center gap-1 font-heading font-extrabold text-primary">
                                <HelpCircle size={13.5} strokeWidth={2.2} aria-hidden="true" />
                                <span>
                                  Mini-Quiz • {msg.interactive_quiz.discipline_name}
                                </span>
                              </span>
                              <span className="px-2 py-0.5 rounded-full bg-subtle border border-borderline font-mono text-[10.5px] font-bold text-ink-secondary">
                                {msg.interactive_quiz.bloom_level}
                              </span>
                            </div>

                            <MathMarkdown content={msg.interactive_quiz.prompt_text} className="text-[13px] font-medium text-ink" />

                            <div className="space-y-1.5">
                              {(msg.interactive_quiz.options || []).map((opt) => {
                                let stateCls = '';
                                if (qResult) {
                                  if (opt.key === qResult.correct_option) {
                                    stateCls = 'choice-tactile-correct';
                                  } else if (opt.key === qResult.selected_option && !qResult.is_correct) {
                                    stateCls = 'choice-tactile-wrong';
                                  }
                                }
                                return (
                                  <button
                                    key={opt.key}
                                    type="button"
                                    disabled={Boolean(qState.submitting || qResult)}
                                    onClick={() => handleAnswerMiniQuiz(msg.msg_id, msg.interactive_quiz, opt.key)}
                                    className={`choice-tactile w-full text-left px-3 py-2 flex items-start gap-2 text-[12.5px] cursor-pointer disabled:cursor-default ${stateCls}`}
                                  >
                                    <span className="w-5 h-5 rounded-md bg-subtle border border-borderline font-heading font-extrabold text-[11.5px] flex items-center justify-center shrink-0 mt-0.5">
                                      {opt.key}
                                    </span>
                                    <span className="flex-1 text-ink">
                                      <MathMarkdown content={opt.label} inline />
                                    </span>
                                  </button>
                                );
                              })}
                            </div>

                            {qResult && (
                              <div
                                className={`rounded-[11px] p-2.5 text-[12px] border space-y-1.5 ${
                                  qResult.is_correct
                                    ? 'bg-success-soft border-emerald-300 dark:border-emerald-700 text-ink'
                                    : 'bg-danger-soft border-red-300 dark:border-red-700 text-ink'
                                }`}
                              >
                                <div className="flex items-center justify-between gap-2 font-heading font-extrabold">
                                  <span className={qResult.is_correct ? 'text-success' : 'text-danger'}>
                                    {qResult.is_correct
                                      ? `Chính xác! ${qResult.xp_awarded > 0 ? `+${qResult.xp_awarded} XP` : ''}`
                                      : `Đáp án đúng là ${qResult.correct_option}`}
                                  </span>
                                  <button
                                    type="button"
                                    onClick={() => handleSendMessage(`Đố mình 1 câu ${msg.interactive_quiz.discipline_name} khác đi`)}
                                    className="text-[11.5px] text-primary hover:underline cursor-pointer"
                                  >
                                    Đố câu khác →
                                  </button>
                                </div>
                                <MathMarkdown content={qResult.explanation_md} className="text-[12px]" />
                              </div>
                            )}
                          </div>
                        )}

                        {/* THẺ CÔNG CỤ SƯ PHẠM 1 CHẠM: LƯU BẢN NHÁP / SAO CHÉP MARKDOWN (V8.3) */}
                        {!isUser && isTeacherOrAdmin && msg.teacher_draft_preview && (() => {
                          const dPrev = msg.teacher_draft_preview;
                          const dMeta = DRAFT_TYPE_LABELS[dPrev.draft_type] || DRAFT_TYPE_LABELS.LESSON_5E;
                          const dState = savedDrafts[msg.msg_id];
                          return (
                            <div className="w-[94%] rounded-[13px] bg-surface border-2 border-primary/35 p-3 space-y-2">
                              <div className="flex items-center justify-between gap-2">
                                <span className={`px-2 py-0.5 rounded-full text-[10.5px] font-heading font-extrabold border ${dMeta.cls}`}>
                                  {dMeta.label}
                                </span>
                                {dPrev.grade_level && (
                                  <span className="text-[11px] font-mono text-ink-muted">Khối {dPrev.grade_level}</span>
                                )}
                              </div>
                              <p className="text-[12.5px] font-heading font-extrabold text-ink leading-snug">
                                {dPrev.title}
                              </p>
                              <div className="flex flex-wrap gap-1.5">
                                <button
                                  type="button"
                                  disabled={Boolean(dState)}
                                  onClick={() => handleSaveTeacherDraft(msg.msg_id, dPrev)}
                                  className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-[10px] border-2 text-[11.5px] font-heading font-extrabold transition cursor-pointer ${
                                    dState === 'saved'
                                      ? 'bg-success-soft border-emerald-400 text-success cursor-default'
                                      : 'btn-tactile-primary'
                                  }`}
                                >
                                  {dState === 'saved' ? (
                                    <CheckCircle2 size={13} strokeWidth={2.2} aria-hidden="true" />
                                  ) : (
                                    <Save size={13} strokeWidth={2.2} aria-hidden="true" />
                                  )}
                                  <span>
                                    {dState === 'saving'
                                      ? 'Đang lưu...'
                                      : dState === 'saved'
                                        ? 'Đã lưu bản nháp'
                                        : 'Lưu vào Kho Bản nháp'}
                                  </span>
                                </button>
                                <button
                                  type="button"
                                  onClick={() => handleCopyMarkdown(dPrev.content_markdown || msg.content)}
                                  className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-[10px] bg-subtle border border-borderline hover:border-primary text-[11.5px] font-heading font-extrabold text-ink-secondary hover:text-primary transition cursor-pointer"
                                >
                                  <Copy size={13} strokeWidth={2.2} aria-hidden="true" />
                                  <span>Sao chép Markdown</span>
                                </button>
                              </div>
                            </div>
                          );
                        })()}

                        {/* THẺ GIAO NHIỆM VỤ 1 CHẠM CHO LỚP HỌC (V8.3) */}
                        {!isUser && isTeacherOrAdmin && msg.quick_assignment_payload && (() => {
                          const ap = msg.quick_assignment_payload;
                          const aState = sentAssignments[msg.msg_id];
                          return (
                            <div className="w-[94%] rounded-[13px] bg-amber-50/70 dark:bg-amber-500/10 border-2 border-amber-300 dark:border-amber-500/50 p-3 space-y-2">
                              <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                                <span className="inline-flex items-center gap-1 font-heading font-extrabold text-amber-900 dark:text-amber-200">
                                  <ClipboardCheck size={13.5} strokeWidth={2.2} aria-hidden="true" />
                                  <span>Giao nhiệm vụ 1 chạm • Lớp {ap.class_code}</span>
                                </span>
                                <span className="font-mono text-ink-secondary">
                                  Hạn {ap.due_days || 3} ngày · {ap.assessment_type || 'TX'}
                                </span>
                              </div>
                              <p className="text-[12.5px] font-heading font-extrabold text-ink leading-snug">
                                {ap.title}
                              </p>
                              {ap.description && (
                                <p className="text-[11.5px] text-ink-secondary leading-relaxed line-clamp-2">
                                  {ap.description}
                                </p>
                              )}
                              <div className="flex flex-wrap items-center gap-2 pt-0.5">
                                {aState?.status === 'sent' ? (
                                  <>
                                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-[10px] bg-success-soft border border-emerald-400 text-success text-[11.5px] font-heading font-extrabold">
                                      <CheckCircle2 size={13} strokeWidth={2.2} aria-hidden="true" />
                                      <span>Đã giao cho lớp {aState.classCode}</span>
                                    </span>
                                    <button
                                      type="button"
                                      onClick={() => handleActionRoute(aState.route)}
                                      className="inline-flex items-center gap-1 text-[11.5px] font-heading font-extrabold text-primary hover:underline cursor-pointer"
                                    >
                                      <span>Mở lớp ngay</span>
                                      <ArrowUpRight size={13} strokeWidth={2.2} aria-hidden="true" />
                                    </button>
                                  </>
                                ) : (
                                  <button
                                    type="button"
                                    disabled={aState?.status === 'sending'}
                                    onClick={() => handleQuickTeacherAssignment(msg.msg_id, ap)}
                                    className="btn-tactile-primary inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] border-2 text-[11.5px] font-heading font-extrabold cursor-pointer"
                                  >
                                    <Send size={12.5} strokeWidth={2.2} aria-hidden="true" />
                                    <span>
                                      {aState?.status === 'sending' ? 'Đang giao bài...' : 'Giao ngay cho lớp'}
                                    </span>
                                  </button>
                                )}
                              </div>
                            </div>
                          );
                        })()}

                        {/* NHÃN BẢO VỆ QUYỀN RIÊNG TƯ (AI RBAC GUARD) */}
                        {!isUser && msg.rbac_guarded && (
                          <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-ai-soft border border-amber-300 dark:border-amber-600/60 text-ai text-[11px] font-heading font-extrabold">
                            <ShieldCheck size={12.5} strokeWidth={2.2} aria-hidden="true" />
                            <span>AI RBAC Guard: Đã bảo vệ dữ liệu riêng tư lớp học</span>
                          </div>
                        )}

                        {/* NÚT TOOL-CALLING 1 CHẠM (LƯU THẺ SM-2 / MỞ POMODORO) */}
                        {!isUser && Array.isArray(msg.tool_cards) && msg.tool_cards.length > 0 && (
                          <div className="flex flex-wrap gap-1.5 max-w-[94%]">
                            {msg.tool_cards.map((tool, tIdx) => {
                              const cardKey = `${msg.msg_id}-${tIdx}`;
                              if (tool.type === 'QUICK_FLASHCARD') {
                                const st = savedCards[cardKey];
                                return (
                                  <button
                                    key={cardKey}
                                    type="button"
                                    disabled={Boolean(st)}
                                    onClick={() => handleQuickFlashcard(cardKey, tool)}
                                    className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-[10px] border text-[11.5px] font-heading font-extrabold transition cursor-pointer ${
                                      st === 'saved'
                                        ? 'bg-success-soft border-emerald-400 text-success cursor-default'
                                        : 'bg-amber-50 border-amber-300 text-amber-900 hover:bg-amber-100 dark:bg-amber-500/20 dark:border-amber-400/50 dark:text-amber-200'
                                    }`}
                                  >
                                    {st === 'saved' ? (
                                      <CheckCircle2 size={13} strokeWidth={2.2} aria-hidden="true" />
                                    ) : (
                                      <BookmarkPlus size={13} strokeWidth={2.2} aria-hidden="true" />
                                    )}
                                    <span>
                                      {st === 'saving'
                                        ? 'Đang lưu...'
                                        : st === 'saved'
                                          ? 'Đã lưu SM-2'
                                          : tool.label || 'Lưu thành thẻ SM-2'}
                                    </span>
                                  </button>
                                );
                              }
                              if (tool.type === 'OPEN_FOCUS') {
                                return (
                                  <button
                                    key={cardKey}
                                    type="button"
                                    onClick={() => handleActionRoute(tool.route)}
                                    className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-[10px] bg-emerald-50 border border-emerald-300 text-emerald-800 hover:bg-emerald-100 dark:bg-emerald-500/20 dark:border-emerald-400/50 dark:text-emerald-200 text-[11.5px] font-heading font-extrabold cursor-pointer"
                                  >
                                    <Timer size={13} strokeWidth={2.2} aria-hidden="true" />
                                    <span>{tool.label}</span>
                                  </button>
                                );
                              }
                              return null;
                            })}
                          </div>
                        )}

                        {/* Nút điều hướng hành động */}
                        {!isUser && Array.isArray(msg.action_links) && msg.action_links.length > 0 && (
                          <div className="flex flex-wrap gap-1.5 max-w-[94%]">
                            {msg.action_links.map((lnk, idx) => (
                              <button
                                key={`${lnk.route}-${idx}`}
                                type="button"
                                onClick={() => handleActionRoute(lnk.route)}
                                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-[10px] bg-primary-soft border border-primary/40 text-primary hover:bg-primary-solid hover:text-white text-[11.5px] font-heading font-extrabold transition cursor-pointer"
                              >
                                <span>{lnk.label}</span>
                                <ArrowUpRight size={13} strokeWidth={2.2} aria-hidden="true" />
                              </button>
                            ))}
                          </div>
                        )}

                        {/* Thẻ trích dẫn Hybrid RAG */}
                        {!isUser && Array.isArray(msg.citations) && msg.citations.length > 0 && (
                          <div className="w-[94%] space-y-1.5">
                            {msg.citations.slice(0, 2).map((c, idx) => (
                              <button
                                key={`${c.source_type}-${c.source_id}-${idx}`}
                                type="button"
                                onClick={() => handleActionRoute(c.route)}
                                className="w-full text-left px-2.5 py-2 rounded-[10px] bg-surface border border-borderline hover:border-primary/60 flex items-center justify-between gap-2 transition cursor-pointer"
                              >
                                <div className="min-w-0">
                                  <span className="inline-flex items-center gap-1 text-[10.5px] font-heading font-extrabold text-primary">
                                    <BookOpen size={11} strokeWidth={2.2} aria-hidden="true" />
                                    <span>{c.category || c.source_type}</span>
                                  </span>
                                  <p className="text-[12px] font-semibold text-ink truncate">{c.title}</p>
                                </div>
                                <span className="text-[11px] font-mono font-bold text-ink-muted shrink-0 tabular-nums">
                                  {c.similarity_pct}%
                                </span>
                              </button>
                            ))}
                          </div>
                        )}

                        {/* Thanh chân tin nhắn AI: Cách Pando suy luận + Đọc TTS + Phản hồi Hữu ích/Chưa đúng ý */}
                        {!isUser && (
                          <div className="w-[94%] space-y-1.5">
                            <div className="flex flex-wrap items-center justify-between gap-2 px-0.5 text-[10.5px] text-ink-muted">
                              <button
                                type="button"
                                onClick={() =>
                                  setOpenTraces((prev) => ({ ...prev, [msg.msg_id]: !prev[msg.msg_id] }))
                                }
                                className="inline-flex items-center gap-1 font-mono hover:text-primary cursor-pointer tabular-nums"
                              >
                                <BrainCircuit size={12} strokeWidth={2} aria-hidden="true" />
                                <span>
                                  {msg.intent_label_vi || 'Pando AI'}
                                  {msg.confidence ? ` · ${Math.round(Number(msg.confidence) * 100)}%` : ''}
                                  {msg.latency_ms ? ` · ${msg.latency_ms}ms` : ''}
                                </span>
                                {trace && (traceOpen ? <ChevronUp size={12} /> : <ChevronDown size={12} />)}
                              </button>

                              <div className="flex items-center gap-1">
                                {ttsAvailable && (
                                  <button
                                    type="button"
                                    onClick={() => handleSpeakMessage(msg)}
                                    title={speakingMsgId === msg.msg_id ? 'Dừng đọc' : 'Nghe Pando đọc câu trả lời'}
                                    aria-label="Nghe đọc câu trả lời"
                                    className={`p-1 rounded-md hover:bg-subtle cursor-pointer ${
                                      speakingMsgId === msg.msg_id ? 'text-primary' : 'text-ink-muted hover:text-ink'
                                    }`}
                                  >
                                    {speakingMsgId === msg.msg_id ? <VolumeX size={13} /> : <Volume2 size={13} />}
                                  </button>
                                )}
                                {typeof msg.msg_id === 'number' && (
                                  <>
                                    <button
                                      type="button"
                                      onClick={() => handleRateMessage(msg.msg_id, 1)}
                                      title="Câu trả lời hữu ích"
                                      aria-label="Đánh giá hữu ích"
                                      className={`p-1 rounded-md hover:bg-subtle cursor-pointer ${
                                        msg.user_rating === 1 ? 'text-success bg-success-soft' : 'text-ink-muted hover:text-success'
                                      }`}
                                    >
                                      <ThumbsUp size={12.5} strokeWidth={2.1} />
                                    </button>
                                    <button
                                      type="button"
                                      onClick={() => handleRateMessage(msg.msg_id, -1)}
                                      title="Chưa đúng ý (gửi vào hàng đợi Active Learning)"
                                      aria-label="Đánh giá chưa đúng ý"
                                      className={`p-1 rounded-md hover:bg-subtle cursor-pointer ${
                                        msg.user_rating === -1 ? 'text-danger bg-danger-soft' : 'text-ink-muted hover:text-danger'
                                      }`}
                                    >
                                      <ThumbsDown size={12.5} strokeWidth={2.1} />
                                    </button>
                                  </>
                                )}
                              </div>
                            </div>

                            {/* Hộp mở gọn "Cách Pando suy luận" (AI Reasoning Trace) */}
                            {trace && traceOpen && (
                              <div className="rounded-[10px] bg-canvas border border-borderline px-3 py-2 text-[11px] space-y-1 text-ink-secondary tabular-nums">
                                <p className="font-heading font-extrabold text-primary">Cách Pando suy luận (Agentic Trace)</p>
                                <p>
                                  • <b>Ý định NLP:</b> <code className="font-mono">{trace.intent}</code> ({Math.round(Number(trace.confidence || 0) * 100)}%)
                                </p>
                                <p>
                                  • <b>Thực thể trích xuất:</b>{' '}
                                  {trace.extracted_slots?.summary_chips?.length > 0
                                    ? trace.extracted_slots.summary_chips.join(' · ')
                                    : 'Không có thực thể chuyên biệt'}
                                </p>
                                <p>
                                  • <b>Trí nhớ đa lượt:</b>{' '}
                                  {trace.memory_used
                                    ? `Đang nối tiếp chủ đề "${trace.memory_topic || 'lượt trước'}"`
                                    : 'Truy vấn độc lập'}
                                </p>
                                <p>
                                  • <b>Hybrid RAG:</b> {trace.retrieval_mode || 'HYBRID_SPARSE_DENSE_RRF'} · {trace.rag_chunks_hit ?? 0} nguồn khớp
                                  {trace.top_rrf_score ? ` · RRF=${trace.top_rrf_score}` : ''}
                                  {trace.latency_ms ? ` · ${trace.latency_ms}ms` : ''}
                                </p>
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    );
                  })
                )}

                {sending && (
                  <div className="flex items-center gap-2.5 px-3 py-2 rounded-[14px] bg-subtle border border-borderline w-fit text-[12.5px] text-ink-secondary">
                    <Loader2 size={14} className="animate-spin text-primary" aria-hidden="true" />
                    <span>Pando đang phân tích 16 ý định NLP &amp; truy hồi Hybrid RRF...</span>
                  </div>
                )}
                <div ref={chatBottomRef} />
              </div>

              {/* Khung nhập câu hỏi + nút Micro giọng nói Tiếng Việt */}
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  handleSendMessage();
                }}
                className="p-3 bg-subtle border-t-2 border-borderline flex items-center gap-2 shrink-0"
              >
                {speechRecAvailable && (
                  <button
                    type="button"
                    onClick={handleToggleVoiceInput}
                    title={listeningVoice ? 'Đang nghe giọng nói Tiếng Việt (bấm để dừng)' : 'Nhập câu hỏi bằng giọng nói (vi-VN)'}
                    aria-label="Nhập câu hỏi bằng giọng nói"
                    className={`p-2 rounded-[12px] border-2 transition cursor-pointer shrink-0 ${
                      listeningVoice
                        ? 'bg-danger text-white border-red-700 animate-pulse'
                        : 'bg-surface text-ink-secondary border-borderline hover:text-primary hover:border-primary'
                    }`}
                  >
                    {listeningVoice ? <MicOff size={15} strokeWidth={2.2} /> : <Mic size={15} strokeWidth={2.2} />}
                  </button>
                )}
                <input
                  ref={inputRef}
                  type="text"
                  maxLength={1000}
                  value={inputText}
                  onChange={(e) => setInputText(e.target.value)}
                  placeholder={
                    isTeacherOrAdmin
                      ? 'Phân tích lớp, kèm cặp HS yếu, soạn 5E/đề 2025 hoặc giao bài...'
                      : 'Hỏi Pando, so sánh, đố quiz hoặc tạo thẻ SM-2...'
                  }
                  className="flex-1 px-3 py-2 rounded-[12px] bg-surface border-2 border-borderline text-[13px] text-ink placeholder:text-ink-muted focus:outline-none focus:border-primary"
                />
                <button
                  type="submit"
                  disabled={sending || !inputText.trim()}
                  aria-label="Gửi câu hỏi tới Pando"
                  className="btn-tactile-primary px-3.5 py-2 rounded-[12px] border-2 inline-flex items-center justify-center cursor-pointer"
                >
                  <Send size={15} strokeWidth={2.2} aria-hidden="true" />
                </button>
              </form>
            </div>
          )}

          {/* ================= TAB 2: BẢN NHÁP & GIÁO ÁN (GV/ADMIN) HOẶC KẾ HOẠCH (HS) ================= */}
          {activeTab === 'plan' && isTeacherOrAdmin && (
            <div className="flex-1 overflow-y-auto p-3.5 space-y-3">
              {loadingDrafts ? (
                <div className="space-y-2.5" role="status" aria-busy="true">
                  <div className="skeleton-shimmer h-16 w-full rounded-[12px]" />
                  <div className="skeleton-shimmer h-20 w-full rounded-[12px]" />
                </div>
              ) : teacherDrafts.length === 0 ? (
                <div className="space-y-3">
                  <EmptyStateCard
                    compact
                    mood="focus"
                    title="Kho Bản nháp & Giáo án đang trống"
                    description="Nhờ Trợ lý Sư phạm Pando soạn nhanh Giáo án 5E (CV 3089), Ma trận Đề 2025 hoặc Kế hoạch kèm cặp 1-1 rồi bấm Lưu bản nháp!"
                  />
                  <div className="grid grid-cols-1 gap-2">
                    {[
                      {
                        label: 'Soạn giáo án 5E (Định luật Ôm)',
                        prompt: 'Soạn khung giáo án 5E bài Định luật Ôm môn Vật lý lớp 9',
                      },
                      {
                        label: 'Tạo ma trận đề thi 2025 (Vật lý 10)',
                        prompt: 'Tạo ma trận đề thi chuẩn 2025 môn Vật lý lớp 10',
                      },
                      {
                        label: 'Lập kế hoạch kèm cặp HS yếu nhất lớp',
                        prompt: 'Lập kế hoạch kèm cặp 1-1 cho học sinh yếu nhất lớp',
                      },
                    ].map((preset) => (
                      <button
                        key={preset.label}
                        type="button"
                        disabled={sending}
                        onClick={() => handleSendMessage(preset.prompt)}
                        className="btn-tactile-primary px-3.5 py-2 rounded-[12px] border-2 text-[12.5px] font-heading font-extrabold flex items-center justify-center gap-2 cursor-pointer"
                      >
                        <FileText size={14} strokeWidth={2.2} aria-hidden="true" />
                        <span>{preset.label}</span>
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                teacherDrafts.map((dr) => {
                  const dMeta = DRAFT_TYPE_LABELS[dr.draft_type] || DRAFT_TYPE_LABELS.LESSON_5E;
                  const isOpen = expandedDraftId === dr.draft_id;
                  return (
                    <article
                      key={dr.draft_id}
                      className="rounded-[14px] bg-surface border-2 border-borderline p-3 space-y-2"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div className="min-w-0 space-y-1">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span className={`px-2 py-0.5 rounded-full text-[10.5px] font-heading font-extrabold border ${dMeta.cls}`}>
                              {dMeta.label}
                            </span>
                            {dr.subject_tag && (
                              <span className="text-[11px] font-semibold text-ink-secondary">{dr.subject_tag}</span>
                            )}
                            {dr.grade_level && (
                              <span className="text-[11px] font-mono text-ink-muted">· Lớp {dr.grade_level}</span>
                            )}
                          </div>
                          <h4 className="font-heading text-[13px] font-extrabold text-ink leading-snug">
                            {dr.title}
                          </h4>
                          {dr.target_student_name && (
                            <p className="text-[11.5px] text-ink-secondary">
                              Học sinh mục tiêu: <b className="text-ink">{dr.target_student_name}</b>
                            </p>
                          )}
                        </div>
                        <button
                          type="button"
                          disabled={deletingDraftId === dr.draft_id}
                          onClick={() => handleDeleteTeacherDraft(dr.draft_id)}
                          title="Xóa bản nháp này"
                          aria-label="Xóa bản nháp"
                          className="p-1.5 rounded-[9px] text-ink-muted hover:text-danger hover:bg-danger-soft transition cursor-pointer shrink-0"
                        >
                          <Trash2 size={14} strokeWidth={2} aria-hidden="true" />
                        </button>
                      </div>

                      <div className="flex flex-wrap items-center justify-between gap-2 pt-0.5">
                        <button
                          type="button"
                          onClick={() => setExpandedDraftId(isOpen ? null : dr.draft_id)}
                          className="inline-flex items-center gap-1 text-[11.5px] font-heading font-extrabold text-primary hover:underline cursor-pointer"
                        >
                          <span>{isOpen ? 'Thu gọn nội dung' : 'Xem chi tiết Markdown + KaTeX'}</span>
                          {isOpen ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
                        </button>
                        <button
                          type="button"
                          onClick={() => handleCopyMarkdown(dr.content_markdown)}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded-[8px] bg-subtle border border-borderline hover:border-primary text-[11px] font-heading font-bold text-ink-secondary hover:text-primary cursor-pointer"
                        >
                          <Copy size={12} strokeWidth={2.2} aria-hidden="true" />
                          <span>Sao chép</span>
                        </button>
                      </div>

                      {isOpen && (
                        <div className="pt-2 border-t border-bordersubtle">
                          <MathMarkdown content={dr.content_markdown} className="text-[12.5px]" />
                        </div>
                      )}
                    </article>
                  );
                })
              )}
            </div>
          )}

          {/* ================= TAB 2 (HỌC SINH): KẾ HOẠCH HỌC TẬP ================= */}
          {activeTab === 'plan' && !isTeacherOrAdmin && (
            <div className="flex-1 overflow-y-auto p-3.5 space-y-3.5">
              {loadingPlan ? (
                <div className="space-y-2.5" role="status" aria-busy="true">
                  <div className="skeleton-shimmer h-16 w-full rounded-[12px]" />
                  <div className="skeleton-shimmer h-20 w-full rounded-[12px]" />
                  <div className="skeleton-shimmer h-20 w-full rounded-[12px]" />
                </div>
              ) : !activePlan ? (
                <div className="space-y-3">
                  <EmptyStateCard
                    compact
                    mood="thinking"
                    title="Chưa có kế hoạch học tập nào"
                    description="Chọn 1 khung thời gian bên dưới để Pando tự động tạo checklist cá nhân hóa từ lỗ hổng ML, thẻ SM-2 và bài học của bạn."
                  />
                  <div className="grid grid-cols-1 gap-2">
                    {QUICK_PLAN_PRESETS.map((preset) => (
                      <button
                        key={preset.label}
                        type="button"
                        disabled={generatingPlan}
                        onClick={() => handleGeneratePlan(preset.days, preset.focus)}
                        className="btn-tactile-primary px-4 py-2 rounded-[12px] border-2 text-[13px] font-heading font-extrabold flex items-center justify-center gap-2 cursor-pointer"
                      >
                        <CalendarCheck size={15} strokeWidth={2.2} aria-hidden="true" />
                        <span>{generatingPlan ? 'Đang thiết kế lộ trình...' : `Tạo nhanh: ${preset.label}`}</span>
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                <>
                  <div className="rounded-[14px] bg-subtle border-2 border-borderline p-3.5 space-y-2.5">
                    <div className="min-w-0">
                      <h3 className="font-heading text-[14.5px] font-extrabold text-ink leading-snug">
                        {activePlan.title}
                      </h3>
                      <p className="text-[12px] text-ink-secondary mt-0.5 leading-relaxed">
                        {activePlan.summary_vi}
                      </p>
                    </div>

                    <div className="space-y-1">
                      <div className="flex items-center justify-between text-[12px] font-heading font-extrabold tabular-nums">
                        <span className="text-primary">
                          Tiến độ: {activePlan.progress_pct}% ({activePlan.done_items}/{activePlan.total_items} việc)
                        </span>
                        <span className="inline-flex items-center gap-1 text-amber-700 dark:text-amber-300">
                          <Award size={12.5} strokeWidth={2.2} aria-hidden="true" />
                          <span>XP hôm nay: {planXpSlots.used}/{planXpSlots.max}</span>
                        </span>
                      </div>
                      <div className="progress-tactile-track">
                        <div
                          className="progress-tactile-fill bg-primary-solid"
                          style={{ width: `${Math.max(4, activePlan.progress_pct)}%` }}
                        />
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-1.5 pt-1">
                      <span className="text-[11px] font-bold text-ink-muted inline-flex items-center gap-1">
                        <RotateCcw size={11.5} strokeWidth={2} aria-hidden="true" />
                        Tạo lại:
                      </span>
                      {QUICK_PLAN_PRESETS.map((preset) => (
                        <button
                          key={preset.label}
                          type="button"
                          disabled={generatingPlan}
                          onClick={() => handleGeneratePlan(preset.days, preset.focus)}
                          className="px-2 py-0.5 rounded-lg bg-surface border border-borderline hover:border-primary text-[11px] font-heading font-bold text-ink-secondary hover:text-primary cursor-pointer"
                        >
                          {preset.days} ngày
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="space-y-3">
                    {groupedPlanDays.map(([dayNum, dayItems]) => (
                      <div key={dayNum} className="space-y-1.5">
                        <p className="text-[11.5px] font-heading font-extrabold uppercase tracking-wider text-primary px-1">
                          Ngày {dayNum}
                        </p>
                        <div className="space-y-2">
                          {dayItems.map((it) => (
                            <div
                              key={it.item_id}
                              className={`rounded-[12px] p-3 border-2 transition ${
                                it.is_completed
                                  ? 'bg-success-soft/60 border-emerald-300 dark:border-emerald-700/70'
                                  : 'bg-surface border-borderline'
                              }`}
                            >
                              <div className="flex items-start gap-2.5">
                                <button
                                  type="button"
                                  disabled={togglingItemId === it.item_id}
                                  onClick={() => handleToggleItem(it)}
                                  aria-label={it.is_completed ? 'Bỏ đánh dấu hoàn thành' : 'Đánh dấu hoàn thành'}
                                  className="mt-0.5 shrink-0 cursor-pointer"
                                >
                                  {it.is_completed ? (
                                    <CheckCircle2 size={19} strokeWidth={2.2} className="text-success" />
                                  ) : (
                                    <Circle size={19} strokeWidth={2} className="text-ink-muted hover:text-primary" />
                                  )}
                                </button>
                                <div className="min-w-0 flex-1 space-y-1">
                                  <p
                                    className={`text-[13px] font-semibold leading-snug ${
                                      it.is_completed ? 'line-through text-ink-muted' : 'text-ink'
                                    }`}
                                  >
                                    {it.task_title}
                                  </p>
                                  {it.task_detail && (
                                    <p className="text-[11.5px] text-ink-secondary leading-relaxed">
                                      {it.task_detail}
                                    </p>
                                  )}
                                  <div className="flex items-center justify-between gap-2 pt-0.5">
                                    <span className="inline-flex items-center gap-1 text-[11px] text-ink-muted tabular-nums">
                                      <Clock size={11.5} strokeWidth={2} aria-hidden="true" />
                                      <span>~{it.estimated_minutes} phút</span>
                                    </span>
                                    {it.target_route && (
                                      <button
                                        type="button"
                                        onClick={() => handleActionRoute(it.target_route)}
                                        className="inline-flex items-center gap-1 text-[11.5px] font-heading font-extrabold text-primary hover:underline cursor-pointer"
                                      >
                                        <span>Mở ngay</span>
                                        <ArrowUpRight size={12.5} strokeWidth={2.2} aria-hidden="true" />
                                      </button>
                                    )}
                                  </div>
                                </div>
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </div>
          )}

          {/* ================= TAB 3: NHẮC NHỞ CHỦ ĐỘNG ================= */}
          {activeTab === 'reminders' && (
            <div className="flex-1 overflow-y-auto p-3.5 space-y-3">
              {loadingReminders ? (
                <div className="space-y-2.5" role="status" aria-busy="true">
                  <div className="skeleton-shimmer h-20 w-full rounded-[12px]" />
                  <div className="skeleton-shimmer h-20 w-full rounded-[12px]" />
                </div>
              ) : reminders.length === 0 ? (
                <EmptyStateCard
                  compact
                  mood="cheer"
                  title="Không còn nhắc nhở tồn đọng"
                  description="Tuyệt vời! Bạn đã hoàn thành gọn gàng mọi đầu việc ưu tiên hôm nay."
                />
              ) : (
                reminders.map((rem) => {
                  const pMeta = PRIORITY_STYLES[rem.priority] || PRIORITY_STYLES.LOW;
                  return (
                    <article
                      key={rem.id}
                      className="rounded-[14px] bg-surface border-2 border-borderline p-3.5 space-y-2"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-[11px] font-heading font-extrabold uppercase tracking-wider text-ink-muted">
                          {rem.category}
                        </span>
                        <span className={`px-2 py-0.5 rounded-full text-[10.5px] font-heading font-extrabold border ${pMeta.badge}`}>
                          Ưu tiên: {pMeta.label}
                        </span>
                      </div>
                      <h4 className="font-heading text-[13.5px] font-extrabold text-ink leading-snug">
                        {rem.title}
                      </h4>
                      <p className="text-[12px] text-ink-secondary leading-relaxed">{rem.detail}</p>
                      {rem.target_route && (
                        <div className="pt-0.5">
                          <button
                            type="button"
                            onClick={() => handleActionRoute(rem.target_route)}
                            className="btn-tactile-primary inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] border-2 text-[12px] font-heading font-extrabold cursor-pointer"
                          >
                            <span>{rem.action_label || 'Thực hiện ngay'}</span>
                            <ArrowUpRight size={13.5} strokeWidth={2.2} aria-hidden="true" />
                          </button>
                        </div>
                      )}
                    </article>
                  );
                })
              )}
            </div>
          )}
        </section>
      )}

      {/* Nút nổi Gấu trúc Pando góc dưới phải (Alt + P) */}
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        aria-expanded={open}
        aria-label={`Mở hoặc đóng ${copilotHeaderTitle} (Alt+P)`}
        title={`${copilotHeaderTitle} (Alt + P)`}
        className="relative group flex items-center gap-2 pl-2 pr-4 py-1.5 rounded-full bg-surface border-2 border-primary shadow-[0_4px_0_0_var(--color-primary-lip)] hover:-translate-y-0.5 active:translate-y-0.5 transition cursor-pointer"
      >
        <span className="w-10 h-10 rounded-full bg-primary-soft border border-primary/35 flex items-center justify-center shrink-0 overflow-hidden">
          <StemMascot
            size="sm"
            mood={open ? 'cheer' : isTeacherOrAdmin ? 'focus' : urgentCount > 0 ? 'focus' : 'wave'}
          />
        </span>
        <span className="text-left">
          <span className="block font-heading text-[13.5px] font-extrabold text-ink leading-tight">
            {copilotFabTitle}
          </span>
          <span className="block text-[10.5px] font-semibold text-ink-muted leading-tight">
            {copilotFabSubtitle}
          </span>
        </span>
        {urgentCount > 0 && (
          <span
            aria-label={`${urgentCount} nhắc nhở ưu tiên`}
            className="absolute -top-1.5 -right-1.5 min-w-[22px] h-[22px] px-1 rounded-full bg-accent text-white border-2 border-surface font-heading text-[11px] font-extrabold flex items-center justify-center tabular-nums shadow-sm"
          >
            {urgentCount}
          </span>
        )}
      </button>
    </div>
  );
}
