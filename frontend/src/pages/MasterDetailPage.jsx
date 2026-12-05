import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Copy, Edit3, Eye, Layers, Plus, Printer, Sparkles, Trash2 } from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import ExamPrintModal from '../components/Quiz/ExamPrintModal';
import MathMarkdown from '../components/UI/MathMarkdown';
import Modal from '../components/UI/Modal';
import { useToast } from '../components/UI/Toast';
import api from '../services/api';
import {
  ASSESSMENT_TYPE_META,
  BLOOM_META,
  BLOOM_ORDER,
  DIFFICULTY_META,
  EXAM_PART_META,
  GRADE_LEVELS,
  QUESTION_TYPES,
} from '../constants/stemConstants';

const EMPTY_SUB_ITEMS = () => [
  { key: 'a', text: '', is_true: true, explanation: '' },
  { key: 'b', text: '', is_true: false, explanation: '' },
  { key: 'c', text: '', is_true: true, explanation: '' },
  { key: 'd', text: '', is_true: false, explanation: '' },
];

const EMPTY_Q = {
  question_type: 'MCQ',
  bloom_level: 'UNDERSTAND',
  content: '',
  option_a: '',
  option_b: '',
  option_c: '',
  option_d: '',
  correct_option: 'A',
  expected_answer: '',
  tolerance: 0.01,
  unit: '',
  hint: '',
  difficulty: 'MEDIUM',
  weight: 1.0,
  explanation: '',
  sub_items: EMPTY_SUB_ITEMS(),
};

export default function MasterDetailPage() {
  const { showToast } = useToast();

  const [subjects, setSubjects] = useState([]);
  const [lessons, setLessons] = useState([]);
  const [quizzes, setQuizzes] = useState([]);
  const [selectedQuizId, setSelectedQuizId] = useState(null);
  const [questions, setQuestions] = useState([]);

  // Bộ lọc ngân hàng câu hỏi trong khung Detail
  const [filterType, setFilterType] = useState('');
  const [filterBloom, setFilterBloom] = useState('');
  const [filterDiff, setFilterDiff] = useState('');

  // Form Master (Đề kiểm tra chuẩn GDPT 2018 + Thông tư 22)
  const [quizForm, setQuizForm] = useState({
    lesson_id: '',
    title: '',
    time_limit_min: 45,
    pass_score: 5.0,
    is_active: 1,
    grade_level: 10,
    semester: 1,
    assessment_type: 'GK',
    exam_format: 'STANDARD_2025',
  });
  const [editingQuizId, setEditingQuizId] = useState(null);
  const [printQuizId, setPrintQuizId] = useState(null);

  // Form Detail (Câu hỏi 4 định dạng + Bloom + KaTeX preview)
  const [qForm, setQForm] = useState(EMPTY_Q);
  const [editingQId, setEditingQId] = useState(null);
  const [formError, setFormError] = useState('');
  const [previewKatex, setPreviewKatex] = useState(false);

  // Modal Sinh đề thi phân hóa theo Ma trận Bloom
  const [adaptiveOpen, setAdaptiveOpen] = useState(false);
  const [generatingAdaptive, setGeneratingAdaptive] = useState(false);
  const [adaptiveForm, setAdaptiveForm] = useState({
    lesson_id: '',
    subject_id: '',
    title: 'Đề Ôn tập Phân hóa theo Ma trận Bloom',
    time_limit_min: 20,
    pass_score: 5.5,
    REMEMBER: 2,
    UNDERSTAND: 2,
    APPLY: 1,
    ANALYZE: 1,
  });

  const loadMaster = useCallback(async () => {
    try {
      const [subRes, lRes, qRes] = await Promise.all([
        api.get('/subjects'),
        api.get('/lessons'),
        api.get('/quizzes'),
      ]);
      setSubjects(subRes.data);
      setLessons(lRes.data);
      setQuizzes(qRes.data);
      const firstLessonId = lRes.data[0]?.lesson_id || '';
      setQuizForm((prev) => ({
        ...prev,
        lesson_id: prev.lesson_id || firstLessonId,
      }));
      setAdaptiveForm((prev) => ({
        ...prev,
        lesson_id: prev.lesson_id || firstLessonId,
      }));
      setSelectedQuizId((prev) => prev || qRes.data[0]?.quiz_id || null);
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không tải được danh sách đề thi.', 'error');
    }
  }, [showToast]);

  const loadDetail = useCallback(
    async (quizId) => {
      if (!quizId) {
        setQuestions([]);
        return;
      }
      try {
        const { data } = await api.get(`/quizzes/${quizId}/questions`);
        setQuestions(data);
      } catch (err) {
        showToast(err.response?.data?.detail || 'Không tải được câu hỏi của đề.', 'error');
      }
    },
    [showToast]
  );

  useEffect(() => {
    loadMaster();
  }, [loadMaster]);

  useEffect(() => {
    loadDetail(selectedQuizId);
  }, [selectedQuizId, loadDetail]);

  const filteredQuestions = useMemo(() => {
    return questions.filter((q) => {
      const qtype = q.question_type || 'MCQ';
      const bloom = q.bloom_level || 'UNDERSTAND';
      if (filterType && qtype !== filterType) return false;
      if (filterBloom && bloom !== filterBloom) return false;
      if (filterDiff && q.difficulty !== filterDiff) return false;
      return true;
    });
  }, [questions, filterType, filterBloom, filterDiff]);

  // Tính ma trận phân bố Bloom (%) của đề thi đang chọn
  const bloomMatrix = useMemo(() => {
    const total = questions.length;
    const counts = { REMEMBER: 0, UNDERSTAND: 0, APPLY: 0, ANALYZE: 0 };
    questions.forEach((q) => {
      const b = (q.bloom_level || 'UNDERSTAND').toUpperCase();
      if (b in counts) counts[b] += 1;
      else counts.UNDERSTAND += 1;
    });
    return BLOOM_ORDER.map((code) => ({
      code,
      label: BLOOM_META[code].label,
      count: counts[code],
      pct: total > 0 ? Math.round((counts[code] / total) * 100) : 0,
      badgeClass: BLOOM_META[code].badgeClass,
    }));
  }, [questions]);

  const handleChangeQuestionType = (nextType) => {
    setFormError('');
    setQForm((prev) => ({
      ...prev,
      question_type: nextType,
      expected_answer: nextType === 'TRUE_FALSE' ? 'TRUE' : '',
      sub_items:
        nextType === 'TRUE_FALSE_GROUP'
          ? prev.sub_items?.length === 4
            ? prev.sub_items
            : EMPTY_SUB_ITEMS()
          : prev.sub_items,
    }));
  };

  const handleUpdateSubItem = (idx, patch) => {
    setQForm((prev) => {
      const next = (prev.sub_items || EMPTY_SUB_ITEMS()).map((item, i) =>
        i === idx ? { ...item, ...patch } : item
      );
      return { ...prev, sub_items: next };
    });
  };

  const handleSaveQuiz = async (e) => {
    e.preventDefault();
    const payload = {
      ...quizForm,
      lesson_id: Number(quizForm.lesson_id),
      time_limit_min: Number(quizForm.time_limit_min),
      pass_score: Number(quizForm.pass_score),
      is_active: Number(quizForm.is_active),
      grade_level: Number(quizForm.grade_level),
      semester: Number(quizForm.semester),
    };
    try {
      if (editingQuizId) {
        await api.put(`/quizzes/${editingQuizId}`, payload);
        showToast(`Đã cập nhật đề kiểm tra #${editingQuizId}.`);
      } else {
        const { data } = await api.post('/quizzes', payload);
        setSelectedQuizId(data.quiz_id);
        showToast('Đã tạo đề kiểm tra mới.');
      }
      setEditingQuizId(null);
      setQuizForm({
        lesson_id: lessons[0]?.lesson_id || '',
        title: '',
        time_limit_min: 45,
        pass_score: 5.0,
        is_active: 1,
        grade_level: 10,
        semester: 1,
        assessment_type: 'GK',
        exam_format: 'STANDARD_2025',
      });
      loadMaster();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể lưu đề kiểm tra.', 'error');
    }
  };

  const handleGenerateAdaptive = async (e) => {
    e.preventDefault();
    setGeneratingAdaptive(true);
    try {
      const { data } = await api.post('/quizzes/generate-adaptive', {
        lesson_id: Number(adaptiveForm.lesson_id),
        subject_id: adaptiveForm.subject_id ? Number(adaptiveForm.subject_id) : null,
        title: adaptiveForm.title,
        time_limit_min: Number(adaptiveForm.time_limit_min),
        pass_score: Number(adaptiveForm.pass_score),
        bloom_counts: {
          REMEMBER: Number(adaptiveForm.REMEMBER || 0),
          UNDERSTAND: Number(adaptiveForm.UNDERSTAND || 0),
          APPLY: Number(adaptiveForm.APPLY || 0),
          ANALYZE: Number(adaptiveForm.ANALYZE || 0),
        },
      });
      setAdaptiveOpen(false);
      setSelectedQuizId(data.quiz_id);
      showToast(`Đã sinh đề phân hóa #${data.quiz_id} gồm ${data.question_count} câu chuẩn Bloom.`);
      loadMaster();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể sinh đề tự động.', 'error');
    } finally {
      setGeneratingAdaptive(false);
    }
  };

  const handleCloneQuiz = async (quizId) => {
    try {
      const { data } = await api.post(`/quizzes/${quizId}/clone`);
      setSelectedQuizId(data.quiz_id);
      showToast(`Đã nhân bản thành đề mới #${data.quiz_id} (${data.question_count} câu hỏi).`);
      loadMaster();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể nhân bản đề thi.', 'error');
    }
  };

  const handleDeleteQuiz = async (quizId) => {
    if (!window.confirm(`Xóa đề #${quizId} (sẽ xóa toàn bộ câu hỏi thuộc đề này)?`)) return;
    try {
      await api.delete(`/quizzes/${quizId}`);
      if (selectedQuizId === quizId) setSelectedQuizId(null);
      showToast(`Đã xóa đề #${quizId}.`);
      loadMaster();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể xóa đề kiểm tra.', 'error');
    }
  };

  const validateQuestionClient = () => {
    const t = qForm.question_type;
    if (t === 'MCQ') {
      if (
        !qForm.option_a.trim() ||
        !qForm.option_b.trim() ||
        !qForm.option_c.trim() ||
        !qForm.option_d.trim()
      ) {
        return 'Câu hỏi trắc nghiệm MCQ cần nhập đầy đủ 4 phương án A, B, C, D.';
      }
    } else if (t === 'TRUE_FALSE_GROUP') {
      const items = qForm.sub_items || [];
      if (items.length !== 4) {
        return 'Câu hỏi Đúng/Sai chùm bắt buộc có đúng 4 mệnh đề a, b, c, d.';
      }
      for (const it of items) {
        if (!String(it.text || '').trim() || !String(it.explanation || '').trim()) {
          return `Vui lòng nhập đầy đủ nội dung và lời giải ngắn cho mệnh đề ${it.key}).`;
        }
      }
    } else if (t === 'NUMERIC') {
      const normalized = String(qForm.expected_answer || '').trim().replace(',', '.');
      if (!normalized || Number.isNaN(Number(normalized))) {
        return 'Câu hỏi Tính toán nhập số bắt buộc có đáp án chuẩn là một số hợp lệ.';
      }
      if (Number(qForm.tolerance) < 0 || Number.isNaN(Number(qForm.tolerance))) {
        return 'Sai số cho phép (tolerance) phải lớn hơn hoặc bằng 0.';
      }
    } else if (t === 'FILL_BLANK') {
      if (!String(qForm.expected_answer || '').trim()) {
        return 'Câu hỏi Điền khuyết bắt buộc nhập ít nhất một đáp án chuẩn.';
      }
    }
    return '';
  };

  const handleSaveQuestion = async (e) => {
    e.preventDefault();
    if (!selectedQuizId) return;
    const clientErr = validateQuestionClient();
    if (clientErr) {
      setFormError(clientErr);
      return;
    }
    setFormError('');

    const payload = {
      question_type: qForm.question_type,
      bloom_level: qForm.bloom_level,
      content: qForm.content,
      option_a: qForm.question_type === 'MCQ' ? qForm.option_a : '-',
      option_b: qForm.question_type === 'MCQ' ? qForm.option_b : '-',
      option_c: qForm.question_type === 'MCQ' ? qForm.option_c : '-',
      option_d: qForm.question_type === 'MCQ' ? qForm.option_d : '-',
      correct_option: qForm.correct_option || 'A',
      expected_answer:
        qForm.question_type === 'MCQ' || qForm.question_type === 'TRUE_FALSE_GROUP'
          ? null
          : String(qForm.expected_answer),
      sub_items:
        qForm.question_type === 'TRUE_FALSE_GROUP'
          ? (qForm.sub_items || EMPTY_SUB_ITEMS()).map((it) => ({
              key: it.key,
              text: it.text.trim(),
              is_true: Boolean(it.is_true),
              explanation: it.explanation.trim(),
            }))
          : null,
      tolerance: qForm.question_type === 'NUMERIC' ? Number(qForm.tolerance) : 0,
      unit: qForm.question_type === 'NUMERIC' ? qForm.unit : null,
      hint: qForm.hint || null,
      difficulty: qForm.difficulty,
      weight: Number(qForm.weight),
      explanation: qForm.explanation,
    };

    try {
      if (editingQId) {
        await api.put(`/quizzes/questions/${editingQId}`, payload);
        showToast(`Đã cập nhật câu hỏi #${editingQId}.`);
      } else {
        await api.post(`/quizzes/${selectedQuizId}/questions`, payload);
        showToast(`Đã thêm câu hỏi (${qForm.question_type} / ${qForm.bloom_level}) vào đề #${selectedQuizId}.`);
      }
      setEditingQId(null);
      setQForm(EMPTY_Q);
      loadDetail(selectedQuizId);
      loadMaster();
    } catch (err) {
      setFormError(err.response?.data?.detail || 'Lỗi dữ liệu câu hỏi, vui lòng kiểm tra lại.');
    }
  };

  const handleDeleteQuestion = async (qid) => {
    if (!window.confirm(`Xác nhận xóa câu hỏi #${qid}?`)) return;
    try {
      await api.delete(`/quizzes/questions/${qid}`);
      showToast(`Đã xóa câu hỏi #${qid}.`);
      loadDetail(selectedQuizId);
      loadMaster();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể xóa câu hỏi.', 'error');
    }
  };

  const activeQuiz = quizzes.find((q) => q.quiz_id === selectedQuizId);
  const inputCls =
    'border border-borderline rounded-lg px-2.5 py-1.5 text-[12.5px] bg-subtle focus:bg-surface text-ink placeholder:text-ink-muted';

  return (
    <AppShell
      title="Soạn Đề kiểm tra Chuẩn 2025 & Ma trận Đặc tả A4"
      subtitle="Quản trị Master–Detail đủ 3 Phần (MCQ, Đúng/Sai 4 ý a–d, Trả lời ngắn), gắn cột điểm Thông tư 22 và In Đề + Ma trận chuẩn A4"
      actions={
        <div className="flex flex-wrap items-center gap-2">
          {selectedQuizId && (
            <button
              type="button"
              onClick={() => setPrintQuizId(selectedQuizId)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] border border-borderline bg-surface hover:bg-subtle text-primary text-[12px] font-semibold transition duration-150"
            >
              <Printer size={14} strokeWidth={1.75} />
              <span>Ma trận &amp; In Đề A4</span>
            </button>
          )}
          <button
            type="button"
            onClick={() => setAdaptiveOpen(true)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] bg-accent-solid hover:bg-accent-solidhover text-white text-[12px] font-semibold transition duration-150"
          >
            <Sparkles size={14} strokeWidth={1.75} />
            <span>Sinh đề phân hóa</span>
          </button>
        </div>
      }
    >
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
        {/* CỘT TRÁI (MASTER — 5/12) */}
        <div className="xl:col-span-5 space-y-4">
          <form
            onSubmit={handleSaveQuiz}
            className="bg-surface rounded-lg border border-borderline p-4 space-y-3"
          >
            <h2 className="font-heading text-[14.5px] font-bold text-primary flex items-center gap-1.5">
              <Plus size={16} strokeWidth={1.75} />
              <span>
                {editingQuizId ? `Chỉnh sửa Đề #${editingQuizId}` : 'Tạo Đề kiểm tra mới (Master)'}
              </span>
            </h2>

            <select
              required
              aria-label="Bài học liên kết"
              value={quizForm.lesson_id}
              onChange={(e) => setQuizForm({ ...quizForm, lesson_id: e.target.value })}
              className={`w-full py-2 ${inputCls}`}
            >
              {lessons.map((l) => (
                <option key={l.lesson_id} value={l.lesson_id}>
                  [{l.subject_code}] Bài #{l.lesson_id}: {l.title}
                </option>
              ))}
            </select>

            <input
              required
              minLength={3}
              placeholder="Tên đề kiểm tra hoặc bộ bài tập..."
              value={quizForm.title}
              onChange={(e) => setQuizForm({ ...quizForm, title: e.target.value })}
              className={`w-full px-3 py-2 text-[13px] ${inputCls}`}
            />

            <div className="grid grid-cols-3 gap-2">
              <div>
                <label className="block text-[11px] text-ink-muted mb-0.5">Khối lớp</label>
                <select
                  aria-label="Khối lớp đề thi"
                  value={quizForm.grade_level}
                  onChange={(e) => setQuizForm({ ...quizForm, grade_level: e.target.value })}
                  className={`w-full ${inputCls}`}
                >
                  {GRADE_LEVELS.map((g) => (
                    <option key={g} value={g}>
                      Khối {g}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[11px] text-ink-muted mb-0.5">Học kỳ</label>
                <select
                  aria-label="Học kỳ đề thi"
                  value={quizForm.semester}
                  onChange={(e) => setQuizForm({ ...quizForm, semester: e.target.value })}
                  className={`w-full ${inputCls}`}
                >
                  <option value={1}>Học kỳ I</option>
                  <option value={2}>Học kỳ II</option>
                </select>
              </div>
              <div>
                <label className="block text-[11px] text-ink-muted mb-0.5">Cột điểm TT22</label>
                <select
                  aria-label="Loại cột điểm Thông tư 22"
                  value={quizForm.assessment_type}
                  onChange={(e) => setQuizForm({ ...quizForm, assessment_type: e.target.value })}
                  className={`w-full ${inputCls}`}
                >
                  <option value="TX">Thường xuyên (×1)</option>
                  <option value="GK">Giữa kỳ (×2)</option>
                  <option value="CK">Cuối kỳ (×3)</option>
                  <option value="PRACTICE">Luyện tập</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-3 gap-2">
              <div>
                <label className="block text-[11px] text-ink-muted mb-0.5">Thời gian (phút)</label>
                <input
                  type="number"
                  min={1}
                  max={180}
                  value={quizForm.time_limit_min}
                  onChange={(e) => setQuizForm({ ...quizForm, time_limit_min: e.target.value })}
                  className={`w-full tabular-nums ${inputCls}`}
                />
              </div>
              <div>
                <label className="block text-[11px] text-ink-muted mb-0.5">Điểm đạt (/10)</label>
                <input
                  type="number"
                  min={0}
                  max={10}
                  step="0.5"
                  value={quizForm.pass_score}
                  onChange={(e) => setQuizForm({ ...quizForm, pass_score: e.target.value })}
                  className={`w-full tabular-nums ${inputCls}`}
                />
              </div>
              <div>
                <label className="block text-[11px] text-ink-muted mb-0.5">Trạng thái</label>
                <select
                  value={quizForm.is_active}
                  onChange={(e) => setQuizForm({ ...quizForm, is_active: e.target.value })}
                  className={`w-full ${inputCls}`}
                >
                  <option value={1}>Đang mở</option>
                  <option value={0}>Tạm khóa</option>
                </select>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="submit"
                className="bg-primary-solid hover:bg-primary-solidhover text-white text-[12.5px] font-semibold px-4 py-2 rounded-lg transition duration-150"
              >
                {editingQuizId ? 'Cập nhật Đề' : 'Lưu Đề mới'}
              </button>
              {editingQuizId && (
                <button
                  type="button"
                  onClick={() => setEditingQuizId(null)}
                  className="border border-borderline px-3 py-2 rounded-lg text-[12.5px] text-ink hover:bg-subtle"
                >
                  Hủy
                </button>
              )}
            </div>
          </form>

          {/* Danh sách Master */}
          <div className="bg-surface rounded-lg border border-borderline overflow-hidden">
            <div className="bg-primary-solid text-white px-4 py-2.5 text-[12px] font-bold uppercase tracking-wide">
              Danh sách Đề kiểm tra ({quizzes.length})
            </div>
            <div className="divide-y divide-borderline">
              {quizzes.map((q) => {
                const isSelected = q.quiz_id === selectedQuizId;
                return (
                  <div
                    key={q.quiz_id}
                    onClick={() => setSelectedQuizId(q.quiz_id)}
                    className={`p-3.5 cursor-pointer transition duration-150 ${
                      isSelected
                        ? 'bg-accent-soft border-l-4 border-l-accent'
                        : 'hover:bg-subtle/60'
                    }`}
                  >
                    <div className="flex justify-between items-start gap-2">
                      <div className="min-w-0">
                        <p className="text-[13px] font-bold text-ink">
                          #{q.quiz_id} • {q.title}
                        </p>
                        <div className="flex flex-wrap items-center gap-1.5 mt-1 text-[11px]">
                          <span
                            className={`px-1.5 py-0.5 rounded border font-semibold ${
                              (ASSESSMENT_TYPE_META[q.assessment_type] || ASSESSMENT_TYPE_META.TX).badgeClass
                            }`}
                          >
                            {(ASSESSMENT_TYPE_META[q.assessment_type] || ASSESSMENT_TYPE_META.TX).shortLabel}
                          </span>
                          <span className="text-ink-muted tabular-nums">
                            Khối {q.grade_level} · HK {q.semester === 2 ? 'II' : 'I'} · {q.question_count} câu · {q.time_limit_min}p
                          </span>
                        </div>
                      </div>
                      <div
                        className="flex items-center gap-1 shrink-0"
                        onClick={(e) => e.stopPropagation()}
                      >
                        <button
                          type="button"
                          title="Ma trận & In Đề A4"
                          onClick={() => setPrintQuizId(q.quiz_id)}
                          className="p-1.5 rounded-lg border border-borderline bg-surface hover:bg-subtle text-primary"
                        >
                          <Printer size={13} strokeWidth={1.75} />
                        </button>
                        <button
                          type="button"
                          title="Nhân bản đề kiểm tra này"
                          onClick={() => handleCloneQuiz(q.quiz_id)}
                          className="p-1.5 rounded-lg border border-borderline bg-surface hover:bg-subtle text-accent"
                        >
                          <Copy size={13} strokeWidth={1.75} />
                        </button>
                        <button
                          type="button"
                          title="Sửa thông tin đề"
                          onClick={() => {
                            setEditingQuizId(q.quiz_id);
                            setQuizForm({
                              lesson_id: q.lesson_id,
                              title: q.title,
                              time_limit_min: q.time_limit_min,
                              pass_score: q.pass_score,
                              is_active: q.is_active,
                              grade_level: q.grade_level || 10,
                              semester: q.semester || 1,
                              assessment_type: q.assessment_type || 'TX',
                              exam_format: q.exam_format || 'STANDARD_2025',
                            });
                          }}
                          className="p-1.5 rounded-lg border border-borderline bg-surface hover:bg-subtle text-primary"
                        >
                          <Edit3 size={13} strokeWidth={1.75} />
                        </button>
                        <button
                          type="button"
                          title="Xóa đề"
                          onClick={() => handleDeleteQuiz(q.quiz_id)}
                          className="p-1.5 rounded-lg border border-red-300 dark:border-red-800 bg-surface hover:bg-danger-soft text-danger"
                        >
                          <Trash2 size={13} strokeWidth={1.75} />
                        </button>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* CỘT PHẢI (DETAIL — 7/12) */}
        <div className="xl:col-span-7 space-y-4">
          {/* Thanh phân bố Ma trận Thang tư duy Bloom cho đề đang chọn */}
          <section className="bg-surface rounded-lg border border-borderline p-4 space-y-2.5">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-primary">
                <Layers size={16} strokeWidth={1.75} className="text-accent" />
                <h2 className="font-heading text-[14px] font-bold">
                  Ma trận Thang tư duy Bloom — Đề #{selectedQuizId || '—'}
                </h2>
              </div>
              <span className="text-[11.5px] text-ink-muted tabular-nums">
                Tổng {questions.length} câu
              </span>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              {bloomMatrix.map((b) => (
                <div
                  key={b.code}
                  className="p-2.5 rounded-lg bg-subtle border border-borderline space-y-1"
                >
                  <div className="flex items-center justify-between text-[11.5px]">
                    <span className="font-semibold text-ink">{b.label}</span>
                    <span className="font-mono font-bold text-primary tabular-nums">{b.pct}%</span>
                  </div>
                  <div className="w-full h-1.5 rounded-full bg-canvas overflow-hidden">
                    <div
                      className="h-full rounded-full bg-accent"
                      style={{ width: `${b.pct}%` }}
                    />
                  </div>
                  <p className="text-[11px] text-ink-muted tabular-nums">{b.count} câu hỏi</p>
                </div>
              ))}
            </div>
          </section>

          {/* Form thêm/sửa câu hỏi */}
          <form
            onSubmit={handleSaveQuestion}
            className="bg-surface rounded-lg border border-borderline p-4 space-y-3"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-heading text-[14.5px] font-bold text-accent">
                {editingQId
                  ? `Chỉnh sửa Câu hỏi #${editingQId}`
                  : `Thêm Câu hỏi vào Đề: ${activeQuiz?.title || '...'}`}
              </h2>
              <button
                type="button"
                onClick={() => setPreviewKatex((p) => !p)}
                className="inline-flex items-center gap-1 text-[12px] font-semibold text-primary hover:underline"
              >
                <Eye size={14} strokeWidth={1.75} />
                <span>{previewKatex ? 'Ẩn khung xem trước' : 'Xem trước công thức KaTeX'}</span>
              </button>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-5 gap-1.5 p-1 bg-subtle border border-borderline rounded-[10px]">
              {Object.values(QUESTION_TYPES).map((qt) => (
                <button
                  type="button"
                  key={qt.code}
                  onClick={() => handleChangeQuestionType(qt.code)}
                  className={`py-1.5 px-2 rounded-lg text-[11.5px] font-semibold transition duration-150 ${
                    qForm.question_type === qt.code
                      ? 'bg-primary-solid text-white'
                      : 'text-ink-secondary hover:text-ink'
                  }`}
                >
                  {qt.shortLabel}
                </button>
              ))}
            </div>

            {formError && (
              <div className="p-2.5 rounded-lg bg-danger-soft border border-red-300 dark:border-red-800 text-[12.5px] font-medium text-danger">
                {formError}
              </div>
            )}

            <textarea
              required
              minLength={5}
              rows={2}
              placeholder="Nội dung câu hỏi (hỗ trợ LaTeX như $v_0 = 30\text{ m/s}$, $\Delta = b^2 - 4ac$)..."
              value={qForm.content}
              onChange={(e) => setQForm({ ...qForm, content: e.target.value })}
              className={`w-full px-3 py-2 text-[13px] ${inputCls}`}
            />

            {qForm.question_type === 'MCQ' && (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                <input
                  required
                  placeholder="Phương án A *"
                  value={qForm.option_a}
                  onChange={(e) => setQForm({ ...qForm, option_a: e.target.value })}
                  className={inputCls}
                />
                <input
                  required
                  placeholder="Phương án B *"
                  value={qForm.option_b}
                  onChange={(e) => setQForm({ ...qForm, option_b: e.target.value })}
                  className={inputCls}
                />
                <input
                  required
                  placeholder="Phương án C *"
                  value={qForm.option_c}
                  onChange={(e) => setQForm({ ...qForm, option_c: e.target.value })}
                  className={inputCls}
                />
                <input
                  required
                  placeholder="Phương án D *"
                  value={qForm.option_d}
                  onChange={(e) => setQForm({ ...qForm, option_d: e.target.value })}
                  className={inputCls}
                />
              </div>
            )}

            {qForm.question_type === 'TRUE_FALSE_GROUP' && (
              <div className="space-y-2.5 p-3 rounded-[10px] bg-subtle/60 border border-borderline">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="text-[12px] font-bold text-primary">
                    Nhập đủ 4 mệnh đề a, b, c, d (Phần II · Chấm lũy tiến 0,1 / 0,25 / 0,5 / 1,0)
                  </p>
                </div>
                {(qForm.sub_items || EMPTY_SUB_ITEMS()).map((it, idx) => (
                  <div
                    key={it.key}
                    className="p-2.5 rounded-lg bg-surface border border-borderline space-y-2"
                  >
                    <div className="flex flex-col sm:flex-row sm:items-center gap-2">
                      <span className="w-6 h-6 rounded bg-subtle border border-borderline font-mono font-bold text-[12px] text-primary flex items-center justify-center shrink-0 uppercase">
                        {it.key}
                      </span>
                      <input
                        required
                        placeholder={`Nội dung mệnh đề ${it.key}) (hỗ trợ KaTeX $...$)...`}
                        value={it.text}
                        onChange={(e) => handleUpdateSubItem(idx, { text: e.target.value })}
                        className={`flex-1 ${inputCls}`}
                      />
                      <div className="inline-flex rounded-lg border border-borderline p-0.5 bg-subtle shrink-0">
                        <button
                          type="button"
                          onClick={() => handleUpdateSubItem(idx, { is_true: true })}
                          className={`px-2.5 py-1 rounded text-[11.5px] font-semibold ${
                            it.is_true ? 'bg-primary-solid text-white' : 'text-ink-secondary'
                          }`}
                        >
                          Đúng
                        </button>
                        <button
                          type="button"
                          onClick={() => handleUpdateSubItem(idx, { is_true: false })}
                          className={`px-2.5 py-1 rounded text-[11.5px] font-semibold ${
                            !it.is_true ? 'bg-accent-solid text-white' : 'text-ink-secondary'
                          }`}
                        >
                          Sai
                        </button>
                      </div>
                    </div>
                    <input
                      required
                      placeholder={`Giải thích ngắn cho mệnh đề ${it.key})...`}
                      value={it.explanation}
                      onChange={(e) => handleUpdateSubItem(idx, { explanation: e.target.value })}
                      className={`w-full ${inputCls}`}
                    />
                  </div>
                ))}
              </div>
            )}

            {qForm.question_type === 'NUMERIC' && (
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                <div>
                  <label className="block text-[11px] text-ink-muted mb-0.5">Đáp số chuẩn *</label>
                  <input
                    required
                    placeholder="Ví dụ: 91.84"
                    value={qForm.expected_answer}
                    onChange={(e) => setQForm({ ...qForm, expected_answer: e.target.value })}
                    className={`w-full tabular-nums ${inputCls}`}
                  />
                </div>
                <div>
                  <label className="block text-[11px] text-ink-muted mb-0.5">Sai số (±tolerance)</label>
                  <input
                    type="number"
                    min={0}
                    step="0.01"
                    value={qForm.tolerance}
                    onChange={(e) => setQForm({ ...qForm, tolerance: e.target.value })}
                    className={`w-full tabular-nums ${inputCls}`}
                  />
                </div>
                <div>
                  <label className="block text-[11px] text-ink-muted mb-0.5">Đơn vị đo</label>
                  <input
                    placeholder="m, m/s, V, Hz..."
                    value={qForm.unit}
                    onChange={(e) => setQForm({ ...qForm, unit: e.target.value })}
                    className={`w-full font-mono ${inputCls}`}
                  />
                </div>
              </div>
            )}

            {qForm.question_type === 'FILL_BLANK' && (
              <div>
                <label className="block text-[11.5px] text-ink-secondary mb-1">
                  Đáp án chuẩn (ngăn cách nhiều cách viết chấp nhận được bằng dấu <code className="font-mono">|</code>):
                </label>
                <input
                  required
                  placeholder="Ví dụ: XOR|cổng XOR|cong XOR"
                  value={qForm.expected_answer}
                  onChange={(e) => setQForm({ ...qForm, expected_answer: e.target.value })}
                  className={`w-full ${inputCls}`}
                />
              </div>
            )}

            {qForm.question_type === 'TRUE_FALSE' && (
              <div>
                <label className="block text-[11.5px] text-ink-secondary mb-1">
                  Đáp án chuẩn của nhận định:
                </label>
                <select
                  value={qForm.expected_answer || 'TRUE'}
                  onChange={(e) => setQForm({ ...qForm, expected_answer: e.target.value })}
                  className={`font-semibold ${inputCls}`}
                >
                  <option value="TRUE">Đúng (TRUE)</option>
                  <option value="FALSE">Sai (FALSE)</option>
                </select>
              </div>
            )}

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              {qForm.question_type === 'MCQ' ? (
                <select
                  value={qForm.correct_option}
                  onChange={(e) => setQForm({ ...qForm, correct_option: e.target.value })}
                  className={`font-semibold ${inputCls}`}
                >
                  {['A', 'B', 'C', 'D'].map((o) => (
                    <option key={o} value={o}>
                      Đáp án: {o}
                    </option>
                  ))}
                </select>
              ) : (
                <div className="px-2.5 py-1.5 rounded-lg bg-subtle border border-borderline text-[12px] text-ink-secondary flex items-center">
                  {QUESTION_TYPES[qForm.question_type]?.shortLabel}
                </div>
              )}

              <select
                aria-label="Mức tư duy Bloom"
                value={qForm.bloom_level}
                onChange={(e) => setQForm({ ...qForm, bloom_level: e.target.value })}
                className={inputCls}
              >
                {BLOOM_ORDER.map((b) => (
                  <option key={b} value={b}>
                    Bloom: {BLOOM_META[b].label}
                  </option>
                ))}
              </select>

              <select
                value={qForm.difficulty}
                onChange={(e) => setQForm({ ...qForm, difficulty: e.target.value })}
                className={inputCls}
              >
                <option value="EASY">Cơ bản</option>
                <option value="MEDIUM">Thông hiểu</option>
                <option value="HARD">Vận dụng cao</option>
              </select>

              <input
                type="number"
                step="0.5"
                min="0.5"
                max="10"
                value={qForm.weight}
                onChange={(e) => setQForm({ ...qForm, weight: e.target.value })}
                className={`tabular-nums ${inputCls}`}
                placeholder="Trọng số"
              />
            </div>

            <input
              placeholder="Gợi ý phương pháp giải (làm nền cho Gia sư Socratic tầng 2)..."
              value={qForm.hint}
              onChange={(e) => setQForm({ ...qForm, hint: e.target.value })}
              className={`w-full px-3 ${inputCls}`}
            />

            <input
              required
              minLength={3}
              placeholder="Lời giải & công thức chi tiết..."
              value={qForm.explanation}
              onChange={(e) => setQForm({ ...qForm, explanation: e.target.value })}
              className={`w-full px-3 ${inputCls}`}
            />

            {previewKatex && (
              <div className="p-3.5 rounded-lg bg-subtle border border-borderline space-y-2 text-[13px] text-ink">
                <p className="text-[11.5px] font-bold uppercase text-primary">Xem trước KaTeX:</p>
                <div>
                  <span className="font-semibold">Câu hỏi: </span>
                  <MathMarkdown content={qForm.content || '*Chưa nhập câu hỏi*'} inline />
                </div>
                {qForm.question_type === 'TRUE_FALSE_GROUP' && (
                  <div className="space-y-1 pl-2 border-l-2 border-primary/40">
                    {(qForm.sub_items || []).map((it) => (
                      <div key={it.key} className="text-[12.5px]">
                        <b>{it.key}) [{it.is_true ? 'Đúng' : 'Sai'}]: </b>
                        <MathMarkdown content={it.text || '*Chưa nhập*'} inline />
                      </div>
                    ))}
                  </div>
                )}
                {qForm.explanation && (
                  <div>
                    <span className="font-semibold text-accent">Lời giải: </span>
                    <MathMarkdown content={qForm.explanation} inline />
                  </div>
                )}
              </div>
            )}

            <div className="flex items-center gap-2">
              <button
                type="submit"
                disabled={!selectedQuizId}
                className="bg-accent-solid hover:bg-accent-solidhover disabled:opacity-50 text-white text-[12.5px] font-semibold px-4 py-2 rounded-lg transition duration-150"
              >
                {editingQId ? 'Cập nhật Câu hỏi' : 'Thêm Câu hỏi vào Đề'}
              </button>
              {editingQId && (
                <button
                  type="button"
                  onClick={() => {
                    setEditingQId(null);
                    setFormError('');
                    setQForm(EMPTY_Q);
                  }}
                  className="border border-borderline px-3 py-2 rounded-lg text-[12.5px] text-ink hover:bg-subtle"
                >
                  Hủy sửa
                </button>
              )}
            </div>
          </form>

          {/* Ngân hàng câu hỏi Detail */}
          <div className="bg-surface rounded-lg border border-borderline overflow-hidden">
            <div className="bg-subtle border-b border-borderline px-4 py-2.5 flex flex-wrap items-center justify-between gap-2">
              <span className="text-[12.5px] font-bold text-primary">
                Ngân hàng câu hỏi Đề #{selectedQuizId || '—'} ({filteredQuestions.length}/
                {questions.length} câu)
              </span>

              <div className="flex flex-wrap items-center gap-2">
                <select
                  aria-label="Lọc mức Bloom"
                  value={filterBloom}
                  onChange={(e) => setFilterBloom(e.target.value)}
                  className="border border-borderline rounded-lg px-2 py-1 text-[11.5px] bg-surface text-ink"
                >
                  <option value="">Mọi mức Bloom</option>
                  {BLOOM_ORDER.map((b) => (
                    <option key={b} value={b}>
                      {BLOOM_META[b].label}
                    </option>
                  ))}
                </select>
                <select
                  aria-label="Lọc loại câu hỏi"
                  value={filterType}
                  onChange={(e) => setFilterType(e.target.value)}
                  className="border border-borderline rounded-lg px-2 py-1 text-[11.5px] bg-surface text-ink"
                >
                  <option value="">Tất cả định dạng</option>
                  {Object.values(QUESTION_TYPES).map((qt) => (
                    <option key={qt.code} value={qt.code}>
                      {qt.shortLabel}
                    </option>
                  ))}
                </select>
                <select
                  aria-label="Lọc độ khó"
                  value={filterDiff}
                  onChange={(e) => setFilterDiff(e.target.value)}
                  className="border border-borderline rounded-lg px-2 py-1 text-[11.5px] bg-surface text-ink"
                >
                  <option value="">Mọi độ khó</option>
                  <option value="EASY">Cơ bản</option>
                  <option value="MEDIUM">Thông hiểu</option>
                  <option value="HARD">Vận dụng cao</option>
                </select>
              </div>
            </div>

            <div className="divide-y divide-borderline">
              {filteredQuestions.map((q, i) => {
                const qtype = q.question_type || 'MCQ';
                const bloomMeta = BLOOM_META[q.bloom_level] || BLOOM_META.UNDERSTAND;
                const diffMeta = DIFFICULTY_META[q.difficulty] || DIFFICULTY_META.MEDIUM;
                return (
                  <div key={q.question_id} className="p-3.5 text-[13px] space-y-1.5">
                    <div className="flex justify-between items-start gap-2">
                      <div className="space-y-1">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="font-bold text-primary">Câu {i + 1}</span>
                          <span className="text-[10.5px] font-semibold px-2 py-0.5 rounded-full bg-primary-soft text-primary border border-blue-200 dark:border-blue-800">
                            {(EXAM_PART_META[q.exam_part]?.shortTitle || 'Phần I').split(' · ')[0]}
                          </span>
                          <span className="text-[11px] px-2 py-0.5 rounded-full bg-subtle border border-borderline text-ink-secondary font-medium">
                            {QUESTION_TYPES[qtype]?.shortLabel || qtype}
                          </span>
                          <span
                            className={`text-[11px] font-semibold px-2 py-0.5 rounded-full border ${bloomMeta.badgeClass}`}
                          >
                            Bloom: {bloomMeta.label}
                          </span>
                          <span
                            className={`text-[11px] font-semibold px-2 py-0.5 rounded-full border ${diffMeta.badgeClass}`}
                          >
                            {diffMeta.label}
                          </span>
                          <span className="text-[11.5px] text-ink-muted tabular-nums">
                            w = {q.weight}
                          </span>
                        </div>
                        <div className="font-medium text-ink">
                          <MathMarkdown content={q.content} inline />
                        </div>
                      </div>

                      <div className="flex items-center gap-1.5 shrink-0">
                        <button
                          type="button"
                          onClick={() => {
                            setEditingQId(q.question_id);
                            setFormError('');
                            setQForm({
                              question_type: qtype,
                              bloom_level: q.bloom_level || 'UNDERSTAND',
                              content: q.content,
                              option_a: q.option_a || '',
                              option_b: q.option_b || '',
                              option_c: q.option_c || '',
                              option_d: q.option_d || '',
                              correct_option: q.correct_option || 'A',
                              expected_answer: q.expected_answer || '',
                              tolerance: q.tolerance ?? 0.01,
                              unit: q.unit || '',
                              hint: q.hint || '',
                              difficulty: q.difficulty,
                              weight: q.weight,
                              explanation: q.explanation,
                              sub_items:
                                q.sub_items?.length === 4 ? q.sub_items : EMPTY_SUB_ITEMS(),
                            });
                          }}
                          className="p-1.5 rounded-lg border border-borderline text-primary hover:bg-subtle"
                        >
                          <Edit3 size={13} strokeWidth={1.75} />
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDeleteQuestion(q.question_id)}
                          className="p-1.5 rounded-lg border border-red-300 dark:border-red-800 text-danger hover:bg-danger-soft"
                        >
                          <Trash2 size={13} strokeWidth={1.75} />
                        </button>
                      </div>
                    </div>

                    {qtype === 'MCQ' ? (
                      <p className="text-[12px] text-ink-secondary">
                        A: {q.option_a} | B: {q.option_b} | C: {q.option_c} | D: {q.option_d} —{' '}
                        <b className="text-success">Đúng: {q.correct_option}</b>
                      </p>
                    ) : qtype === 'TRUE_FALSE_GROUP' && q.sub_items?.length > 0 ? (
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5 text-[12px] text-ink-secondary pt-0.5">
                        {q.sub_items.map((it) => (
                          <div key={it.key} className="px-2 py-1 rounded bg-subtle/60 border border-bordersubtle">
                            <b className={it.is_true ? 'text-success' : 'text-danger'}>
                              {it.key}) {it.is_true ? 'Đúng' : 'Sai'}:
                            </b>{' '}
                            <MathMarkdown content={it.text} inline />
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-[12px] text-ink-secondary">
                        Đáp án chuẩn:{' '}
                        <b className="text-success">
                          {q.expected_answer} {q.unit || ''}
                          {qtype === 'NUMERIC' ? ` (±${q.tolerance ?? 0.01})` : ''}
                        </b>
                      </p>
                    )}
                    <p className="text-[12px] text-ink-muted">
                      <b>Giải thích:</b> <MathMarkdown content={q.explanation} inline />
                    </p>
                  </div>
                );
              })}

              {filteredQuestions.length === 0 && (
                <p className="p-6 text-center text-[13px] text-ink-muted">
                  Không có câu hỏi nào khớp bộ lọc hiện tại.
                </p>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Modal Trình tạo Đề thi Phân hóa theo Ma trận Bloom */}
      <Modal
        open={adaptiveOpen}
        title="Sinh đề Ôn tập tự động theo Ma trận Bloom"
        onClose={() => setAdaptiveOpen(false)}
        maxWidth="max-w-lg"
      >
        <form onSubmit={handleGenerateAdaptive} className="space-y-3.5 text-[13px]">
          <p className="text-ink-secondary">
            Chọn phân môn và số lượng câu hỏi cho từng bậc tư duy Bloom để hệ thống tự động rút câu hỏi
            từ ngân hàng và tạo bộ đề cân bằng.
          </p>

          <div>
            <label className="block text-[12px] font-semibold text-ink-secondary mb-1">
              Tên bộ đề mới *
            </label>
            <input
              required
              minLength={3}
              value={adaptiveForm.title}
              onChange={(e) => setAdaptiveForm({ ...adaptiveForm, title: e.target.value })}
              className={`w-full py-2 ${inputCls}`}
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <div>
              <label className="block text-[12px] font-semibold text-ink-secondary mb-1">
                Bài học gắn kết
              </label>
              <select
                required
                value={adaptiveForm.lesson_id}
                onChange={(e) => setAdaptiveForm({ ...adaptiveForm, lesson_id: e.target.value })}
                className={`w-full py-2 ${inputCls}`}
              >
                {lessons.map((l) => (
                  <option key={l.lesson_id} value={l.lesson_id}>
                    [{l.subject_code}] {l.title}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-[12px] font-semibold text-ink-secondary mb-1">
                Ưu tiên nguồn câu hỏi môn
              </label>
              <select
                value={adaptiveForm.subject_id}
                onChange={(e) => setAdaptiveForm({ ...adaptiveForm, subject_id: e.target.value })}
                className={`w-full py-2 ${inputCls}`}
              >
                <option value="">Theo bài học đã chọn</option>
                {subjects.map((s) => (
                  <option key={s.subject_id} value={s.subject_id}>
                    {s.code} • {s.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="p-3 rounded-lg bg-subtle border border-borderline space-y-2">
            <p className="text-[12px] font-bold text-primary">Phân bổ số câu theo 4 mức Bloom:</p>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              {BLOOM_ORDER.map((b) => (
                <div key={b}>
                  <label className="block text-[11px] text-ink-secondary mb-0.5">
                    {BLOOM_META[b].label}
                  </label>
                  <input
                    type="number"
                    min={0}
                    max={15}
                    value={adaptiveForm[b]}
                    onChange={(e) => setAdaptiveForm({ ...adaptiveForm, [b]: e.target.value })}
                    className={`w-full tabular-nums ${inputCls}`}
                  />
                </div>
              ))}
            </div>
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setAdaptiveOpen(false)}
              className="px-3.5 py-2 rounded-lg border border-borderline text-ink-secondary hover:bg-subtle font-semibold"
            >
              Hủy
            </button>
            <button
              type="submit"
              disabled={generatingAdaptive}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-accent-solid hover:bg-accent-solidhover disabled:opacity-50 text-white font-semibold"
            >
              <Sparkles size={14} strokeWidth={1.75} />
              <span>{generatingAdaptive ? 'Đang sinh đề...' : 'Tạo đề phân hóa ngay'}</span>
            </button>
          </div>
        </form>
      </Modal>
      <ExamPrintModal
        open={printQuizId !== null}
        quizId={printQuizId}
        onClose={() => setPrintQuizId(null)}
      />
    </AppShell>
  );
}
