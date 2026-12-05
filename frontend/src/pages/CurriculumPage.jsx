import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  BookMarked,
  BookOpen,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  Edit3,
  Eye,
  FlaskConical,
  GraduationCap,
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
import { useTheme } from '../context/ThemeContext';
import api from '../services/api';
import {
  CURRICULUM_TRACK_META,
  DIFFICULTY_META,
  DISCIPLINE_META,
  GRADE_LEVELS,
  SUBJECT_META,
  TEXTBOOKS,
  getDisciplineColor,
  getStoredTextbook,
  setStoredTextbook,
} from '../constants/stemConstants';

const THCS_SUBJECT_CARDS = [
  { code: 'KHTN', label: 'Khoa học Tự nhiên (KHTN)', sub: 'Lý · Hóa · Sinh tích hợp', artCode: 'PHYSICS', color: '#0284C7' },
  { code: 'APPLIED_MATH', label: 'Toán học', sub: 'Đại số · Hình học · Đồ thị', artCode: 'APPLIED_MATH', color: '#BE123C' },
  { code: 'COMPUTER_SCIENCE', label: 'Tin học', sub: 'Thuật toán · Tư duy số', artCode: 'COMPUTER_SCIENCE', color: '#0F766E' },
  { code: 'ELECTRICAL_ENG', label: 'Công nghệ', sub: 'Kỹ thuật · Mạch điện', artCode: 'ELECTRICAL_ENG', color: '#D97706' },
];

export default function CurriculumPage() {
  const { user, openGradeModal } = useAuth();
  const { isDark } = useTheme();
  const { showToast } = useToast();
  const [searchParams, setSearchParams] = useSearchParams();
  const canEdit = Boolean(user && ['TEACHER', 'ADMIN'].includes(user.role));
  const isStudentWithGrade = Boolean(user && user.role === 'STUDENT' && user.grade_level);

  const [subjects, setSubjects] = useState([]);
  const [disciplines, setDisciplines] = useState([]);
  const [topics, setTopics] = useState([]);
  const [lessons, setLessons] = useState([]);
  const [loading, setLoading] = useState(true);
  const [viewMode, setViewMode] = useState(() => (canEdit ? 'table' : 'grid'));

  // Bộ lọc chuẩn Chương trình GDPT 2018 (Khối lớp, Cấp học, Bộ SGK, Học kỳ, Loại nội dung)
  const initialDiscipline = searchParams.get('discipline') || '';
  const initialSubject = searchParams.get('subject_id') || '';
  const [selectedSubject, setSelectedSubject] = useState(initialSubject);
  const [selectedDiscipline, setSelectedDiscipline] = useState(initialDiscipline);
  const [educationLevel, setEducationLevel] = useState(() => {
    if (initialDiscipline || initialSubject) return '';
    if (isStudentWithGrade) return Number(user.grade_level) <= 9 ? 'THCS' : 'THPT';
    return '';
  });
  const [gradeFilter, setGradeFilter] = useState(() => {
    if (initialDiscipline || initialSubject) return '';
    return isStudentWithGrade ? String(user.grade_level) : '';
  });
  const [semesterFilter, setSemesterFilter] = useState('');
  const [trackFilter, setTrackFilter] = useState('');
  const [textbook, setTextbook] = useState(() => user?.preferred_textbook || getStoredTextbook());
  const [completionFilter, setCompletionFilter] = useState('');
  const [search, setSearch] = useState('');
  const syncedGradeRef = React.useRef(user?.grade_level);

  // Tự động đồng bộ bộ lọc ngay khi học sinh đổi Khối lớp hoặc Bộ SGK từ Modal (không cần F5)
  useEffect(() => {
    if (user?.preferred_textbook) {
      setTextbook(user.preferred_textbook);
    }
  }, [user?.preferred_textbook]);

  useEffect(() => {
    if (!isStudentWithGrade) return;
    if (syncedGradeRef.current !== user.grade_level) {
      syncedGradeRef.current = user.grade_level;
      setGradeFilter(String(user.grade_level));
      setEducationLevel(Number(user.grade_level) <= 9 ? 'THCS' : 'THPT');
      setSelectedDiscipline('');
      setSelectedSubject('');
    }
  }, [isStudentWithGrade, user?.grade_level]);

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
    semester: 1,
    curriculum_track: 'CORE',
    periods_count: 2,
    yccd_code: '',
    yccd_text: '',
    tb_kntt: '',
    tb_ctst: '',
    tb_cd: '',
  });
  const [editingLessonId, setEditingLessonId] = useState(null);

  const effectiveEduLevel = useMemo(() => {
    if (gradeFilter) return Number(gradeFilter) <= 9 ? 'THCS' : 'THPT';
    return educationLevel || 'ALL';
  }, [gradeFilter, educationLevel]);

  const handleChangeTextbook = (code) => {
    setTextbook(code);
    setStoredTextbook(code);
  };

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
            ...(!gradeFilter && educationLevel && { education_level: educationLevel }),
            ...(semesterFilter && { semester: semesterFilter }),
            ...(trackFilter && { curriculum_track: trackFilter }),
            ...(textbook && { textbook }),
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
  }, [
    selectedSubject,
    selectedDiscipline,
    gradeFilter,
    educationLevel,
    semesterFilter,
    trackFilter,
    textbook,
    search,
    showToast,
  ]);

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

  const handleSelectEduLevel = (lvl) => {
    setEducationLevel(lvl);
    setGradeFilter('');
    setSelectedDiscipline('');
    setSelectedSubject('');
    setSearchParams({});
  };

  const handleSelectGrade = (g) => {
    const strG = g ? String(g) : '';
    setGradeFilter(strG);
    if (strG) {
      setEducationLevel(Number(strG) <= 9 ? 'THCS' : 'THPT');
    }
    setSelectedDiscipline('');
  };

  const handleSelectDiscipline = (code) => {
    const next = selectedDiscipline === code ? '' : code;
    setSelectedDiscipline(next);
    setSelectedSubject('');
    if (next) setSearchParams({ discipline: next });
    else setSearchParams({});
  };

  const resetAllFilters = () => {
    setEducationLevel('');
    setGradeFilter('');
    setSemesterFilter('');
    setTrackFilter('');
    setSelectedSubject('');
    setSelectedDiscipline('');
    setCompletionFilter('');
    setSearch('');
    setSearchParams({});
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
    const tbMap = {};
    if (lessonForm.tb_kntt.trim()) tbMap.KNTT = lessonForm.tb_kntt.trim();
    if (lessonForm.tb_ctst.trim()) tbMap.CTST = lessonForm.tb_ctst.trim();
    if (lessonForm.tb_cd.trim()) tbMap.CD = lessonForm.tb_cd.trim();

    const payload = {
      topic_id: Number(lessonForm.topic_id),
      title: lessonForm.title,
      content_md: lessonForm.content_md,
      duration_min: Number(lessonForm.duration_min),
      status: lessonForm.status,
      semester: Number(lessonForm.semester),
      curriculum_track: lessonForm.curriculum_track,
      periods_count: Number(lessonForm.periods_count || 2),
      yccd_code: lessonForm.yccd_code.trim() || null,
      yccd_text: lessonForm.yccd_text.trim() || null,
      textbook_map: Object.keys(tbMap).length > 0 ? tbMap : null,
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
        semester: 1,
        curriculum_track: 'CORE',
        periods_count: 2,
        yccd_code: '',
        yccd_text: '',
        tb_kntt: '',
        tb_ctst: '',
        tb_cd: '',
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

  const startEditLesson = (l) => {
    setEditingLessonId(l.lesson_id);
    setShowAuthoring(true);
    setLessonForm({
      topic_id: l.topic_id,
      title: l.title,
      content_md: l.content_md,
      duration_min: l.duration_min,
      status: l.status,
      semester: l.semester || 1,
      curriculum_track: l.curriculum_track || 'CORE',
      periods_count: l.periods_count || 2,
      yccd_code: l.yccd_code || '',
      yccd_text: l.yccd_text || '',
      tb_kntt: l.textbook_map?.KNTT || '',
      tb_ctst: l.textbook_map?.CTST || '',
      tb_cd: l.textbook_map?.CD || '',
    });
  };

  const inputCls =
    'border border-borderline rounded-[10px] px-2.5 py-2 text-[12.5px] bg-subtle focus:bg-surface text-ink placeholder:text-ink-muted';

  const activeTextbookObj = TEXTBOOKS.find((tb) => tb.code === textbook) || TEXTBOOKS[0];
  const isViewingOwnGrade = isStudentWithGrade && gradeFilter === String(user.grade_level);

  return (
    <AppShell
      title="Kho Học liệu Chuẩn Chương trình GDPT 2018"
      subtitle="Phân cấp THCS (KHTN 6–9) & THPT (Lý–Hóa–Sinh–Toán–Tin–Công nghệ 10–12), ánh xạ 3 bộ SGK và Yêu cầu cần đạt"
      actions={
        <div className="flex flex-wrap items-center gap-2">
          {isStudentWithGrade && (
            <>
              <button
                type="button"
                onClick={() => {
                  if (isViewingOwnGrade) {
                    resetAllFilters();
                  } else {
                    setGradeFilter(String(user.grade_level));
                    setEducationLevel(Number(user.grade_level) <= 9 ? 'THCS' : 'THPT');
                    setSelectedDiscipline('');
                    setSelectedSubject('');
                  }
                }}
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] border text-[12px] font-semibold transition duration-150 tabular-nums ${
                  isViewingOwnGrade
                    ? 'bg-primary-solid text-white border-primary-solid'
                    : 'bg-surface text-primary border-primary/40 hover:bg-primary-soft'
                }`}
              >
                <GraduationCap size={14.5} strokeWidth={1.75} />
                <span>
                  {isViewingOwnGrade
                    ? `Phù hợp Lớp ${user.grade_level} • Xem tất cả 6–12`
                    : `Phù hợp Lớp ${user.grade_level}`}
                </span>
              </button>
              <button
                type="button"
                onClick={openGradeModal}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-[10px] border border-borderline bg-surface hover:bg-subtle text-[12px] font-semibold text-ink-secondary hover:text-ink transition duration-150"
              >
                Đổi lớp
              </button>
            </>
          )}
          {canEdit && (
            <button
              type="button"
              onClick={() => setShowAuthoring((p) => !p)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[12px] font-semibold transition duration-150"
            >
              <Plus size={15} strokeWidth={1.75} />
              <span>{showAuthoring ? 'Thu gọn khung biên soạn' : 'Soạn Chủ đề / Bài học'}</span>
            </button>
          )}
        </div>
      }
    >
      {/* THANH ĐIỀU KHIỂN CHUẨN GDPT 2018 GỌN GÀNG (TỐI ĐA 2 HÀNG THOÁNG SẠCH) */}
      <section className="card-paper p-3.5 mb-4 space-y-3">
        {/* Hàng 1: Chọn Cấp học / Khối lớp + Bộ SGK ưa thích */}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-1.5">
            {[
              { code: '', label: 'Tất cả (6–12)' },
              { code: 'THCS', label: 'THCS (6–9 · KHTN)' },
              { code: 'THPT', label: 'THPT (10–12 · Phân môn)' },
            ].map((item) => {
              const active = !gradeFilter && educationLevel === item.code;
              return (
                <button
                  key={item.code || 'all'}
                  type="button"
                  onClick={() => handleSelectEduLevel(item.code)}
                  className={`px-3 py-1.5 rounded-[10px] border text-[12px] font-semibold transition duration-150 ease-out ${
                    active
                      ? 'bg-primary-solid text-white border-primary-solid'
                      : 'bg-surface text-ink-secondary border-borderline hover:bg-subtle hover:text-ink'
                  }`}
                >
                  {item.label}
                </button>
              );
            })}

            <div className="hidden sm:block h-5 w-[1px] bg-borderline mx-1" />

            <div className="flex flex-wrap items-center gap-1">
              {GRADE_LEVELS.map((g) => {
                const active = gradeFilter === String(g);
                return (
                  <button
                    key={g}
                    type="button"
                    onClick={() => handleSelectGrade(active ? '' : g)}
                    className={`w-8 h-8 rounded-lg border text-[12px] font-semibold tabular-nums transition duration-150 ${
                      active
                        ? 'bg-accent-solid text-white border-accent-solid'
                        : 'bg-subtle/60 text-ink-secondary border-borderline hover:bg-subtle hover:text-ink'
                    }`}
                    title={`Lọc riêng Khối ${g}`}
                  >
                    {g}
                  </button>
                );
              })}
            </div>
          </div>

          {/* Bộ chuyển 3 Bộ SGK GDPT 2018 (lưu vào localStorage) */}
          <div className="flex items-center gap-2">
            <span className="inline-flex items-center gap-1 text-[11.5px] font-semibold text-ink-secondary">
              <BookMarked size={14} strokeWidth={1.75} className="text-primary" />
              <span>Bộ SGK:</span>
            </span>
            <div
              role="group"
              aria-label="Chọn bộ sách giáo khoa"
              className="inline-flex p-0.5 rounded-[10px] bg-subtle border border-borderline"
            >
              {TEXTBOOKS.map((tb) => {
                const active = textbook === tb.code;
                return (
                  <button
                    key={tb.code}
                    type="button"
                    onClick={() => handleChangeTextbook(tb.code)}
                    title={tb.name}
                    className={`px-2.5 py-1 rounded-lg text-[11.5px] font-semibold transition duration-150 ease-out ${
                      active
                        ? 'bg-surface text-primary shadow-sm'
                        : 'text-ink-secondary hover:text-ink'
                    }`}
                  >
                    {tb.shortLabel}
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        {/* Hàng 2: Học kỳ + Loại chương trình + Trạng thái + Tìm kiếm + Grid/Table */}
        <div className="flex flex-wrap items-center justify-between gap-2.5 pt-2.5 border-t border-bordersubtle">
          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Lọc theo học kỳ"
              value={semesterFilter}
              onChange={(e) => setSemesterFilter(e.target.value)}
              className="border border-borderline rounded-[10px] px-2.5 py-1.5 text-[12.5px] bg-subtle text-ink"
            >
              <option value="">Cả năm (HK I &amp; II)</option>
              <option value="1">Học kỳ I</option>
              <option value="2">Học kỳ II</option>
            </select>

            <select
              aria-label="Lọc loại chương trình"
              value={trackFilter}
              onChange={(e) => setTrackFilter(e.target.value)}
              className="border border-borderline rounded-[10px] px-2.5 py-1.5 text-[12.5px] bg-subtle text-ink"
            >
              <option value="">Mọi loại nội dung</option>
              <option value="CORE">Chính khóa SGK</option>
              <option value="ELECTIVE_TOPIC">Chuyên đề học tập</option>
              <option value="STEM_CLUB">CLB STEM (CV 3089)</option>
            </select>

            <select
              aria-label="Trạng thái hoàn thành"
              value={completionFilter}
              onChange={(e) => setCompletionFilter(e.target.value)}
              className="border border-borderline rounded-[10px] px-2.5 py-1.5 text-[12.5px] bg-subtle text-ink"
            >
              <option value="">Mọi tiến độ học</option>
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
                placeholder="Tìm tên bài, YCCĐ, bài SGK..."
                className="w-full pl-8 pr-3 py-1.5 border border-borderline rounded-[10px] text-[13px] bg-subtle focus:bg-surface text-ink placeholder:text-ink-muted"
              />
            </div>

            <div
              role="group"
              aria-label="Chế độ hiển thị danh sách"
              className="inline-flex rounded-[10px] border border-borderline bg-subtle p-0.5 shrink-0"
            >
              <button
                type="button"
                onClick={() => setViewMode('grid')}
                title="Hiển thị dạng thẻ"
                aria-label="Hiển thị dạng thẻ"
                className={`p-1.5 rounded-lg transition duration-150 ${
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
                title="Hiển thị dạng bảng"
                aria-label="Hiển thị dạng bảng"
                className={`p-1.5 rounded-lg transition duration-150 ${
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
      </section>

      {/* DẢI MÔN HỌC THÍCH ỨNG THEO CẤP: THCS GOM KHTN | THPT TÁCH MÔN CHUYÊN SÂU */}
      {effectiveEduLevel === 'THCS' ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5 mb-5">
          {THCS_SUBJECT_CARDS.map((card) => {
            const active = selectedDiscipline === card.code;
            const accentColor = getDisciplineColor(card.artCode, isDark, card.color);
            const meta = DISCIPLINE_META[card.artCode] || {};
            return (
              <button
                key={card.code}
                type="button"
                aria-pressed={active}
                onClick={() => handleSelectDiscipline(card.code)}
                style={{ '--card-accent': accentColor }}
                className={`card-tactile card-interactive subject-tile p-3 text-left flex items-center gap-2.5 ${
                  active ? 'border-primary border-b-primary bg-primary-soft/50 text-primary' : 'text-ink'
                }`}
              >
                <span
                  className={`w-9 h-9 rounded-[10px] border-2 ${meta.iconBadgeClass || 'bg-subtle border-borderline'} flex items-center justify-center shrink-0`}
                >
                  <DisciplineArt code={card.artCode} color={accentColor} size={22} />
                </span>
                <div className="min-w-0">
                  <p className="text-[12.5px] font-bold truncate">{card.label}</p>
                  <p className="text-[11px] text-ink-muted truncate">{card.sub}</p>
                </div>
              </button>
            );
          })}
        </div>
      ) : (
        disciplines.length > 0 && (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5 mb-5">
            {disciplines.map((d) => {
              const active = selectedDiscipline === d.code;
              const meta = DISCIPLINE_META[d.code] || {};
              const accentColor = getDisciplineColor(d.code, isDark, d.accent_color);
              return (
                <button
                  type="button"
                  key={d.code}
                  aria-pressed={active}
                  onClick={() => handleSelectDiscipline(d.code)}
                  style={{ '--card-accent': accentColor }}
                  className={`card-tactile card-interactive subject-tile p-3 text-left flex items-center gap-2.5 ${
                    active ? 'border-primary border-b-primary bg-primary-soft/50 text-primary' : 'text-ink'
                  }`}
                >
                  <span
                    className={`w-9 h-9 rounded-[10px] border-2 ${meta.iconBadgeClass || meta.softBg || 'bg-subtle border-borderline'} flex items-center justify-center shrink-0`}
                  >
                    <DisciplineArt code={d.code} color={accentColor} size={20} />
                  </span>
                  <div className="min-w-0">
                    <p className="font-heading text-[13px] font-bold truncate">
                      {meta.shortName || d.name}
                    </p>
                    <p className="text-[11px] font-mono text-ink-muted tabular-nums">
                      {d.lesson_count} bài
                    </p>
                  </div>
                </button>
              );
            })}
          </div>
        )
      )}

      {/* Khu vực biên soạn Chủ đề & Bài học (Giáo viên / Admin) */}
      {canEdit && (showAuthoring || editingLessonId) && (
        <section className="grid grid-cols-1 xl:grid-cols-12 gap-5 mb-6">
          <form
            onSubmit={handleCreateTopic}
            className="xl:col-span-5 bg-surface rounded-[10px] border border-borderline p-4 space-y-3"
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
                <option value="MEDIUM">Hiểu / Vận dụng</option>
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
              className="bg-primary-solid hover:bg-primary-solidhover text-white text-[12.5px] font-semibold px-4 py-2 rounded-[10px] transition duration-150"
            >
              Lưu Chủ đề
            </button>
          </form>

          <form
            onSubmit={handleSaveLesson}
            className="xl:col-span-7 bg-surface rounded-[10px] border border-borderline p-4 space-y-3"
          >
            <div className="flex items-center justify-between">
              <h2 className="font-heading text-[14.5px] font-bold text-accent">
                {editingLessonId
                  ? `Chỉnh sửa Bài học #${editingLessonId}`
                  : 'Biên soạn Bài học Chuẩn GDPT 2018 (Markdown & KaTeX)'}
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

            <div className="grid grid-cols-1 sm:grid-cols-4 gap-2">
              <select
                required
                aria-label="Chủ đề bài học"
                value={lessonForm.topic_id}
                onChange={(e) => setLessonForm({ ...lessonForm, topic_id: e.target.value })}
                className={`sm:col-span-2 ${inputCls}`}
              >
                {topics.map((t) => (
                  <option key={t.topic_id} value={t.topic_id}>
                    [Khối {t.grade_level}] {t.title}
                  </option>
                ))}
              </select>
              <select
                aria-label="Học kỳ"
                value={lessonForm.semester}
                onChange={(e) => setLessonForm({ ...lessonForm, semester: e.target.value })}
                className={inputCls}
              >
                <option value={1}>Học kỳ I</option>
                <option value={2}>Học kỳ II</option>
              </select>
              <select
                aria-label="Loại chương trình"
                value={lessonForm.curriculum_track}
                onChange={(e) => setLessonForm({ ...lessonForm, curriculum_track: e.target.value })}
                className={inputCls}
              >
                <option value="CORE">Chính khóa</option>
                <option value="ELECTIVE_TOPIC">Chuyên đề học tập</option>
                <option value="STEM_CLUB">CLB STEM 3089</option>
              </select>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-4 gap-2">
              <input
                required
                minLength={3}
                placeholder="Tiêu đề bài học..."
                value={lessonForm.title}
                onChange={(e) => setLessonForm({ ...lessonForm, title: e.target.value })}
                className={`sm:col-span-2 ${inputCls}`}
              />
              <input
                placeholder="Mã YCCĐ (VD: VL10.CĐ2.06)"
                value={lessonForm.yccd_code}
                onChange={(e) => setLessonForm({ ...lessonForm, yccd_code: e.target.value })}
                className={`font-mono ${inputCls}`}
              />
              <input
                type="number"
                min={1}
                max={10}
                value={lessonForm.periods_count}
                onChange={(e) => setLessonForm({ ...lessonForm, periods_count: e.target.value })}
                className={`tabular-nums ${inputCls}`}
                placeholder="Số tiết"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              <input
                placeholder="SGK Kết nối tri thức (KNTT)..."
                value={lessonForm.tb_kntt}
                onChange={(e) => setLessonForm({ ...lessonForm, tb_kntt: e.target.value })}
                className={inputCls}
              />
              <input
                placeholder="SGK Chân trời sáng tạo (CTST)..."
                value={lessonForm.tb_ctst}
                onChange={(e) => setLessonForm({ ...lessonForm, tb_ctst: e.target.value })}
                className={inputCls}
              />
              <input
                placeholder="SGK Cánh diều (CD)..."
                value={lessonForm.tb_cd}
                onChange={(e) => setLessonForm({ ...lessonForm, tb_cd: e.target.value })}
                className={inputCls}
              />
            </div>

            <input
              placeholder="Nội dung Yêu cầu cần đạt (YCCĐ theo Chương trình GDPT 2018)..."
              value={lessonForm.yccd_text}
              onChange={(e) => setLessonForm({ ...lessonForm, yccd_text: e.target.value })}
              className={`w-full ${inputCls}`}
            />

            {previewLessonMd ? (
              <div className="min-h-[110px] p-3.5 rounded-[10px] bg-subtle border border-borderline">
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
                className="bg-accent-solid hover:bg-accent-solidhover text-white text-[12.5px] font-semibold px-4 py-2 rounded-[10px] transition duration-150"
              >
                {editingLessonId ? 'Cập nhật Bài học' : 'Xuất bản Bài học'}
              </button>
              {editingLessonId && (
                <button
                  type="button"
                  onClick={() => setEditingLessonId(null)}
                  className="border border-borderline px-3 py-2 rounded-[10px] text-[12.5px] font-medium text-ink hover:bg-subtle"
                >
                  Hủy chỉnh sửa
                </button>
              )}
            </div>
          </form>
        </section>
      )}

      {/* Tóm tắt trạng thái lọc hiện hành */}
      <div className="flex flex-wrap items-center justify-between gap-2 mb-3 text-[12px] text-ink-secondary">
        <p className="tabular-nums">
          Hiển thị <b className="text-ink">{filteredLessons.length}</b> bài học • Đang đối chiếu bộ SGK:{' '}
          <b className="text-primary">{activeTextbookObj.name}</b>
        </p>
        {(gradeFilter || educationLevel || semesterFilter || trackFilter || selectedDiscipline || search) && (
          <button
            type="button"
            onClick={resetAllFilters}
            className="text-primary font-semibold hover:underline"
          >
            Xem toàn bộ khối 6–12
          </button>
        )}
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
        <div className="bg-surface border border-borderline rounded-[10px] p-8 text-center space-y-2.5">
          <p className="font-heading text-[15px] font-semibold text-primary">
            Không có bài học nào khớp bộ lọc GDPT 2018 hiện tại
          </p>
          <p className="text-[13px] text-ink-secondary">
            Hãy chuyển sang toàn bộ khối 6–12 hoặc đổi học kỳ để khám phá đủ kho bài học 5E &amp; 20 phòng Lab.
          </p>
          <button
            type="button"
            onClick={resetAllFilters}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[12.5px] font-semibold"
          >
            Xem toàn bộ khối 6–12
          </button>
        </div>
      ) : viewMode === 'grid' ? (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {filteredLessons.map((l) => {
            const subMeta = SUBJECT_META[l.subject_code] || SUBJECT_META.SCI;
            const trackMeta = CURRICULUM_TRACK_META[l.curriculum_track] || CURRICULUM_TRACK_META.CORE;
            const textbookLabel =
              l.textbook_map?.[textbook] ||
              l.selected_textbook_ref ||
              (l.curriculum_track === 'STEM_CLUB' ? 'Tài liệu Chủ đề STEM (CV 3089)' : '');
            const subjectBadgeLabel = l.is_khtn
              ? 'KHTN'
              : DISCIPLINE_META[l.discipline_code]?.shortName || l.subject_code;

            return (
              <article
                key={l.lesson_id}
                className="card-paper overflow-hidden flex flex-col justify-between hover:border-primary/60 transition duration-150"
              >
                <div className="blueprint-header px-4 py-2.5 border-b border-bordersubtle flex flex-wrap items-center justify-between gap-1.5">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span
                      className={`px-2 py-0.5 rounded-full text-[11px] font-semibold border ${subMeta.badgeClass}`}
                    >
                      {subjectBadgeLabel}
                    </span>
                    <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-surface border border-borderline text-ink tabular-nums">
                      Khối {l.grade_level} · HK {l.semester === 2 ? 'II' : 'I'}
                    </span>
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10.5px] font-semibold border ${trackMeta.badgeClass}`}
                    >
                      {trackMeta.label}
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

                <div className="p-4 flex-1 flex flex-col justify-between space-y-3">
                  <div className="space-y-2">
                    {l.khtn_strand && (
                      <p className="text-[11px] font-semibold text-primary">
                        Phân mạch KHTN: {l.khtn_strand}
                      </p>
                    )}
                    <Link
                      to={`/lessons/${l.lesson_id}`}
                      className="block font-heading text-[15px] font-bold text-ink hover:text-primary leading-snug"
                    >
                      {l.title}
                    </Link>

                    {textbookLabel && (
                      <p className="text-[12px] text-ink-secondary bg-subtle/70 border border-bordersubtle rounded-lg px-2.5 py-1.5">
                        <span className="font-semibold text-primary">{activeTextbookObj.shortLabel}: </span>
                        <span>{textbookLabel}</span>
                      </p>
                    )}

                    {l.yccd_text ? (
                      <p className="text-[12px] text-ink-secondary line-clamp-2">
                        <span className="font-mono font-semibold text-ink">{l.yccd_code || 'YCCĐ'}: </span>
                        {l.yccd_text}
                      </p>
                    ) : (
                      <p className="text-[12.5px] text-ink-secondary line-clamp-2">
                        {l.learning_goal || l.topic_title}
                      </p>
                    )}
                  </div>

                  <div className="pt-3 border-t border-bordersubtle space-y-2.5">
                    <div className="flex items-center justify-between text-[12px] text-ink-muted tabular-nums">
                      <span className="inline-flex items-center gap-1">
                        <Clock size={13} strokeWidth={1.75} />
                        {l.periods_count || 2} tiết · {l.duration_min}p
                      </span>
                      <div className="flex items-center gap-2.5">
                        {l.sim_id && (
                          <span className="inline-flex items-center gap-1 text-accent font-medium">
                            <FlaskConical size={13} strokeWidth={1.75} />
                            Lab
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
                          className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[12px] font-semibold transition duration-150"
                        >
                          <BookOpen size={13} strokeWidth={1.75} />
                          <span>Học bài 5E</span>
                        </Link>
                        {l.sim_id && (
                          <Link
                            to={`/simulations/${l.sim_id}`}
                            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-[10px] bg-subtle hover:bg-canvas border border-borderline text-accent text-[12px] font-semibold transition duration-150"
                          >
                            <FlaskConical size={13} strokeWidth={1.75} />
                            <span>Phòng Lab</span>
                          </Link>
                        )}
                      </div>

                      {canEdit && (
                        <div className="flex items-center gap-1">
                          <button
                            type="button"
                            onClick={() => startEditLesson(l)}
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
        <div className="bg-surface rounded-[10px] border border-borderline overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-[13px] text-left">
              <thead className="bg-subtle border-b border-borderline text-ink-secondary text-[11.5px] uppercase">
                <tr>
                  <th className="px-4 py-3">Môn / Khối</th>
                  <th className="px-4 py-3">Bài học &amp; Ánh xạ {activeTextbookObj.shortLabel}</th>
                  <th className="px-4 py-3">Loại CT / HK</th>
                  <th className="px-4 py-3">Mức độ</th>
                  <th className="px-4 py-3">Học liệu đi kèm</th>
                  <th className="px-4 py-3 text-right">Thao tác</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-borderline">
                {filteredLessons.map((l) => {
                  const subMeta = SUBJECT_META[l.subject_code] || SUBJECT_META.SCI;
                  const diffMeta = DIFFICULTY_META[l.difficulty] || DIFFICULTY_META.MEDIUM;
                  const trackMeta = CURRICULUM_TRACK_META[l.curriculum_track] || CURRICULUM_TRACK_META.CORE;
                  const tbRef =
                    l.textbook_map?.[textbook] ||
                    l.selected_textbook_ref ||
                    (l.curriculum_track === 'STEM_CLUB' ? 'Tài liệu Chủ đề STEM (CV 3089)' : '');

                  return (
                    <tr key={l.lesson_id} className="hover:bg-subtle/60 transition duration-150">
                      <td className="px-4 py-3 whitespace-nowrap">
                        <div className="flex flex-col gap-1">
                          <span
                            className={`inline-block w-fit px-2 py-0.5 rounded-full text-[11px] font-semibold border ${subMeta.badgeClass}`}
                          >
                            {l.is_khtn ? 'KHTN' : DISCIPLINE_META[l.discipline_code]?.shortName || l.subject_code}
                          </span>
                          <span className="text-[11.5px] text-ink-muted tabular-nums">
                            Khối {l.grade_level} ({l.education_level})
                          </span>
                        </div>
                      </td>

                      <td className="px-4 py-3">
                        <div className="space-y-0.5">
                          <Link
                            to={`/lessons/${l.lesson_id}`}
                            className="font-semibold text-ink hover:text-primary"
                          >
                            {l.title}
                          </Link>
                          {tbRef && (
                            <p className="text-[11.5px] text-ink-secondary">{tbRef}</p>
                          )}
                        </div>
                      </td>

                      <td className="px-4 py-3 whitespace-nowrap">
                        <div className="flex flex-col gap-1">
                          <span
                            className={`inline-block w-fit px-2 py-0.5 rounded-full text-[10.5px] font-semibold border ${trackMeta.badgeClass}`}
                          >
                            {trackMeta.label}
                          </span>
                          <span className="text-[11.5px] text-ink-muted">
                            Học kỳ {l.semester === 2 ? 'II' : 'I'} · {l.periods_count || 2} tiết
                          </span>
                        </div>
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
                          {l.sim_id && (
                            <Link
                              to={`/simulations/${l.sim_id}`}
                              className="inline-flex items-center gap-1 text-accent font-medium hover:underline"
                            >
                              <FlaskConical size={13} strokeWidth={1.75} />
                              Lab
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
                                onClick={() => startEditLesson(l)}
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
        contextTitle="Kho học liệu Chuẩn GDPT 2018"
      />
    </AppShell>
  );
}
