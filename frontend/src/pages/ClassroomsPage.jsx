import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  Check,
  ClipboardList,
  Copy,
  KeyRound,
  MessageSquare,
  Plus,
  RefreshCw,
  Users,
} from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import { CardSkeleton } from '../components/UI/Skeleton';
import { useToast } from '../components/UI/Toast';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';

export default function ClassroomsPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const isTeacherOrAdmin = Boolean(user && ['TEACHER', 'ADMIN'].includes(user.role));

  const [classrooms, setClassrooms] = useState([]);
  const [disciplines, setDisciplines] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Form tham gia lớp (Học sinh)
  const [joinCode, setJoinCode] = useState('');
  const [joining, setJoining] = useState(false);

  // Form tạo lớp mới (Giáo viên / Quản trị)
  const [showCreate, setShowCreate] = useState(false);
  const [creating, setCreating] = useState(false);
  const [createForm, setCreateForm] = useState({
    name: '',
    grade_level: 10,
    discipline_id: '',
    academic_year: '2026-2027',
    description: '',
  });
  const [copiedCode, setCopiedCode] = useState('');

  const loadData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [clsRes, discRes] = await Promise.all([
        api.get('/classrooms'),
        api.get('/disciplines').catch(() => ({ data: [] })),
      ]);
      setClassrooms(Array.isArray(clsRes.data) ? clsRes.data : []);
      setDisciplines(Array.isArray(discRes.data) ? discRes.data : []);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không tải được danh sách lớp học STEM.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleJoinClass = async (e) => {
    e.preventDefault();
    const clean = joinCode.trim().toUpperCase();
    if (!clean) return;
    setJoining(true);
    try {
      const res = await api.post('/classrooms/join', { join_code: clean });
      showToast(`Đã tham gia lớp "${res.data.name}" thành công!`, 'success');
      setJoinCode('');
      await loadData();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Mã lớp không hợp lệ hoặc bạn đã tham gia lớp này.', 'error');
    } finally {
      setJoining(false);
    }
  };

  const handleCreateClass = async (e) => {
    e.preventDefault();
    if (!createForm.name.trim()) return;
    setCreating(true);
    try {
      const payload = {
        name: createForm.name.trim(),
        grade_level: Number(createForm.grade_level),
        discipline_id: createForm.discipline_id ? Number(createForm.discipline_id) : null,
        academic_year: createForm.academic_year.trim() || '2026-2027',
        description: createForm.description.trim() || null,
      };
      const res = await api.post('/classrooms', payload);
      showToast(`Đã tạo lớp "${res.data.name}" với mã tham gia ${res.data.join_code}!`, 'success');
      setCreateForm({
        name: '',
        grade_level: 10,
        discipline_id: '',
        academic_year: '2026-2027',
        description: '',
      });
      setShowCreate(false);
      await loadData();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không tạo được lớp học mới.', 'error');
    } finally {
      setCreating(false);
    }
  };

  const copyJoinCode = (code) => {
    if (!navigator.clipboard) return;
    navigator.clipboard.writeText(code).then(() => {
      setCopiedCode(code);
      showToast(`Đã sao chép mã lớp ${code}`, 'info');
      window.setTimeout(() => setCopiedCode(''), 1800);
    });
  };

  return (
    <AppShell
      title="Lớp học STEM Thực tế"
      actions={
        isTeacherOrAdmin ? (
          <button
            type="button"
            onClick={() => setShowCreate((prev) => !prev)}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[12.5px] font-semibold transition duration-150"
          >
            <Plus size={15} strokeWidth={2} />
            <span>{showCreate ? 'Đóng biểu mẫu' : 'Tạo lớp học mới'}</span>
          </button>
        ) : null
      }
    >
      <div className="space-y-6">
        {/* Khối hành động đầu trang: Nhập mã lớp cho Học sinh hoặc Tạo lớp cho Giáo viên */}
        {!isTeacherOrAdmin && (
          <section className="card-paper p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="flex items-center gap-2 text-primary font-heading text-[15px] font-bold">
                <KeyRound size={17} strokeWidth={1.75} />
                <span>Tham gia lớp học bằng Mã lớp từ Giáo viên</span>
              </div>
              <p className="text-[13px] text-ink-secondary">
                Nhập mã do giáo viên cung cấp (ví dụ lớp mẫu <code className="font-mono font-bold px-1.5 py-0.5 rounded bg-subtle border border-borderline text-ink">NCT-10A1</code>) để nhận bài tập có hạn nộp và trao đổi công thức KaTeX.
              </p>
            </div>

            <form onSubmit={handleJoinClass} className="flex items-center gap-2 w-full lg:w-auto">
              <input
                type="text"
                value={joinCode}
                onChange={(e) => setJoinCode(e.target.value.toUpperCase())}
                placeholder="Nhập mã lớp (VD: NCT-10A1)"
                maxLength={24}
                aria-label="Mã tham gia lớp học"
                className="flex-1 lg:w-60 px-3.5 py-2 rounded-[10px] border border-borderline font-mono text-[13px] uppercase tracking-wider"
              />
              <button
                type="submit"
                disabled={joining || !joinCode.trim()}
                className="px-4 py-2 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover disabled:opacity-50 text-white text-[13px] font-semibold transition duration-150 shrink-0"
              >
                {joining ? 'Đang xử lý...' : 'Tham gia'}
              </button>
            </form>
          </section>
        )}

        {isTeacherOrAdmin && showCreate && (
          <section className="card-paper p-5 space-y-4">
            <h2 className="font-heading text-[16px] font-bold text-ink">
              Khởi tạo Lớp học STEM mới (tự sinh mã tham gia duy nhất)
            </h2>
            <form onSubmit={handleCreateClass} className="grid grid-cols-1 md:grid-cols-12 gap-4">
              <div className="md:col-span-5 space-y-1">
                <label htmlFor="cls-name" className="block text-[12px] font-semibold text-ink">
                  Tên lớp học *
                </label>
                <input
                  id="cls-name"
                  type="text"
                  required
                  minLength={3}
                  maxLength={120}
                  value={createForm.name}
                  onChange={(e) => setCreateForm((p) => ({ ...p, name: e.target.value }))}
                  placeholder="VD: 11A2 — Câu lạc bộ Vật lý & Robotics"
                  className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[13px]"
                />
              </div>

              <div className="md:col-span-2 space-y-1">
                <label htmlFor="cls-grade" className="block text-[12px] font-semibold text-ink">
                  Khối lớp
                </label>
                <select
                  id="cls-grade"
                  value={createForm.grade_level}
                  onChange={(e) => setCreateForm((p) => ({ ...p, grade_level: Number(e.target.value) }))}
                  className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[13px]"
                >
                  {[6, 7, 8, 9, 10, 11, 12].map((g) => (
                    <option key={g} value={g}>
                      Khối {g}
                    </option>
                  ))}
                </select>
              </div>

              <div className="md:col-span-3 space-y-1">
                <label htmlFor="cls-disc" className="block text-[12px] font-semibold text-ink">
                  Môn học trọng tâm
                </label>
                <select
                  id="cls-disc"
                  value={createForm.discipline_id}
                  onChange={(e) => setCreateForm((p) => ({ ...p, discipline_id: e.target.value }))}
                  className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[13px]"
                >
                  <option value="">STEM Liên môn</option>
                  {disciplines.map((d) => (
                    <option key={d.discipline_id} value={d.discipline_id}>
                      {d.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="md:col-span-2 space-y-1">
                <label htmlFor="cls-year" className="block text-[12px] font-semibold text-ink">
                  Năm học
                </label>
                <input
                  id="cls-year"
                  type="text"
                  value={createForm.academic_year}
                  onChange={(e) => setCreateForm((p) => ({ ...p, academic_year: e.target.value }))}
                  className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[13px]"
                />
              </div>

              <div className="md:col-span-9 space-y-1">
                <label htmlFor="cls-desc" className="block text-[12px] font-semibold text-ink">
                  Mô tả mục tiêu học kỳ
                </label>
                <input
                  id="cls-desc"
                  type="text"
                  maxLength={400}
                  value={createForm.description}
                  onChange={(e) => setCreateForm((p) => ({ ...p, description: e.target.value }))}
                  placeholder="Mục tiêu thực hành thí nghiệm ảo và ôn luyện chuyên đề..."
                  className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[13px]"
                />
              </div>

              <div className="md:col-span-3 flex items-end justify-end">
                <button
                  type="submit"
                  disabled={creating}
                  className="w-full px-4 py-2 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover disabled:opacity-50 text-white text-[13px] font-semibold"
                >
                  {creating ? 'Đang tạo...' : 'Xác nhận tạo lớp'}
                </button>
              </div>
            </form>
          </section>
        )}

        {error && (
          <div className="p-4 rounded-[10px] bg-danger-soft border border-red-300 dark:border-red-800 flex items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-[13px] font-medium text-danger">
              <AlertCircle size={17} strokeWidth={1.75} />
              <span>{error}</span>
            </div>
            <button
              type="button"
              onClick={loadData}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-surface border border-borderline text-[12px] font-semibold text-ink"
            >
              <RefreshCw size={14} /> Thử lại
            </button>
          </div>
        )}

        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
            {Array.from({ length: 3 }).map((_, idx) => (
              <CardSkeleton key={idx} lines={4} />
            ))}
          </div>
        ) : classrooms.length === 0 ? (
          <div className="card-paper p-10 text-center space-y-2.5">
            <Users size={30} strokeWidth={1.5} className="mx-auto text-ink-muted" />
            <p className="font-heading text-[16px] font-bold text-ink">
              {isTeacherOrAdmin ? 'Bạn chưa tạo lớp học STEM nào' : 'Bạn chưa tham gia lớp học nào'}
            </p>
            <p className="text-[13px] text-ink-secondary max-w-md mx-auto">
              {isTeacherOrAdmin
                ? 'Nhấn "Tạo lớp học mới" ở góc trên để sinh mã lớp, giao nhiệm vụ có hạn nộp và hỗ trợ học sinh hỏi đáp KaTeX.'
                : 'Nhập mã lớp do giáo viên cung cấp ở khung phía trên để bắt đầu làm nhiệm vụ lớp và hỏi đáp học thuật.'}
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
            {classrooms.map((cls) => (
              <article
                key={cls.class_id}
                className="card-paper overflow-hidden flex flex-col justify-between hover:border-primary/60 transition duration-150"
              >
                <div>
                  {/* Dải đầu thẻ Blueprint kỹ thuật thanh lịch */}
                  <div className="blueprint-header px-5 py-3.5 border-b border-borderline flex items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-2 text-[12px] font-semibold text-ink-secondary">
                      <span
                        className="w-2.5 h-2.5 rounded-full shrink-0"
                        style={{ backgroundColor: cls.discipline_color || '#1D4ED8' }}
                      />
                      <span>{cls.discipline_name}</span>
                      <span className="text-ink-muted">• Khối {cls.grade_level}</span>
                    </span>

                    <button
                      type="button"
                      onClick={() => copyJoinCode(cls.join_code)}
                      title="Sao chép mã lớp"
                      className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-surface border border-borderline font-mono text-[11.5px] font-bold text-primary hover:border-primary"
                    >
                      <span>{cls.join_code}</span>
                      {copiedCode === cls.join_code ? <Check size={12} /> : <Copy size={12} />}
                    </button>
                  </div>

                  <div className="p-5 space-y-2.5">
                    <Link
                      to={`/classrooms/${cls.class_id}`}
                      className="block font-heading text-[16px] font-bold text-ink hover:text-primary leading-snug"
                    >
                      {cls.name}
                    </Link>
                    <p className="text-[12.5px] text-ink-secondary line-clamp-2">
                      {cls.description || `Lớp học STEM năm học ${cls.academic_year}.`}
                    </p>
                    <p className="text-[12px] text-ink-muted">
                      Phụ trách: <b className="text-ink">{cls.teacher_name}</b> • {cls.academic_year}
                    </p>
                  </div>
                </div>

                <div className="px-5 py-3.5 border-t border-bordersubtle bg-subtle/30 flex items-center justify-between gap-2">
                  <div className="flex items-center gap-3 text-[12px] text-ink-secondary tabular-nums">
                    <span className="inline-flex items-center gap-1" title="Thành viên">
                      <Users size={13.5} strokeWidth={1.75} />
                      {cls.member_count ?? 0}
                    </span>
                    <span className="inline-flex items-center gap-1" title="Nhiệm vụ">
                      <ClipboardList size={13.5} strokeWidth={1.75} />
                      {cls.assignment_count ?? 0}
                    </span>
                    <span className="inline-flex items-center gap-1" title="Chủ đề Hỏi–Đáp">
                      <MessageSquare size={13.5} strokeWidth={1.75} />
                      {cls.discussion_count ?? 0}
                    </span>
                  </div>

                  <Link
                    to={`/classrooms/${cls.class_id}`}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[12.5px] font-semibold transition duration-150"
                  >
                    <span>Vào lớp</span>
                    <ArrowRight size={14} strokeWidth={1.75} />
                  </Link>
                </div>
              </article>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
