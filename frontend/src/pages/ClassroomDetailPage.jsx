import React, { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  AlertCircle,
  ArrowLeft,
  BookOpen,
  Check,
  CheckCircle2,
  ClipboardCheck,
  ClipboardList,
  Clock,
  Copy,
  Download,
  Eye,
  FlaskConical,
  MessageSquare,
  Plus,
  Send,
  ShieldCheck,
  Table2,
  Users,
} from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import MathMarkdown from '../components/UI/MathMarkdown';
import { CardSkeleton } from '../components/UI/Skeleton';
import { useToast } from '../components/UI/Toast';
import { TT22_RANK_META, formatDateTimeVN } from '../constants/stemConstants';
import api from '../services/api';

const TABS = [
  { id: 'assignments', label: 'Nhiệm vụ & Hạn nộp', Icon: ClipboardList },
  { id: 'gradebook', label: 'Sổ điểm TT22', Icon: Table2 },
  { id: 'discussions', label: 'Hỏi–Đáp KaTeX', Icon: MessageSquare },
  { id: 'members', label: 'Thành viên lớp', Icon: Users },
];

const STATE_STYLES = {
  COMPLETED: 'bg-success-soft text-success border-emerald-300 dark:border-emerald-800',
  LATE: 'bg-ai-soft text-ai border-amber-300 dark:border-amber-800',
  OVERDUE: 'bg-danger-soft text-danger border-red-300 dark:border-red-800',
  IN_PROGRESS: 'bg-primary-soft text-primary border-blue-200 dark:border-blue-800',
};

export default function ClassroomDetailPage() {
  const { classId } = useParams();
  const { showToast } = useToast();

  const [detail, setDetail] = useState(null);
  const [activeTab, setActiveTab] = useState('assignments');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [copiedCode, setCopiedCode] = useState(false);

  // Dữ liệu tham chiếu khi Giáo viên giao nhiệm vụ
  const [lessonsList, setLessonsList] = useState([]);
  const [simsList, setSimsList] = useState([]);
  const [quizzesList, setQuizzesList] = useState([]);
  const [showAssignForm, setShowAssignForm] = useState(false);
  const [creatingAssign, setCreatingAssign] = useState(false);
  const [assignForm, setAssignForm] = useState({
    title: '',
    instructions: '',
    lesson_id: '',
    sim_id: '',
    quiz_id: '',
    due_at: new Date(Date.now() + 7 * 86400 * 1000).toISOString().slice(0, 16),
  });

  // Hoàn thành nhiệm vụ (Học sinh)
  const [noteByAssign, setNoteByAssign] = useState({});
  const [submittingAssignId, setSubmittingAssignId] = useState(null);

  // Diễn đàn Hỏi–Đáp KaTeX
  const [postTitle, setPostTitle] = useState('');
  const [postBody, setPostBody] = useState('');
  const [previewPost, setPreviewPost] = useState(false);
  const [postingThread, setPostingThread] = useState(false);
  const [replyDrafts, setReplyDrafts] = useState({});
  const [replyPreviewId, setReplyPreviewId] = useState(null);
  const [sendingReplyId, setSendingReplyId] = useState(null);

  // Sổ điểm Thông tư 22/2021/TT-BGDĐT
  const [gradebookSem, setGradebookSem] = useState(1);
  const [gradebook, setGradebook] = useState(null);
  const [loadingGradebook, setLoadingGradebook] = useState(false);
  const [showGradeForm, setShowGradeForm] = useState(false);
  const [savingGrade, setSavingGrade] = useState(false);
  const [gradeForm, setGradeForm] = useState({
    user_id: '',
    assessment_type: 'TX',
    score: '8.0',
    title: '',
    note: '',
  });

  const loadDetail = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.get(`/classrooms/${classId}`);
      setDetail(res.data);
      if (res.data?.is_teacher_view) {
        const [lesRes, simRes, qzRes] = await Promise.all([
          api.get('/lessons').catch(() => ({ data: [] })),
          api.get('/simulations').catch(() => ({ data: [] })),
          api.get('/quizzes').catch(() => ({ data: [] })),
        ]);
        setLessonsList(Array.isArray(lesRes.data) ? lesRes.data : []);
        setSimsList(Array.isArray(simRes.data) ? simRes.data : []);
        setQuizzesList(Array.isArray(qzRes.data) ? qzRes.data : []);
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Không thể truy cập lớp học này.');
    } finally {
      setLoading(false);
    }
  }, [classId]);

  useEffect(() => {
    loadDetail();
  }, [loadDetail]);

  const loadGradebook = useCallback(async () => {
    setLoadingGradebook(true);
    try {
      const res = await api.get(`/classrooms/${classId}/gradebook`, {
        params: { semester: gradebookSem },
      });
      setGradebook(res.data);
      setGradeForm((prev) => ({
        ...prev,
        user_id: prev.user_id || String(res.data?.rows?.[0]?.user_id || ''),
      }));
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không tải được Sổ điểm Thông tư 22.', 'error');
    } finally {
      setLoadingGradebook(false);
    }
  }, [classId, gradebookSem, showToast]);

  useEffect(() => {
    if (activeTab === 'gradebook' && detail) {
      loadGradebook();
    }
  }, [activeTab, detail, loadGradebook]);

  const handleAddManualGrade = async (e) => {
    e.preventDefault();
    if (!gradeForm.user_id || !gradeForm.title.trim()) return;
    setSavingGrade(true);
    try {
      await api.post(`/classrooms/${classId}/gradebook/manual`, {
        user_id: Number(gradeForm.user_id),
        semester: Number(gradebookSem),
        assessment_type: gradeForm.assessment_type,
        score: Number(gradeForm.score),
        title: gradeForm.title.trim(),
        note: gradeForm.note.trim() || null,
      });
      showToast('Đã ghi nhận cột điểm vào Sổ điểm Thông tư 22.', 'success');
      setGradeForm((prev) => ({ ...prev, title: '', note: '', score: '8.0' }));
      setShowGradeForm(false);
      await loadGradebook();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể lưu cột điểm.', 'error');
    } finally {
      setSavingGrade(false);
    }
  };

  const handleExportGradebookCsv = async () => {
    try {
      const res = await api.get(`/classrooms/${classId}/gradebook/export-csv`, {
        params: { semester: gradebookSem },
        responseType: 'blob',
      });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement('a');
      a.href = url;
      a.download = `so_diem_tt22_${cls?.join_code || classId}_hk${gradebookSem}.csv`;
      a.click();
      URL.revokeObjectURL(url);
      showToast('Đã xuất Sổ điểm Thông tư 22 (CSV UTF-8 BOM).', 'success');
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể xuất Sổ điểm CSV.', 'error');
    }
  };

  const cls = detail?.classroom;
  const isTeacher = Boolean(detail?.is_teacher_view);

  const copyCode = () => {
    if (!cls?.join_code || !navigator.clipboard) return;
    navigator.clipboard.writeText(cls.join_code).then(() => {
      setCopiedCode(true);
      showToast(`Đã sao chép mã lớp ${cls.join_code}`, 'info');
      window.setTimeout(() => setCopiedCode(false), 1800);
    });
  };

  const handleExportCsv = async () => {
    try {
      const res = await api.get(`/classrooms/${classId}/export-csv`, { responseType: 'blob' });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement('a');
      a.href = url;
      a.download = `lop_${cls?.join_code || classId}_tien_do.csv`;
      a.click();
      URL.revokeObjectURL(url);
      showToast('Đã xuất báo cáo tiến độ lớp học dạng CSV UTF-8.', 'success');
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể xuất file CSV.', 'error');
    }
  };

  const handleCreateAssignment = async (e) => {
    e.preventDefault();
    if (!assignForm.title.trim()) return;
    setCreatingAssign(true);
    try {
      await api.post(`/classrooms/${classId}/assignments`, {
        title: assignForm.title.trim(),
        instructions: assignForm.instructions.trim() || null,
        lesson_id: assignForm.lesson_id ? Number(assignForm.lesson_id) : null,
        sim_id: assignForm.sim_id ? Number(assignForm.sim_id) : null,
        quiz_id: assignForm.quiz_id ? Number(assignForm.quiz_id) : null,
        due_at: assignForm.due_at,
      });
      showToast('Đã giao nhiệm vụ mới cho toàn lớp!', 'success');
      setShowAssignForm(false);
      setAssignForm({
        title: '',
        instructions: '',
        lesson_id: '',
        sim_id: '',
        quiz_id: '',
        due_at: new Date(Date.now() + 7 * 86400 * 1000).toISOString().slice(0, 16),
      });
      await loadDetail();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không giao được nhiệm vụ.', 'error');
    } finally {
      setCreatingAssign(false);
    }
  };

  const handleCompleteAssignment = async (assignmentId) => {
    setSubmittingAssignId(assignmentId);
    try {
      const res = await api.post(`/classrooms/assignments/${assignmentId}/complete`, {
        note: (noteByAssign[assignmentId] || '').trim() || null,
      });
      const xpNote = res.data?.xp_earned > 0 ? ` (+${res.data.xp_earned} XP)` : '';
      showToast(`Đã ghi nhận hoàn thành nhiệm vụ${xpNote}!`, 'success');
      if (typeof window !== 'undefined') {
        window.dispatchEvent(new CustomEvent('stem:celebrate'));
      }
      await loadDetail();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể nộp nhiệm vụ.', 'error');
    } finally {
      setSubmittingAssignId(null);
    }
  };

  const handleCreatePost = async (e) => {
    e.preventDefault();
    if (!postTitle.trim() || !postBody.trim()) return;
    setPostingThread(true);
    try {
      await api.post(`/classrooms/${classId}/discussions`, {
        title: postTitle.trim(),
        content_md: postBody.trim(),
      });
      setPostTitle('');
      setPostBody('');
      setPreviewPost(false);
      showToast('Đã đăng câu hỏi học thuật lên diễn đàn lớp!', 'success');
      await loadDetail();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể đăng câu hỏi.', 'error');
    } finally {
      setPostingThread(false);
    }
  };

  const handleCreateReply = async (postId) => {
    const body = (replyDrafts[postId] || '').trim();
    if (!body) return;
    setSendingReplyId(postId);
    try {
      await api.post(`/classrooms/discussions/${postId}/replies`, { content_md: body });
      setReplyDrafts((prev) => ({ ...prev, [postId]: '' }));
      setReplyPreviewId(null);
      showToast('Đã gửi bình luận giải bài!', 'success');
      await loadDetail();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể gửi câu trả lời.', 'error');
    } finally {
      setSendingReplyId(null);
    }
  };

  const handleVerifyReply = async (replyId) => {
    try {
      const res = await api.patch(`/classrooms/replies/${replyId}/verify`);
      const xp = res.data?.xp_awarded_to_author
        ? ` (tặng +${res.data.xp_awarded_to_author} XP cho tác giả)`
        : '';
      showToast(`Đã xác nhận Lời giải chuẩn${xp}!`, 'success');
      await loadDetail();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể xác nhận lời giải.', 'error');
    }
  };

  return (
    <AppShell
      title={cls ? cls.name : 'Không gian Lớp học STEM'}
      actions={
        <div className="flex flex-wrap items-center gap-2">
          <Link
            to="/classrooms"
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] border border-borderline bg-surface hover:bg-subtle text-[12.5px] font-medium text-ink-secondary hover:text-ink"
          >
            <ArrowLeft size={14} strokeWidth={1.75} />
            <span>Danh sách lớp</span>
          </Link>
          {isTeacher && cls && (
            <button
              type="button"
              onClick={handleExportCsv}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] border border-borderline bg-surface hover:bg-subtle text-[12.5px] font-semibold text-primary"
            >
              <Download size={14} strokeWidth={1.75} />
              <span>Xuất CSV lớp</span>
            </button>
          )}
        </div>
      }
    >
      {error ? (
        <div className="card-paper p-8 text-center space-y-3">
          <AlertCircle size={30} className="mx-auto text-danger" />
          <p className="font-heading text-[16px] font-bold text-ink">{error}</p>
          <Link
            to="/classrooms"
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-[10px] bg-primary-solid text-white text-[13px] font-semibold"
          >
            <ArrowLeft size={14} /> Quay lại Danh sách lớp
          </Link>
        </div>
      ) : loading || !cls ? (
        <div className="space-y-4">
          <CardSkeleton lines={3} />
          <CardSkeleton lines={6} />
        </div>
      ) : (
        <div className="space-y-5">
          {/* Header thông tin lớp học */}
          <section className="card-paper blueprint-header p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
            <div className="space-y-1.5">
              <div className="flex flex-wrap items-center gap-2 text-[12px]">
                <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-surface border border-borderline font-semibold text-ink">
                  <span
                    className="w-2 h-2 rounded-full"
                    style={{ backgroundColor: cls.discipline_color || '#1D4ED8' }}
                  />
                  {cls.discipline_name}
                </span>
                <span className="px-2.5 py-0.5 rounded-full bg-surface border border-borderline text-ink-secondary font-medium">
                  Khối {cls.grade_level} • {cls.academic_year}
                </span>
                <button
                  type="button"
                  onClick={copyCode}
                  className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-primary-soft border border-primary/30 font-mono font-bold text-primary"
                >
                  <span>Mã lớp: {cls.join_code}</span>
                  {copiedCode ? <Check size={12} /> : <Copy size={12} />}
                </button>
              </div>
              <h2 className="font-heading text-[20px] font-extrabold text-ink">{cls.name}</h2>
              <p className="text-[13px] text-ink-secondary">
                Giáo viên phụ trách: <b className="text-ink">{cls.teacher_name}</b>
                {cls.description ? ` — ${cls.description}` : ''}
              </p>
            </div>

            <div className="flex items-center gap-4 text-[13px] tabular-nums shrink-0">
              <div className="px-3.5 py-2 rounded-[10px] bg-surface border border-borderline text-center">
                <p className="text-[11px] text-ink-muted">Thành viên</p>
                <p className="font-mono text-[16px] font-bold text-ink">{detail.members.length}</p>
              </div>
              <div className="px-3.5 py-2 rounded-[10px] bg-surface border border-borderline text-center">
                <p className="text-[11px] text-ink-muted">Nhiệm vụ</p>
                <p className="font-mono text-[16px] font-bold text-primary">{detail.assignments.length}</p>
              </div>
              <div className="px-3.5 py-2 rounded-[10px] bg-surface border border-borderline text-center">
                <p className="text-[11px] text-ink-muted">Hỏi–Đáp</p>
                <p className="font-mono text-[16px] font-bold text-accent">{detail.discussions.length}</p>
              </div>
            </div>
          </section>

          {/* Thanh chuyển 3 Tab */}
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-borderline pb-3">
            <div role="tablist" className="inline-flex items-center p-1 rounded-[10px] bg-subtle border border-borderline">
              {TABS.map((t) => {
                const active = activeTab === t.id;
                const IconComp = t.Icon;
                return (
                  <button
                    key={t.id}
                    type="button"
                    role="tab"
                    aria-selected={active}
                    onClick={() => setActiveTab(t.id)}
                    className={`inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-[12.5px] font-semibold transition duration-150 ${
                      active ? 'bg-surface text-ink shadow-sm' : 'text-ink-secondary hover:text-ink'
                    }`}
                  >
                    <IconComp size={14.5} strokeWidth={1.75} />
                    <span>{t.label}</span>
                  </button>
                );
              })}
            </div>

            {isTeacher && activeTab === 'assignments' && (
              <button
                type="button"
                onClick={() => setShowAssignForm((v) => !v)}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[12.5px] font-semibold"
              >
                <Plus size={15} strokeWidth={2} />
                <span>{showAssignForm ? 'Đóng biểu mẫu' : 'Giao nhiệm vụ mới'}</span>
              </button>
            )}
          </div>

          {/* TAB 1: NHIỆM VỤ & HẠN NỘP */}
          {activeTab === 'assignments' && (
            <div className="space-y-4">
              {isTeacher && showAssignForm && (
                <form onSubmit={handleCreateAssignment} className="card-paper p-5 space-y-4">
                  <h3 className="font-heading text-[15px] font-bold text-ink">
                    Giao Gói Nhiệm vụ STEM có Hạn nộp
                  </h3>
                  <div className="grid grid-cols-1 md:grid-cols-12 gap-4">
                    <div className="md:col-span-7 space-y-1">
                      <label className="block text-[12px] font-semibold text-ink">Tiêu đề nhiệm vụ *</label>
                      <input
                        type="text"
                        required
                        minLength={4}
                        value={assignForm.title}
                        onChange={(e) => setAssignForm((p) => ({ ...p, title: e.target.value }))}
                        placeholder="VD: Thực hành phòng Lab Giao thoa sóng & ghi nhận 5 vân cực đại"
                        className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[13px]"
                      />
                    </div>
                    <div className="md:col-span-5 space-y-1">
                      <label className="block text-[12px] font-semibold text-ink">Hạn nộp *</label>
                      <input
                        type="datetime-local"
                        required
                        value={assignForm.due_at}
                        onChange={(e) => setAssignForm((p) => ({ ...p, due_at: e.target.value }))}
                        className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[13px]"
                      />
                    </div>

                    <div className="md:col-span-4 space-y-1">
                      <label className="block text-[12px] font-semibold text-ink">Đính kèm Bài học 5E</label>
                      <select
                        value={assignForm.lesson_id}
                        onChange={(e) => setAssignForm((p) => ({ ...p, lesson_id: e.target.value }))}
                        className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[12.5px]"
                      >
                        <option value="">Không gắn bài học</option>
                        {lessonsList.map((l) => (
                          <option key={l.lesson_id} value={l.lesson_id}>
                            #{l.lesson_id} — {l.title}
                          </option>
                        ))}
                      </select>
                    </div>

                    <div className="md:col-span-4 space-y-1">
                      <label className="block text-[12px] font-semibold text-ink">Đính kèm Phòng Lab Canvas</label>
                      <select
                        value={assignForm.sim_id}
                        onChange={(e) => setAssignForm((p) => ({ ...p, sim_id: e.target.value }))}
                        className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[12.5px]"
                      >
                        <option value="">Không gắn phòng Lab</option>
                        {simsList.map((s) => (
                          <option key={s.sim_id} value={s.sim_id}>
                            #{s.sim_id} — {s.title}
                          </option>
                        ))}
                      </select>
                    </div>

                    <div className="md:col-span-4 space-y-1">
                      <label className="block text-[12px] font-semibold text-ink">Đính kèm Đề kiểm tra</label>
                      <select
                        value={assignForm.quiz_id}
                        onChange={(e) => setAssignForm((p) => ({ ...p, quiz_id: e.target.value }))}
                        className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[12.5px]"
                      >
                        <option value="">Không gắn đề kiểm tra</option>
                        {quizzesList.map((q) => (
                          <option key={q.quiz_id} value={q.quiz_id}>
                            #{q.quiz_id} — {q.title}
                          </option>
                        ))}
                      </select>
                    </div>

                    <div className="md:col-span-12 space-y-1">
                      <label className="block text-[12px] font-semibold text-ink">Hướng dẫn chi tiết (hỗ trợ KaTeX $...$)</label>
                      <textarea
                        rows={2}
                        value={assignForm.instructions}
                        onChange={(e) => setAssignForm((p) => ({ ...p, instructions: e.target.value }))}
                        placeholder="Ghi rõ mục tiêu thực nghiệm, công thức cần kiểm chứng..."
                        className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[13px]"
                      />
                    </div>
                  </div>
                  <div className="flex justify-end">
                    <button
                      type="submit"
                      disabled={creatingAssign}
                      className="px-4 py-2 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover disabled:opacity-50 text-white text-[13px] font-semibold"
                    >
                      {creatingAssign ? 'Đang giao...' : 'Phát hành nhiệm vụ cho lớp'}
                    </button>
                  </div>
                </form>
              )}

              {detail.assignments.length === 0 ? (
                <div className="card-paper p-8 text-center text-[13.5px] text-ink-secondary">
                  Lớp học chưa có nhiệm vụ nào được giao.
                </div>
              ) : (
                <div className="space-y-4">
                  {detail.assignments.map((a) => {
                    const st = a.my_status || { state: 'IN_PROGRESS', label: 'Đang thực hiện' };
                    const isDone = st.state === 'COMPLETED' || st.state === 'LATE';
                    return (
                      <article key={a.assignment_id} className="card-paper p-5 space-y-3.5">
                        <div className="flex flex-wrap items-start justify-between gap-3">
                          <div className="space-y-1">
                            <div className="flex flex-wrap items-center gap-2">
                              <h3 className="font-heading text-[16px] font-bold text-ink">{a.title}</h3>
                              {!isTeacher && (
                                <span
                                  className={`px-2.5 py-0.5 rounded-full text-[11.5px] font-semibold border ${
                                    STATE_STYLES[st.state] || STATE_STYLES.IN_PROGRESS
                                  }`}
                                >
                                  {st.label}
                                </span>
                              )}
                            </div>
                            <p className="inline-flex items-center gap-1.5 text-[12px] text-ink-muted tabular-nums">
                              <Clock size={13.5} strokeWidth={1.75} />
                              <span>Hạn nộp: {formatDateTimeVN(a.due_at)}</span>
                              <span>•</span>
                              <span>
                                Đã hoàn thành: <b className="text-ink">{a.completed_count}/{a.total_members}</b> ({a.completion_rate_pct}%)
                              </span>
                            </p>
                          </div>

                          <div className="w-full sm:w-44 space-y-1">
                            <div className="flex justify-between text-[11px] font-mono text-ink-muted tabular-nums">
                              <span>Tiến độ lớp</span>
                              <span>{a.completion_rate_pct}%</span>
                            </div>
                            <div className="h-2 rounded-full bg-subtle overflow-hidden">
                              <div
                                className="h-full rounded-full bg-primary"
                                style={{ width: `${a.completion_rate_pct}%` }}
                              />
                            </div>
                          </div>
                        </div>

                        {a.instructions && (
                          <div className="text-[13px] text-ink-secondary">
                            <MathMarkdown content={a.instructions} />
                          </div>
                        )}

                        {/* Liên kết nhanh tới học liệu được giao */}
                        <div className="flex flex-wrap items-center gap-2">
                          {a.lesson_id && (
                            <Link
                              to={`/lessons/${a.lesson_id}`}
                              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-borderline bg-subtle hover:bg-surface text-[12px] font-semibold text-ink"
                            >
                              <BookOpen size={13.5} className="text-primary" />
                              <span>Bài 5E: {a.lesson_title || `#${a.lesson_id}`}</span>
                            </Link>
                          )}
                          {a.sim_id && (
                            <Link
                              to={`/simulations/${a.sim_id}`}
                              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-borderline bg-subtle hover:bg-surface text-[12px] font-semibold text-ink"
                            >
                              <FlaskConical size={13.5} className="text-accent" />
                              <span>Phòng Lab: {a.sim_title || `#${a.sim_id}`}</span>
                            </Link>
                          )}
                          {a.quiz_id && (
                            <Link
                              to="/quizzes"
                              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-borderline bg-subtle hover:bg-surface text-[12px] font-semibold text-ink"
                            >
                              <ClipboardCheck size={13.5} className="text-success" />
                              <span>Đề thi: {a.quiz_title || `#${a.quiz_id}`}</span>
                            </Link>
                          )}
                        </div>

                        {/* Học sinh nộp / xác nhận hoàn thành (+20 XP) */}
                        {!isTeacher && (
                          <div className="pt-3 border-t border-bordersubtle flex flex-col sm:flex-row items-stretch sm:items-center gap-2.5">
                            <input
                              type="text"
                              value={noteByAssign[a.assignment_id] ?? st.note ?? ''}
                              onChange={(e) =>
                                setNoteByAssign((prev) => ({ ...prev, [a.assignment_id]: e.target.value }))
                              }
                              placeholder="Ghi chú kết quả thực nghiệm hoặc câu hỏi gửi giáo viên..."
                              className="flex-1 px-3 py-1.5 rounded-lg border border-borderline text-[12.5px]"
                            />
                            <button
                              type="button"
                              disabled={submittingAssignId === a.assignment_id}
                              onClick={() => handleCompleteAssignment(a.assignment_id)}
                              className={`inline-flex items-center justify-center gap-1.5 px-3.5 py-1.5 rounded-lg text-[12.5px] font-semibold transition duration-150 shrink-0 ${
                                isDone
                                  ? 'border border-emerald-400 bg-success-soft text-success hover:bg-subtle'
                                  : 'bg-accent-solid hover:bg-accent-solidhover text-white'
                              }`}
                            >
                              <CheckCircle2 size={14.5} strokeWidth={1.75} />
                              <span>
                                {submittingAssignId === a.assignment_id
                                  ? 'Đang nộp...'
                                  : isDone
                                  ? 'Cập nhật ghi chú nộp'
                                  : 'Xác nhận hoàn thành (+20 XP)'}
                              </span>
                            </button>
                          </div>
                        )}

                        {/* Giáo viên xem bảng tiến độ từng học sinh */}
                        {isTeacher && a.member_statuses?.length > 0 && (
                          <div className="pt-3 border-t border-bordersubtle overflow-x-auto">
                            <table className="w-full text-[12.5px] text-left">
                              <thead className="text-[11px] uppercase text-ink-muted border-b border-bordersubtle">
                                <tr>
                                  <th className="py-1.5 pr-3">Học sinh</th>
                                  <th className="py-1.5 px-3">Trạng thái</th>
                                  <th className="py-1.5 pl-3">Ghi chú nộp bài</th>
                                </tr>
                              </thead>
                              <tbody className="divide-y divide-bordersubtle">
                                {a.member_statuses.map((ms) => (
                                  <tr key={ms.user_id}>
                                    <td className="py-2 pr-3 font-medium text-ink">{ms.full_name}</td>
                                    <td className="py-2 px-3">
                                      <span
                                        className={`px-2 py-0.5 rounded-full text-[11px] font-semibold border ${
                                          STATE_STYLES[ms.state] || STATE_STYLES.IN_PROGRESS
                                        }`}
                                      >
                                        {ms.label}
                                      </span>
                                    </td>
                                    <td className="py-2 pl-3 text-ink-secondary">{ms.note || '—'}</td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        )}
                      </article>
                    );
                  })}
                </div>
              )}
            </div>
          )}

          {/* TAB 1B: SỔ ĐIỂM CHUẨN THÔNG TƯ 22/2021/TT-BGDĐT */}
          {activeTab === 'gradebook' && (
            <div className="space-y-4">
              <div className="card-paper p-4 flex flex-wrap items-center justify-between gap-3">
                <div className="flex flex-wrap items-center gap-2.5">
                  <div className="inline-flex p-0.5 rounded-[10px] bg-subtle border border-borderline">
                    {[1, 2].map((sem) => (
                      <button
                        key={sem}
                        type="button"
                        onClick={() => setGradebookSem(sem)}
                        className={`px-3 py-1.5 rounded-lg text-[12px] font-semibold transition duration-150 ${
                          gradebookSem === sem
                            ? 'bg-surface text-primary shadow-sm'
                            : 'text-ink-secondary hover:text-ink'
                        }`}
                      >
                        Học kỳ {sem === 1 ? 'I' : 'II'}
                      </button>
                    ))}
                  </div>
                  <span className="text-[12px] text-ink-muted">
                    Công thức TT22: ĐTBmhk = (ΣTX×1 + ΣGK×2 + ΣCK×3) / Tổng hệ số
                  </span>
                </div>

                {isTeacher && (
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setShowGradeForm((v) => !v)}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[12px] font-semibold"
                    >
                      <Plus size={14} strokeWidth={2} />
                      <span>{showGradeForm ? 'Đóng nhập điểm' : 'Nhập điểm TX / GK / CK'}</span>
                    </button>
                    <button
                      type="button"
                      onClick={handleExportGradebookCsv}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] border border-borderline bg-surface hover:bg-subtle text-[12px] font-semibold text-primary"
                    >
                      <Download size={14} strokeWidth={1.75} />
                      <span>Xuất Sổ điểm TT22 (CSV)</span>
                    </button>
                  </div>
                )}
              </div>

              {/* Biểu mẫu nhập nhanh điểm ĐĐGtx / GK / CK cho Giáo viên */}
              {isTeacher && showGradeForm && (
                <form onSubmit={handleAddManualGrade} className="card-paper p-4 space-y-3">
                  <h3 className="font-heading text-[14.5px] font-bold text-primary">
                    Nhập cột điểm sản phẩm / thực hành STEM (Học kỳ {gradebookSem === 1 ? 'I' : 'II'})
                  </h3>
                  <div className="grid grid-cols-1 sm:grid-cols-12 gap-3">
                    <div className="sm:col-span-4 space-y-1">
                      <label className="block text-[11.5px] font-semibold text-ink-secondary">Học sinh *</label>
                      <select
                        required
                        value={gradeForm.user_id}
                        onChange={(e) => setGradeForm((p) => ({ ...p, user_id: e.target.value }))}
                        className="w-full px-2.5 py-2 rounded-[10px] border border-borderline text-[12.5px]"
                      >
                        {(detail.members || []).map((m) => (
                          <option key={m.user_id} value={m.user_id}>
                            {m.full_name} (@{m.username})
                          </option>
                        ))}
                      </select>
                    </div>
                    <div className="sm:col-span-3 space-y-1">
                      <label className="block text-[11.5px] font-semibold text-ink-secondary">Loại cột điểm *</label>
                      <select
                        value={gradeForm.assessment_type}
                        onChange={(e) => setGradeForm((p) => ({ ...p, assessment_type: e.target.value }))}
                        className="w-full px-2.5 py-2 rounded-[10px] border border-borderline text-[12.5px]"
                      >
                        <option value="TX">Thường xuyên (×1)</option>
                        <option value="GK">Giữa kỳ (×2)</option>
                        <option value="CK">Cuối kỳ (×3)</option>
                      </select>
                    </div>
                    <div className="sm:col-span-2 space-y-1">
                      <label className="block text-[11.5px] font-semibold text-ink-secondary">Điểm (0–10) *</label>
                      <input
                        type="number"
                        required
                        min={0}
                        max={10}
                        step="0.1"
                        value={gradeForm.score}
                        onChange={(e) => setGradeForm((p) => ({ ...p, score: e.target.value }))}
                        className="w-full px-2.5 py-2 rounded-[10px] border border-borderline text-[12.5px] tabular-nums"
                      />
                    </div>
                    <div className="sm:col-span-3 space-y-1">
                      <label className="block text-[11.5px] font-semibold text-ink-secondary">Tên cột điểm *</label>
                      <input
                        type="text"
                        required
                        minLength={2}
                        placeholder="VD: Sản phẩm mạch cảm biến"
                        value={gradeForm.title}
                        onChange={(e) => setGradeForm((p) => ({ ...p, title: e.target.value }))}
                        className="w-full px-2.5 py-2 rounded-[10px] border border-borderline text-[12.5px]"
                      />
                    </div>
                    <div className="sm:col-span-9">
                      <input
                        type="text"
                        placeholder="Nhận xét ngắn cho học sinh (tùy chọn)..."
                        value={gradeForm.note}
                        onChange={(e) => setGradeForm((p) => ({ ...p, note: e.target.value }))}
                        className="w-full px-2.5 py-2 rounded-[10px] border border-borderline text-[12.5px]"
                      />
                    </div>
                    <div className="sm:col-span-3 flex justify-end">
                      <button
                        type="submit"
                        disabled={savingGrade}
                        className="w-full px-3.5 py-2 rounded-[10px] bg-accent-solid hover:bg-accent-solidhover disabled:opacity-50 text-white text-[12.5px] font-semibold"
                      >
                        {savingGrade ? 'Đang lưu...' : 'Lưu cột điểm'}
                      </button>
                    </div>
                  </div>
                </form>
              )}

              {/* Dải thống kê xếp loại TT22 của lớp */}
              {gradebook?.summary && (
                <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5 tabular-nums">
                  <div className="card-paper p-3">
                    <p className="text-[11px] text-ink-muted">ĐTB chung lớp</p>
                    <p className="font-mono text-[18px] font-bold text-primary">
                      {gradebook.summary.class_avg_dtb ?? '—'}
                    </p>
                  </div>
                  {(['TOT', 'KHA', 'DAT', 'CHUA_DAT']).map((rk) => {
                    const meta = TT22_RANK_META[rk];
                    return (
                      <div key={rk} className="card-paper p-3">
                        <p className="text-[11px] text-ink-muted">
                          {meta.label} ({meta.range})
                        </p>
                        <p
                          className="font-mono text-[18px] font-bold"
                          style={{ color: meta.colorVar }}
                        >
                          {gradebook.summary.rank_counts?.[rk] ?? 0} HS
                        </p>
                      </div>
                    );
                  })}
                </div>
              )}

              {/* Bảng Sổ điểm Thông tư 22 (cuộn ngang mượt trên 360px, cố định cột Họ tên) */}
              {loadingGradebook ? (
                <CardSkeleton lines={5} />
              ) : !gradebook?.rows?.length ? (
                <div className="card-paper p-8 text-center text-[13px] text-ink-secondary">
                  Chưa có dữ liệu điểm trong Học kỳ {gradebookSem === 1 ? 'I' : 'II'}.
                </div>
              ) : (
                <section className="card-paper overflow-hidden">
                  <div className="overflow-x-auto">
                    <table className="w-full text-[13px] text-left tabular-nums">
                      <thead className="bg-subtle border-b border-borderline text-[11px] uppercase text-ink-secondary">
                        <tr>
                          <th className="px-3 py-3 w-12 text-center">STT</th>
                          <th className="px-3 py-3 sticky left-0 bg-subtle z-10 min-w-[160px]">
                            Họ và tên
                          </th>
                          <th className="px-3 py-3 min-w-[140px]">ĐĐGtx (×1)</th>
                          <th className="px-3 py-3 text-center min-w-[90px]">ĐĐGgk (×2)</th>
                          <th className="px-3 py-3 text-center min-w-[90px]">ĐĐGck (×3)</th>
                          <th className="px-3 py-3 text-center min-w-[95px]">ĐTBmhk</th>
                          <th className="px-3 py-3 text-center min-w-[110px]">Xếp loại TT22</th>
                          <th className="px-3 py-3 min-w-[220px]">Nhận xét ngắn</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-borderline">
                        {gradebook.rows.map((row) => {
                          const rMeta = TT22_RANK_META[row.rank_code] || TT22_RANK_META.CHUA_CO;
                          return (
                            <tr key={row.user_id} className="hover:bg-subtle/50">
                              <td className="px-3 py-2.5 text-center text-ink-muted">{row.stt}</td>
                              <td className="px-3 py-2.5 sticky left-0 bg-surface z-10 font-sans">
                                <p className="font-semibold text-ink">{row.full_name}</p>
                                <p className="text-[11px] font-mono text-ink-muted">@{row.username}</p>
                              </td>
                              <td className="px-3 py-2.5">
                                {row.tx_scores.length > 0 ? (
                                  <div className="flex flex-wrap gap-1">
                                    {row.tx_scores.map((s, idx) => (
                                      <span
                                        key={idx}
                                        className="px-1.5 py-0.5 rounded bg-subtle border border-borderline font-mono text-[12px] text-ink"
                                      >
                                        {s}
                                      </span>
                                    ))}
                                  </div>
                                ) : (
                                  <span className="text-ink-muted">—</span>
                                )}
                              </td>
                              <td className="px-3 py-2.5 text-center font-mono font-semibold text-primary">
                                {row.gk_scores.length > 0 ? row.gk_scores.join(' ; ') : '—'}
                              </td>
                              <td className="px-3 py-2.5 text-center font-mono font-semibold text-accent">
                                {row.ck_scores.length > 0 ? row.ck_scores.join(' ; ') : '—'}
                              </td>
                              <td className="px-3 py-2.5 text-center">
                                <span className="font-mono text-[14.5px] font-extrabold text-ink">
                                  {row.dtb_mhk !== null ? row.dtb_mhk.toFixed(1) : '—'}
                                </span>
                                {row.is_provisional && row.dtb_mhk !== null && (
                                  <span
                                    title={row.provisional_note}
                                    className="block text-[10px] font-sans font-semibold text-ai"
                                  >
                                    Tạm tính
                                  </span>
                                )}
                              </td>
                              <td className="px-3 py-2.5 text-center font-sans">
                                <span
                                  className={`inline-block px-2.5 py-0.5 rounded-full text-[11px] font-semibold border ${rMeta.badgeClass}`}
                                >
                                  {row.rank_label}
                                </span>
                              </td>
                              <td className="px-3 py-2.5 font-sans text-[12px] text-ink-secondary">
                                {row.comment}
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </section>
              )}
            </div>
          )}

          {/* TAB 2: DIỄN ĐÀN HỎI–ĐÁP HỌC THUẬT KATEX */}
          {activeTab === 'discussions' && (
            <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
              <form onSubmit={handleCreatePost} className="xl:col-span-4 card-paper p-5 space-y-3.5">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="font-heading text-[15px] font-bold text-ink">Đặt câu hỏi mới</h3>
                  <button
                    type="button"
                    onClick={() => setPreviewPost((v) => !v)}
                    className="inline-flex items-center gap-1 text-[12px] font-semibold text-primary hover:underline"
                  >
                    <Eye size={13.5} />
                    <span>{previewPost ? 'Soạn thảo' : 'Xem trước KaTeX'}</span>
                  </button>
                </div>

                <input
                  type="text"
                  required
                  minLength={4}
                  value={postTitle}
                  onChange={(e) => setPostTitle(e.target.value)}
                  placeholder="Tiêu đề câu hỏi (VD: Cách tính góc ném đạt tầm xa cực đại?)"
                  className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[13px]"
                />

                {previewPost ? (
                  <div className="min-h-[120px] p-3 rounded-[10px] border border-borderline bg-subtle/40 text-[13px]">
                    <MathMarkdown content={postBody || '_Chưa có nội dung xem trước._'} />
                  </div>
                ) : (
                  <textarea
                    rows={5}
                    required
                    minLength={5}
                    value={postBody}
                    onChange={(e) => setPostBody(e.target.value)}
                    placeholder="Viết câu hỏi của em. Dùng $...$ cho công thức LaTeX, ví dụ: $L = \frac{v_0^2 \sin 2\alpha}{g}$"
                    className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[13px]"
                  />
                )}

                <button
                  type="submit"
                  disabled={postingThread}
                  className="w-full inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover disabled:opacity-50 text-white text-[13px] font-semibold"
                >
                  <Send size={14} strokeWidth={1.75} />
                  <span>{postingThread ? 'Đang đăng...' : 'Đăng lên diễn đàn lớp'}</span>
                </button>
              </form>

              <div className="xl:col-span-8 space-y-4">
                {detail.discussions.length === 0 ? (
                  <div className="card-paper p-8 text-center text-[13.5px] text-ink-secondary">
                    Chưa có chủ đề thảo luận nào. Hãy đặt câu hỏi STEM đầu tiên cho lớp!
                  </div>
                ) : (
                  detail.discussions.map((post) => (
                    <article key={post.post_id} className="card-paper p-5 space-y-4">
                      <div className="space-y-2">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <h3 className="font-heading text-[15.5px] font-bold text-ink">{post.title}</h3>
                          {post.is_resolved === 1 && (
                            <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-success-soft text-success border border-emerald-300 dark:border-emerald-800 text-[11.5px] font-semibold">
                              <ShieldCheck size={13} strokeWidth={2} />
                              <span>Đã có Lời giải chuẩn</span>
                            </span>
                          )}
                        </div>
                        <p className="text-[12px] text-ink-muted">
                          <b className="text-ink-secondary">{post.author_name}</b> ({post.author_role}) •{' '}
                          {formatDateTimeVN(post.created_at)}
                        </p>
                        <div className="pt-1 text-[13.5px]">
                          <MathMarkdown content={post.content_md} />
                        </div>
                      </div>

                      {/* Danh sách trả lời */}
                      <div className="pl-3.5 border-l-2 border-borderline space-y-3">
                        {(post.replies || []).map((rep) => (
                          <div
                            key={rep.reply_id}
                            className={`p-3.5 rounded-[10px] border space-y-2 ${
                              rep.is_verified_answer === 1
                                ? 'bg-success-soft/60 border-emerald-300 dark:border-emerald-800'
                                : 'bg-subtle/40 border-borderline'
                            }`}
                          >
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <div className="flex items-center gap-2 text-[12px]">
                                <span className="font-semibold text-ink">{rep.author_name}</span>
                                <span className="text-ink-muted">• {formatDateTimeVN(rep.created_at)}</span>
                                {rep.is_verified_answer === 1 && (
                                  <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-success text-white text-[10.5px] font-bold">
                                    <CheckCircle2 size={11.5} /> Lời giải chuẩn
                                  </span>
                                )}
                              </div>

                              {isTeacher && rep.is_verified_answer !== 1 && (
                                <button
                                  type="button"
                                  onClick={() => handleVerifyReply(rep.reply_id)}
                                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-emerald-400 bg-surface hover:bg-success-soft text-[11.5px] font-semibold text-success"
                                >
                                  <ShieldCheck size={13} />
                                  <span>Xác nhận Lời giải chuẩn (+15 XP)</span>
                                </button>
                              )}
                            </div>

                            <div className="text-[13px]">
                              <MathMarkdown content={rep.content_md} />
                            </div>
                          </div>
                        ))}

                        {/* Trả lời vào chủ đề */}
                        <div className="space-y-2 pt-1">
                          <div className="flex items-center justify-between">
                            <span className="text-[11.5px] font-semibold text-ink-muted">
                              Trả lời thảo luận (hỗ trợ LaTeX $...$)
                            </span>
                            <button
                              type="button"
                              onClick={() =>
                                setReplyPreviewId((cur) => (cur === post.post_id ? null : post.post_id))
                              }
                              className="text-[11.5px] font-semibold text-primary hover:underline"
                            >
                              {replyPreviewId === post.post_id ? 'Đóng xem trước' : 'Xem trước KaTeX'}
                            </button>
                          </div>

                          {replyPreviewId === post.post_id ? (
                            <div className="p-3 rounded-lg border border-borderline bg-surface text-[13px]">
                              <MathMarkdown content={replyDrafts[post.post_id] || '_Chưa có nội dung._'} />
                            </div>
                          ) : (
                            <div className="flex items-start gap-2">
                              <textarea
                                rows={2}
                                value={replyDrafts[post.post_id] || ''}
                                onChange={(e) =>
                                  setReplyDrafts((prev) => ({ ...prev, [post.post_id]: e.target.value }))
                                }
                                placeholder="Nhập hướng dẫn hoặc lời giải chi tiết..."
                                className="flex-1 px-3 py-2 rounded-lg border border-borderline text-[12.5px]"
                              />
                              <button
                                type="button"
                                disabled={sendingReplyId === post.post_id || !(replyDrafts[post.post_id] || '').trim()}
                                onClick={() => handleCreateReply(post.post_id)}
                                className="px-3.5 py-2 rounded-lg bg-primary-solid hover:bg-primary-solidhover disabled:opacity-50 text-white text-[12.5px] font-semibold shrink-0"
                              >
                                Gửi
                              </button>
                            </div>
                          )}
                        </div>
                      </div>
                    </article>
                  ))
                )}
              </div>
            </div>
          )}

          {/* TAB 3: THÀNH VIÊN LỚP */}
          {activeTab === 'members' && (
            <section className="card-paper overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-[13px] text-left">
                  <thead className="bg-subtle border-b border-borderline text-[11.5px] uppercase text-ink-secondary">
                    <tr>
                      <th className="px-4 py-3">#</th>
                      <th className="px-4 py-3">Họ và tên</th>
                      <th className="px-4 py-3">Tài khoản</th>
                      <th className="px-4 py-3">Khối lớp</th>
                      <th className="px-4 py-3">Ngày tham gia</th>
                      <th className="px-4 py-3 text-right">Điểm XP tích lũy</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-bordersubtle tabular-nums">
                    {detail.members.map((m, idx) => (
                      <tr key={m.user_id} className="hover:bg-subtle/40">
                        <td className="px-4 py-3 font-mono text-ink-muted">{idx + 1}</td>
                        <td className="px-4 py-3 font-semibold text-ink">{m.full_name}</td>
                        <td className="px-4 py-3 font-mono text-ink-secondary">@{m.username}</td>
                        <td className="px-4 py-3 text-ink-secondary">
                          {m.grade_level ? `Khối ${m.grade_level}` : '—'}
                        </td>
                        <td className="px-4 py-3 text-ink-muted">{formatDateTimeVN(m.joined_at)}</td>
                        <td className="px-4 py-3 text-right font-mono font-bold text-accent">
                          {m.total_xp} XP
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}
        </div>
      )}
    </AppShell>
  );
}
