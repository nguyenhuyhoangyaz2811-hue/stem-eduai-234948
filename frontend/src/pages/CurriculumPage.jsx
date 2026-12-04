import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  BookOpen,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  Edit3,
  Eye,
  FlaskConical,
  LayoutGrid,
  List,
  Plus,
  Search,
  Trash2,
} from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import DisciplineArt from '../components/UI/DisciplineArt';
import MathMarkdown from '../components/UI/MathMarkdown';
import { CardSkeleton, TableSkeleton } from '../components/UI/Skeleton';
import StudyCompanionDrawer from '../components/UI/StudyCompanionDrawer';
import { useToast } from '../components/UI/Toast';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';
import {
  DIFFICULTY_META,
  DISCIPLINE_META,
  GRADE_LEVELS,
  SUBJECT_META,
} from '../constants/stemConstants';

export default function CurriculumPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [searchParams, setSearchParams] = useSearchParams();
  const canEdit = Boolean(user && ['TEACHER', 'ADMIN'].includes(user.role));

  const [subjects, setSubjects] = useState([]);
  const [disciplines, setDisciplines] = useState([]);
  const [topics, setTopics] = useState([]);
  const [lessons, setLessons] = useState([]);
  const [loading, setLoading] = useState(true);
  const [viewMode, setViewMode] = useState(() => (canEdit ? 'table' : 'grid'));

  // Bộ lọc đa tiêu chí (4 trụ cột + 8 môn học chuyên sâu)
  const [selectedSubject, setSelectedSubject] = useState(searchParams.get('subject_id') || '');
  const [selectedDiscipline, setSelectedDiscipline] = useState(searchParams.get('discipline') || '');
  const [gradeFilter, setGradeFilter] = useState('');
  const [difficultyFilter, setDifficultyFilter] = useState('');
  const [completionFilter, setCompletionFilter] = useState('');
  const [search, setSearch] = useState('');

  // Form biên soạn dành cho Giáo viên / Admin
  const [showAuthoring, setShowAuthoring] = useState(false);
  const [previewLessonMd, setPreviewLessonMd] = useState(false);
  const [topicForm, setTopicForm] = useState({
    subject_id: 1,
    discipline_id: '',
    title: '',
    grade_level: 10,
    difficulty: 'MEDIUM',
    learning_goal: '',
  });
  const [lessonForm, setLessonForm] = useState({
    topic_id: '',
    title: '',
    content_md: '',
    duration_min: 25,
    status: 'PUBLISHED',
  });
  const [editingLessonId, setEditingLessonId] = useState(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [subRes, discRes, topRes, lesRes] = await Promise.all([
        api.get('/subjects'),
        api.get('/disciplines').catch(() => ({ data: [] })),
        api.get('/subjects/topics/all', {
          params: selectedSubject ? { subject_id: selectedSubject } : {},
        }),
        api.get('/lessons', {
          params: {
            ...(selectedSubject && { subject_id: selectedSubject }),
            ...(selectedDiscipline && { discipline_code: selectedDiscipline }),
            ...(gradeFilter && { grade_level: gradeFilter }),
            ...(difficultyFilter && { difficulty: difficultyFilter }),
            ...(search.trim() && { q: search.trim() }),
          },
        }),
      ]);
      setSubjects(subRes.data);
      setDisciplines(Array.isArray(discRes.data) ? discRes.data : []);
      setTopics(topRes.data);
      setLessons(lesRes.data);
      setLessonForm((prev) => ({
        ...prev,
        topic_id: prev.topic_id || topRes.data[0]?.topic_id || '',
      }));
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không tải được danh mục học liệu.', 'error');
    } finally {
      setLoading(false);
    }
  }, [selectedSubject, selectedDiscipline, gradeFilter, difficultyFilter, search, showToast]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const filteredLessons = useMemo(() => {
    if (completionFilter === 'completed') {
      return lessons.filter((l) => l.is_completed === 1);
    }
    if (completionFilter === 'incomplete') {
      return lessons.filter((l) => l.is_completed !== 1);
    }
    return lessons;
  }, [lessons, completionFilter]);

  const handleSelectSubject = (val) => {
    setSelectedSubject(val);
    setSelectedDiscipline('');
    if (val) setSearchParams({ subject_id: val });
    else setSearchParams({});
  };

  const handleSelectDiscipline = (code) => {
    const next = selectedDiscipline === code ? '' : code;
    setSelectedDiscipline(next);
    setSelectedSubject('');
    if (next) setSearchParams({ discipline: next });
    else setSearchParams({});
  };

  const handleCreateTopic = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/subjects/${topicForm.subject_id}/topics`, {
        title: topicForm.title,
        grade_level: Number(topicForm.grade_level),
        difficulty: topicForm.difficulty,
        learning_goal: topicForm.learning_goal,
        display_order: 1,
        ...(topicForm.discipline_id ? { discipline_id: Number(topicForm.discipline_id) } : {}),
      });
      setTopicForm({ ...topicForm, title: '', learning_goal: '' });
      showToast('Đã tạo chủ đề học tập mới.');
      loadData();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể thêm chủ đề.', 'error');
    }
  };

  const handleSaveLesson = async (e) => {
    e.preventDefault();
    const payload = {
      ...lessonForm,
      topic_id: Number(lessonForm.topic_id),
      duration_min: Number(lessonForm.duration_min),
    };
    try {
      if (editingLessonId) {
        await api.put(`/lessons/${editingLessonId}`, payload);
        showToast(`Đã cập nhật bài học #${editingLessonId}.`);
      } else {
        await api.post('/lessons', payload);
        showToast('Đã xuất bản bài học STEM mới.');
      }
      setEditingLessonId(null);
      setLessonForm({
        topic_id: topics[0]?.topic_id || '',
        title: '',
        content_md: '',
        duration_min: 25,
        status: 'PUBLISHED',
      });
      loadData();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể lưu bài học.', 'error');
    }
  };

  const handleDeleteLesson = async (id) => {
    if (!window.confirm(`Xác nhận xóa bài học #${id}?`)) return;
    try {
      await api.delete(`/lessons/${id}`);
      showToast(`Đã xóa bài học #${id}.`);
      loadData();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể xóa bài học.', 'error');
    }
  };

  const inputCls =
    'border border-borderline rounded-lg px-2.5 py-2 text-[12.5px] bg-subtle focus:bg-surface text-ink placeholder:text-ink-muted';

  return (
    <AppShell
      title="Danh mục 4 Phân môn S–T–E–M & Kho Bài học"
      subtitle="Tra cứu chuyên đề lý thuyết hỗ trợ công thức LaTeX, phòng mô phỏng và đề luyện tập theo khối lớp 6–12"
      actions={
        canEdit && (
          <button
            type="button"
            onClick={() => setShowAuthoring((p) => !p)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-primary-solid hover:bg-primary-solidhover text-white text-[12px] font-semibold transition duration-150"
          >
            <Plus size={15} strokeWidth={1.75} />
            <span>{showAuthoring ? 'Thu gọn khung biên soạn' : 'Soạn Chủ đề / Bài học'}</span>
          </button>
        )
      }
    >
      {/* Thanh chọn nhanh 4 phân môn S - T - E - M */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-2.5 mb-5">
        <button
          type="button"
          onClick={() => handleSelectSubject('')}
          className={`p-3 rounded-lg border text-left transition duration-150 ${
            selectedSubject === ''
              ? 'bg-primary-solid text-white border-primary-solid'
              : 'bg-surface border-borderline text-ink hover:bg-subtle'
          }`}
        >
          <p className="text-[12px] font-bold">TẤT CẢ S–T–E–M</p>
          <p
            className={`text-[11.5px] mt-0.5 tabular-nums ${
              selectedSubject === '' ? 'text-white/80' : 'text-ink-muted'
            }`}
          >
            {subjects.reduce((acc, s) => acc + (s.lesson_count || 0), 0)} bài học
          </p>
        </button>

        {subjects.map((s) => {
          const active = selectedSubject === String(s.subject_id);
          const meta = SUBJECT_META[s.code] || SUBJECT_META.SCI;
          return (
            <button
              type="button"
              key={s.subject_id}
              onClick={() => handleSelectSubject(String(s.subject_id))}
              className={`p-3 rounded-lg border text-left transition duration-150 ${
                active
                  ? 'bg-accent-solid text-white border-accent-solid'
                  : 'bg-surface border-borderline text-ink hover:bg-subtle'
              }`}
            >
              <p className="text-[12px] font-bold truncate flex items-center gap-1.5">
                {!active && (
                  <span
                    className="w-2 h-2 rounded-full shrink-0"
                    style={{ backgroundColor: meta.accentVar }}
                  />
                )}
                <span className="truncate">
                  {s.code} • {s.name}
                </span>
              </p>
              <p
                className={`text-[11.5px] mt-0.5 tabular-nums ${
                  active ? 'text-white/85' : 'text-ink-muted'
                }`}
              >
                {s.topic_count} chủ đề • {s.lesson_count} bài
              </p>
            </button>
          );
        })}
      </div>

      {/* Dải chọn 8 Môn học Chuyên sâu có hình minh họa SVG riêng (V4.0) */}
      {disciplines.length > 0 && (
        <div className="grid grid-cols-2 sm:grid-cols-4 xl:grid-cols-8 gap-2 mb-5">
          {disciplines.map((d) => {
            const active = selectedDiscipline === d.code;
            return (
              <button
                type="button"
                key={d.code}
                onClick={() => handleSelectDiscipline(d.code)}
                className={`p-2.5 rounded-[10px] border text-left transition duration-150 flex items-center gap-2 ${
                  active
                    ? 'bg-primary-soft border-primary text-primary'
                    : 'bg-surface border-borderline text-ink hover:bg-subtle'
                }`}
              >
                <DisciplineArt code={d.code} color={d.accent_color} size={22} />
                <div className="min-w-0">
                  <p className="text-[11.5px] font-bold truncate">
                    {DISCIPLINE_META[d.code]?.shortName || d.name}
                  </p>
                  <p className="text-[10.5px] font-mono text-ink-muted tabular-nums">
                    {d.lesson_count} bài
                  </p>
                </div>
              </button>
            );
          })}
        </div>
      )}

      {/* Khu vực biên soạn Chủ đề & Bài học (Giáo viên / Admin) */}
      {canEdit && (showAuthoring || editingLessonId) && (
        <section className="grid grid-cols-1 xl:grid-cols-12 gap-5 mb-6">
          <form
            onSubmit={handleCreateTopic}
            className="xl:col-span-5 bg-surface rounded-lg border border-borderline p-4 space-y-3"
          >
            <h2 className="font-heading text-[14.5px] font-bold text-primary">
              Thêm Chủ đề chương trình mới
            </h2>
            <div className="grid grid-cols-3 gap-2">
              <select
                aria-label="Phân môn"
                value={topicForm.subject_id}
                onChange={(e) => setTopicForm({ ...topicForm, subject_id: e.target.value })}
                className={inputCls}
              >
                {subjects.map((s) => (
                  <option key={s.subject_id} value={s.subject_id}>
                    {s.code}
                  </option>
                ))}
              </select>
              <select
                aria-label="Khối lớp"
                value={topicForm.grade_level}
                onChange={(e) => setTopicForm({ ...topicForm, grade_level: e.target.value })}
                className={inputCls}
              >
                {GRADE_LEVELS.map((g) => (
                  <option key={g} value={g}>
                    Khối {g}
                  </option>
                ))}
              </select>
              <select
                aria-label="Độ khó"
                value={topicForm.difficulty}
                onChange={(e) => setTopicForm({ ...topicForm, difficulty: e.target.value })}
                className={inputCls}
              >
                <option value="EASY">Cơ bản</option>
                <option value="MEDIUM">Thông hiểu</option>
                <option value="HARD">Vận dụng cao</option>
              </select>
            </div>
            {disciplines.length > 0 && (
              <select
                aria-label="Môn học chuyên sâu"
                value={topicForm.discipline_id}
                onChange={(e) => {
                  const chosen = disciplines.find((d) => String(d.discipline_id) === e.target.value);
                  setTopicForm({
                    ...topicForm,
                    discipline_id: e.target.value,
                    ...(chosen ? { subject_id: chosen.subject_id } : {}),
                  });
                }}
                className={`w-full ${inputCls}`}
              >
                <option value="">Tự động gán môn theo trụ cột S–T–E–M</option>
                {disciplines.map((d) => (
                  <option key={d.discipline_id} value={d.discipline_id}>
                    {d.name} ({d.subject_code})
                  </option>
                ))}
              </select>
            )}
            <input
              required
              minLength={3}
              placeholder="Tên chủ đề mới..."
              value={topicForm.title}
              onChange={(e) => setTopicForm({ ...topicForm, title: e.target.value })}
              className={`w-full ${inputCls}`}
            />
            <input
              placeholder="Chuẩn đầu ra kiến thức cần đạt..."
              value={topicForm.learning_goal}
              onChange={(e) => setTopicForm({ ...topicForm, learning_goal: e.target.value })}
              className={`w-full ${inputCls}`}
            />
            <button
              type="submit"
              className="bg-primary-solid hover:bg-primary-solidhover text-white text-[12.5px] font-semibold px-4 py-2 rounded-lg transition duration-150"
            >
              Lưu Chủ đề
            </button>
          </form>

          <form
            onSubmit={handleSaveLesson}
            className="xl:col-span-7 bg-surface rounded-lg border border-borderline p-4 space-y-3"
          >
            <div className="flex items-center justify-between">
              <h2 className="font-heading text-[14.5px] font-bold text-accent">
                {editingLessonId
                  ? `Chỉnh sửa Bài học #${editingLessonId}`
                  : 'Biên soạn Bài học STEM (hỗ trợ Markdown & LaTeX)'}
              </h2>
              <button
                type="button"
                onClick={() => setPreviewLessonMd((p) => !p)}
                className="inline-flex items-center gap-1 text-[12px] font-semibold text-primary hover:underline"
              >
                <Eye size={14} strokeWidth={1.75} />
                <span>{previewLessonMd ? 'Quay lại soạn thảo' : 'Xem trước KaTeX'}</span>
              </button>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              <select
                required
                aria-label="Chủ đề bài học"
                value={lessonForm.topic_id}
                onChange={(e) => setLessonForm({ ...lessonForm, topic_id: e.target.value })}
                className={`sm:col-span-2 ${inputCls}`}
              >
                {topics.map((t) => (
                  <option key={t.topic_id} value={t.topic_id}>
                    [{t.subject_code} • Khối {t.grade_level}] {t.title}
                  </option>
                ))}
              </select>
              <input
                type="number"
                min={1}
                max={180}
                value={lessonForm.duration_min}
                onChange={(e) => setLessonForm({ ...lessonForm, duration_min: e.target.value })}
                className={`${inputCls} tabular-nums`}
                placeholder="Thời lượng (phút)"
              />
            </div>

            <input
              required
              minLength={3}
              placeholder="Tiêu đề bài học..."
              value={lessonForm.title}
              onChange={(e) => setLessonForm({ ...lessonForm, title: e.target.value })}
              className={`w-full ${inputCls}`}
            />

            {previewLessonMd ? (
              <div className="min-h-[120px] p-3.5 rounded-lg bg-subtle border border-borderline">
                <MathMarkdown content={lessonForm.content_md || '*Chưa nhập nội dung bài học.*'} />
              </div>
            ) : (
              <textarea
                required
                minLength={5}
                rows={4}
                placeholder="Nhập nội dung Markdown kèm công thức $v_0$ hoặc $$L = \frac{v_0^2 \sin(2\alpha)}{g}$$..."
                value={lessonForm.content_md}
                onChange={(e) => setLessonForm({ ...lessonForm, content_md: e.target.value })}
                className={`w-full ${inputCls} font-mono`}
              />
            )}

            <div className="flex items-center gap-2">
              <button
                type="submit"
                className="bg-accent-solid hover:bg-accent-solidhover text-white text-[12.5px] font-semibold px-4 py-2 rounded-lg transition duration-150"
              >
                {editingLessonId ? 'Cập nhật Bài học' : 'Xuất bản Bài học'}
              </button>
              {editingLessonId && (
                <button
                  type="button"
                  onClick={() => {
                    setEditingLessonId(null);
                    setLessonForm({
                      topic_id: topics[0]?.topic_id || '',
                      title: '',
                      content_md: '',
                      duration_min: 25,
                      status: 'PUBLISHED',
                    });
                  }}
                  className="border border-borderline px-3 py-2 rounded-lg text-[12.5px] font-medium text-ink hover:bg-subtle"
                >
                  Hủy chỉnh sửa
                </button>
              )}
            </div>
          </form>
        </section>
      )}

      {/* Thanh bộ lọc kết hợp + Chuyển đổi chế độ Thẻ trực quan / Bảng chi tiết */}
      <div className="bg-surface rounded-lg border border-borderline p-3.5 mb-4 flex flex-wrap items-center justify-between gap-2.5">
        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Lọc khối lớp"
            value={gradeFilter}
            onChange={(e) => setGradeFilter(e.target.value)}
            className="border border-borderline rounded-lg px-2.5 py-1.5 text-[12.5px] bg-subtle text-ink"
          >
            <option value="">Tất cả khối (6–12)</option>
            {GRADE_LEVELS.map((g) => (
              <option key={g} value={g}>
                Khối lớp {g}
              </option>
            ))}
          </select>

          <select
            aria-label="Lọc độ khó"
            value={difficultyFilter}
            onChange={(e) => setDifficultyFilter(e.target.value)}
            className="border border-borderline rounded-lg px-2.5 py-1.5 text-[12.5px] bg-subtle text-ink"
          >
            <option value="">Mọi mức độ khó</option>
            <option value="EASY">Cơ bản</option>
            <option value="MEDIUM">Thông hiểu</option>
            <option value="HARD">Vận dụng cao</option>
          </select>

          <select
            aria-label="Trạng thái hoàn thành"
            value={completionFilter}
            onChange={(e) => setCompletionFilter(e.target.value)}
            className="border border-borderline rounded-lg px-2.5 py-1.5 text-[12.5px] bg-subtle text-ink"
          >
            <option value="">Mọi trạng thái học</option>
            <option value="incomplete">Chưa hoàn thành</option>
            <option value="completed">Đã hoàn thành</option>
          </select>
        </div>

        <div className="flex items-center gap-2 flex-1 sm:flex-initial">
          <div className="relative flex-1 sm:w-64">
            <Search
              size={15}
              strokeWidth={1.75}
              className="absolute left-2.5 top-1/2 -translate-y-1/2 text-ink-muted"
            />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Tìm tiêu đề, công thức, chủ đề..."
              className="w-full pl-8 pr-3 py-1.5 border border-borderline rounded-lg text-[13px] bg-subtle focus:bg-surface text-ink placeholder:text-ink-muted"
            />
          </div>

          <div
            role="group"
            aria-label="Chế độ hiển thị danh sách"
            className="inline-flex rounded-lg border border-borderline bg-subtle p-0.5 shrink-0"
          >
            <button
              type="button"
              onClick={() => setViewMode('grid')}
              title="Hiển thị dạng thẻ trực quan"
              aria-label="Hiển thị dạng thẻ"
              className={`p-1.5 rounded-md transition duration-150 ${
                viewMode === 'grid'
                  ? 'bg-primary-solid text-white'
                  : 'text-ink-secondary hover:text-ink'
              }`}
            >
              <LayoutGrid size={15} strokeWidth={1.75} />
            </button>
            <button
              type="button"
              onClick={() => setViewMode('table')}
              title="Hiển thị dạng bảng quản trị"
              aria-label="Hiển thị dạng bảng"
              className={`p-1.5 rounded-md transition duration-150 ${
                viewMode === 'table'
                  ? 'bg-primary-solid text-white'
                  : 'text-ink-secondary hover:text-ink'
              }`}
            >
              <List size={15} strokeWidth={1.75} />
            </button>
          </div>
        </div>
      </div>

      {/* Khu vực hiển thị Bài học (Grid Cards hoặc Table) */}
      {loading ? (
        viewMode === 'grid' ? (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {Array.from({ length: 6 }).map((_, idx) => (
              <CardSkeleton key={idx} lines={4} />
            ))}
          </div>
        ) : (
          <TableSkeleton rows={5} cols={6} />
        )
      ) : filteredLessons.length === 0 ? (
        <div className="bg-surface border border-borderline rounded-lg p-8 text-center space-y-2">
          <p className="font-heading text-[15px] font-semibold text-primary">
            Không có bài học nào khớp bộ lọc hiện tại
          </p>
          <p className="text-[13px] text-ink-secondary">
            Hãy đặt lại bộ lọc khối lớp / độ khó để xem đầy đủ kho học liệu S–T–E–M.
          </p>
          <button
            type="button"
            onClick={() => {
              handleSelectSubject('');
              setGradeFilter('');
              setDifficultyFilter('');
              setCompletionFilter('');
              setSearch('');
            }}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-primary-solid hover:bg-primary-solidhover text-white text-[12.5px] font-semibold"
          >
            Xóa toàn bộ bộ lọc
          </button>
        </div>
      ) : viewMode === 'grid' ? (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {filteredLessons.map((l) => {
            const subMeta = SUBJECT_META[l.subject_code] || SUBJECT_META.SCI;
            const diffMeta = DIFFICULTY_META[l.difficulty] || DIFFICULTY_META.MEDIUM;
            return (
              <article
                key={l.lesson_id}
                className="card-paper overflow-hidden flex flex-col justify-between hover:border-primary/60 transition duration-150"
              >
                <div className="blueprint-header px-4 py-2.5 border-b border-bordersubtle flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span
                      className={`px-2 py-0.5 rounded-full text-[11px] font-semibold border ${subMeta.badgeClass}`}
                    >
                      {l.subject_code}
                    </span>
                    <span className="px-2 py-0.5 rounded-full text-[11px] font-medium bg-surface border border-borderline text-ink-secondary">
                      Khối {l.grade_level}
                    </span>
                    <span
                      className={`px-2 py-0.5 rounded-full text-[11px] font-semibold border ${diffMeta.badgeClass}`}
                    >
                      {diffMeta.label}
                    </span>
                  </div>

                  {l.is_completed === 1 && (
                    <span
                      title="Đã hoàn thành"
                      className="inline-flex items-center gap-1 text-[11px] font-semibold text-success"
                    >
                      <CheckCircle2 size={14} strokeWidth={1.75} />
                      <span>Đã học</span>
                    </span>
                  )}
                </div>

                <div className="p-4 flex-1 flex flex-col justify-between space-y-3.5">
                  <div className="space-y-2">
                    <Link
                      to={`/lessons/${l.lesson_id}`}
                      className="block font-heading text-[15px] font-bold text-ink hover:text-primary leading-snug"
                    >
                      {l.title}
                    </Link>

                    <p className="text-[12.5px] text-ink-secondary line-clamp-2">
                      Chủ đề: <span className="font-medium text-ink">{l.topic_title}</span>
                      {l.learning_goal ? ` — ${l.learning_goal}` : ''}
                    </p>
                  </div>

                <div className="pt-3 border-t border-bordersubtle space-y-3">
                  <div className="flex items-center justify-between text-[12px] text-ink-muted tabular-nums">
                    <span className="inline-flex items-center gap-1">
                      <Clock size={13} strokeWidth={1.75} />
                      {l.duration_min} phút đọc
                    </span>
                    <div className="flex items-center gap-2.5">
                      {l.sim_id && (
                        <span className="inline-flex items-center gap-1 text-accent font-medium">
                          <FlaskConical size={13} strokeWidth={1.75} />
                          Canvas
                        </span>
                      )}
                      {l.quiz_count > 0 && (
                        <span className="inline-flex items-center gap-1 text-primary font-medium">
                          <ClipboardCheck size={13} strokeWidth={1.75} />
                          {l.quiz_count} đề
                        </span>
                      )}
                    </div>
                  </div>

                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2 flex-1">
                      <Link
                        to={`/lessons/${l.lesson_id}`}
                        className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg bg-primary-solid hover:bg-primary-solidhover text-white text-[12px] font-semibold transition duration-150"
                      >
                        <BookOpen size={13} strokeWidth={1.75} />
                        <span>Đọc lý thuyết</span>
                      </Link>
                      {l.sim_id && (
                        <Link
                          to={`/lessons/${l.lesson_id}/simulation`}
                          className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-subtle hover:bg-canvas border border-borderline text-accent text-[12px] font-semibold transition duration-150"
                        >
                          <FlaskConical size={13} strokeWidth={1.75} />
                          <span>Mô phỏng</span>
                        </Link>
                      )}
                    </div>

                    {canEdit && (
                      <div className="flex items-center gap-1">
                        <button
                          type="button"
                          onClick={() => {
                            setEditingLessonId(l.lesson_id);
                            setShowAuthoring(true);
                            setLessonForm({
                              topic_id: l.topic_id,
                              title: l.title,
                              content_md: l.content_md,
                              duration_min: l.duration_min,
                              status: l.status,
                            });
                          }}
                          aria-label={`Sửa bài học ${l.lesson_id}`}
                          className="p-1.5 rounded-lg border border-borderline text-primary hover:bg-subtle"
                        >
                          <Edit3 size={14} strokeWidth={1.75} />
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDeleteLesson(l.lesson_id)}
                          aria-label={`Xóa bài học ${l.lesson_id}`}
                          className="p-1.5 rounded-lg border border-red-300 dark:border-red-800 text-danger hover:bg-danger-soft"
                        >
                          <Trash2 size={14} strokeWidth={1.75} />
                        </button>
                      </div>
                    )}
                  </div>
                </div>
                </div>
              </article>
            );
          })}
        </div>
      ) : (
        <div className="bg-surface rounded-lg border border-borderline overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-[13.5px] text-left">
              <thead className="bg-subtle border-b border-borderline text-ink-secondary text-[11.5px] uppercase">
                <tr>
                  <th className="px-4 py-3">Phân môn</th>
                  <th className="px-4 py-3">Chuyên đề Bài học</th>
                  <th className="px-4 py-3">Chủ đề & Khối lớp</th>
                  <th className="px-4 py-3">Độ khó</th>
                  <th className="px-4 py-3">Học liệu đi kèm</th>
                  <th className="px-4 py-3 text-right">Mở bài / Thao tác</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-borderline">
                {filteredLessons.map((l) => {
                  const subMeta = SUBJECT_META[l.subject_code] || SUBJECT_META.SCI;
                  const diffMeta = DIFFICULTY_META[l.difficulty] || DIFFICULTY_META.MEDIUM;
                  return (
                    <tr
                      key={l.lesson_id}
                      className="hover:bg-subtle/60 transition duration-150"
                    >
                      <td className="px-4 py-3 whitespace-nowrap">
                        <span
                          className={`px-2 py-0.5 rounded-full text-[11px] font-semibold border ${subMeta.badgeClass}`}
                        >
                          {l.subject_code}
                        </span>
                      </td>

                      <td className="px-4 py-3">
                        <div className="flex items-center gap-2">
                          {l.is_completed === 1 && (
                            <CheckCircle2
                              size={15}
                              strokeWidth={1.75}
                              className="text-success shrink-0"
                              title="Đã đánh dấu hoàn thành"
                            />
                          )}
                          <Link
                            to={`/lessons/${l.lesson_id}`}
                            className="font-semibold text-ink hover:text-primary"
                          >
                            {l.title}
                          </Link>
                        </div>
                      </td>

                      <td className="px-4 py-3 text-[12.5px] text-ink-secondary">
                        {l.topic_title}{' '}
                        <span className="text-ink-muted whitespace-nowrap">
                          (Khối {l.grade_level})
                        </span>
                      </td>

                      <td className="px-4 py-3 whitespace-nowrap">
                        <span
                          className={`px-2 py-0.5 rounded-full text-[11px] font-semibold border ${diffMeta.badgeClass}`}
                        >
                          {diffMeta.label}
                        </span>
                      </td>

                      <td className="px-4 py-3 whitespace-nowrap text-[12px] text-ink-secondary">
                        <div className="flex items-center gap-2.5 tabular-nums">
                          <span className="inline-flex items-center gap-1">
                            <Clock size={13} strokeWidth={1.75} />
                            {l.duration_min}p
                          </span>
                          {l.sim_id && (
                            <Link
                              to={`/lessons/${l.lesson_id}/simulation`}
                              className="inline-flex items-center gap-1 text-accent font-medium hover:underline"
                            >
                              <FlaskConical size={13} strokeWidth={1.75} />
                              Canvas
                            </Link>
                          )}
                          {l.quiz_count > 0 && (
                            <span className="text-primary font-medium">{l.quiz_count} đề</span>
                          )}
                        </div>
                      </td>

                      <td className="px-4 py-3 whitespace-nowrap text-right">
                        <div className="inline-flex items-center gap-2">
                          <Link
                            to={`/lessons/${l.lesson_id}`}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-primary-solid hover:bg-primary-solidhover text-white text-[12px] font-semibold transition duration-150"
                          >
                            <BookOpen size={13} strokeWidth={1.75} />
                            <span>Đọc bài</span>
                          </Link>

                          {canEdit && (
                            <>
                              <button
                                type="button"
                                onClick={() => {
                                  setEditingLessonId(l.lesson_id);
                                  setShowAuthoring(true);
                                  setLessonForm({
                                    topic_id: l.topic_id,
                                    title: l.title,
                                    content_md: l.content_md,
                                    duration_min: l.duration_min,
                                    status: l.status,
                                  });
                                }}
                                aria-label={`Sửa bài học ${l.lesson_id}`}
                                className="p-1.5 rounded-lg border border-borderline text-primary hover:bg-subtle"
                              >
                                <Edit3 size={14} strokeWidth={1.75} />
                              </button>
                              <button
                                type="button"
                                onClick={() => handleDeleteLesson(l.lesson_id)}
                                aria-label={`Xóa bài học ${l.lesson_id}`}
                                className="p-1.5 rounded-lg border border-red-300 dark:border-red-800 text-danger hover:bg-danger-soft"
                              >
                                <Trash2 size={14} strokeWidth={1.75} />
                              </button>
                            </>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
      <StudyCompanionDrawer
        contextType="GENERAL"
        contextTitle="Kho học liệu 8 Môn học STEM"
      />
    </AppShell>
  );
}
