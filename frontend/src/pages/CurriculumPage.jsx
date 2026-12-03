import React, { useEffect, useState } from 'react';
import AppShell from '../components/Layout/AppShell';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';

export default function CurriculumPage() {
  const { user } = useAuth();
  const canEdit = user && ['TEACHER', 'ADMIN'].includes(user.role);

  const [subjects, setSubjects] = useState([]);
  const [topics, setTopics] = useState([]);
  const [lessons, setLessons] = useState([]);
  const [selectedSubject, setSelectedSubject] = useState('');
  const [search, setSearch] = useState('');
  const [msg, setMsg] = useState('');

  const [topicForm, setTopicForm] = useState({ subject_id: 1, title: '', grade_level: 10, difficulty: 'MEDIUM', learning_goal: '' });
  const [lessonForm, setLessonForm] = useState({ topic_id: '', title: '', content_md: '', duration_min: 20, status: 'PUBLISHED' });
  const [editingLessonId, setEditingLessonId] = useState(null);

  const loadData = async () => {
    const [subRes, topRes, lesRes] = await Promise.all([
      api.get('/subjects'),
      api.get('/subjects/topics/all', { params: selectedSubject ? { subject_id: selectedSubject } : {} }),
      api.get('/lessons', { params: { ...(selectedSubject && { subject_id: selectedSubject }), ...(search && { q: search }) } }),
    ]);
    setSubjects(subRes.data);
    setTopics(topRes.data);
    setLessons(lesRes.data);
    if (!lessonForm.topic_id && topRes.data.length > 0) {
      setLessonForm((prev) => ({ ...prev, topic_id: topRes.data[0].topic_id }));
    }
  };

  useEffect(() => { loadData(); }, [selectedSubject]);

  const handleCreateTopic = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/subjects/${topicForm.subject_id}/topics`, {
        title: topicForm.title,
        grade_level: Number(topicForm.grade_level),
        difficulty: topicForm.difficulty,
        learning_goal: topicForm.learning_goal,
        display_order: 1,
      });
      setTopicForm({ ...topicForm, title: '', learning_goal: '' });
      setMsg('Đã thêm chủ đề mới thành công.');
      loadData();
    } catch (err) {
      setMsg(err.response?.data?.detail || 'Lỗi thêm chủ đề.');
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
        setMsg(`Đã cập nhật bài học #${editingLessonId}.`);
      } else {
        await api.post('/lessons', payload);
        setMsg('Đã thêm bài học STEM mới thành công.');
      }
      setEditingLessonId(null);
      setLessonForm({ topic_id: topics[0]?.topic_id || '', title: '', content_md: '', duration_min: 20, status: 'PUBLISHED' });
      loadData();
    } catch (err) {
      setMsg(err.response?.data?.detail || 'Lỗi lưu bài học.');
    }
  };

  const handleDeleteLesson = async (id) => {
    if (!window.confirm(`Xóa bài học #${id}?`)) return;
    await api.delete(`/lessons/${id}`);
    setMsg(`Đã xóa bài học #${id}.`);
    loadData();
  };

  return (
    <AppShell title="Danh mục 4 Phân môn S–T–E–M, Chủ đề & Bài học (FR-03 -> FR-06)">
      {msg && <div className="mb-4 p-3 rounded-lg bg-teal-50 border border-teal-200 text-sm text-[#0F766E]">{msg}</div>}

      {/* Bộ lọc 4 phân môn STEM */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3 mb-6">
        <button
          onClick={() => setSelectedSubject('')}
          className={`p-3 rounded-xl border text-left transition ${
            selectedSubject === '' ? 'bg-[#1F4E79] text-white border-[#1F4E79]' : 'bg-white border-slate-200'
          }`}
        >
          <p className="text-xs font-bold">TẤT CẢ S-T-E-M</p>
          <p className="text-xs opacity-80 mt-1">{lessons.length} bài học</p>
        </button>
        {subjects.map((s) => (
          <button
            key={s.subject_id}
            onClick={() => setSelectedSubject(String(s.subject_id))}
            className={`p-3 rounded-xl border text-left transition ${
              selectedSubject === String(s.subject_id) ? 'bg-[#0F766E] text-white border-[#0F766E]' : 'bg-white border-slate-200 hover:border-slate-400'
            }`}
          >
            <p className="text-xs font-bold">{s.code} • {s.name}</p>
            <p className="text-xs opacity-80 mt-1">{s.topic_count} chủ đề • {s.lesson_count} bài học</p>
          </button>
        ))}
      </div>

      {/* Khu vực CRUD dành cho Giáo viên & Admin */}
      {canEdit && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
          <form onSubmit={handleCreateTopic} className="bg-white rounded-xl border border-slate-200 p-5 space-y-3">
            <h3 className="text-sm font-bold text-[#1F4E79]">+ Thêm Chủ đề học tập (Bảng topics)</h3>
            <div className="grid grid-cols-3 gap-2">
              <select value={topicForm.subject_id} onChange={(e) => setTopicForm({ ...topicForm, subject_id: e.target.value })} className="border rounded-lg px-2.5 py-2 text-xs">
                {subjects.map((s) => <option key={s.subject_id} value={s.subject_id}>{s.code}</option>)}
              </select>
              <select value={topicForm.grade_level} onChange={(e) => setTopicForm({ ...topicForm, grade_level: e.target.value })} className="border rounded-lg px-2.5 py-2 text-xs">
                {[6, 7, 8, 9, 10, 11, 12].map((g) => <option key={g} value={g}>Lớp {g}</option>)}
              </select>
              <select value={topicForm.difficulty} onChange={(e) => setTopicForm({ ...topicForm, difficulty: e.target.value })} className="border rounded-lg px-2.5 py-2 text-xs">
                <option value="EASY">EASY</option><option value="MEDIUM">MEDIUM</option><option value="HARD">HARD</option>
              </select>
            </div>
            <input required placeholder="Tên chủ đề mới..." value={topicForm.title} onChange={(e) => setTopicForm({ ...topicForm, title: e.target.value })} className="w-full border rounded-lg px-3 py-2 text-sm" />
            <input placeholder="Chuẩn đầu ra kiến thức..." value={topicForm.learning_goal} onChange={(e) => setTopicForm({ ...topicForm, learning_goal: e.target.value })} className="w-full border rounded-lg px-3 py-2 text-sm" />
            <button className="bg-[#1F4E79] text-white text-xs font-semibold px-4 py-2 rounded-lg">Lưu Chủ đề</button>
          </form>

          <form onSubmit={handleSaveLesson} className="bg-white rounded-xl border border-slate-200 p-5 space-y-3">
            <h3 className="text-sm font-bold text-[#0F766E]">
              {editingLessonId ? `Chỉnh sửa Bài học #${editingLessonId}` : '+ Soạn Bài học STEM mới (Bảng lessons)'}
            </h3>
            <div className="grid grid-cols-3 gap-2">
              <select required value={lessonForm.topic_id} onChange={(e) => setLessonForm({ ...lessonForm, topic_id: e.target.value })} className="col-span-2 border rounded-lg px-2.5 py-2 text-xs">
                {topics.map((t) => <option key={t.topic_id} value={t.topic_id}>[{t.subject_code}] {t.title}</option>)}
              </select>
              <input type="number" min={5} max={180} value={lessonForm.duration_min} onChange={(e) => setLessonForm({ ...lessonForm, duration_min: e.target.value })} className="border rounded-lg px-2.5 py-2 text-xs" placeholder="Phút" />
            </div>
            <input required placeholder="Tiêu đề bài học..." value={lessonForm.title} onChange={(e) => setLessonForm({ ...lessonForm, title: e.target.value })} className="w-full border rounded-lg px-3 py-2 text-sm" />
            <textarea required rows={2} placeholder="Nội dung lý thuyết (Markdown)..." value={lessonForm.content_md} onChange={(e) => setLessonForm({ ...lessonForm, content_md: e.target.value })} className="w-full border rounded-lg px-3 py-2 text-sm" />
            <div className="flex gap-2">
              <button className="bg-[#0F766E] text-white text-xs font-semibold px-4 py-2 rounded-lg">
                {editingLessonId ? 'Cập nhật Bài học' : 'Xuất bản Bài học'}
              </button>
              {editingLessonId && (
                <button type="button" onClick={() => setEditingLessonId(null)} className="border px-3 py-2 rounded-lg text-xs">Hủy sửa</button>
              )}
            </div>
          </form>
        </div>
      )}

      {/* Bảng danh sách Bài học & Tìm kiếm */}
      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <div className="p-4 border-b border-slate-200 flex flex-wrap gap-3 items-center justify-between">
          <h3 className="text-sm font-bold text-[#1F4E79]">Danh sách Bài học STEM ({lessons.length})</h3>
          <div className="flex gap-2">
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Tìm tên bài học, chủ đề..."
              className="border border-slate-300 rounded-lg px-3 py-1.5 text-sm"
            />
            <button onClick={loadData} className="bg-[#1F4E79] text-white text-xs font-semibold px-3 py-1.5 rounded-lg">Tìm</button>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-slate-600 text-xs uppercase">
              <tr>
                <th className="px-4 py-3">ID</th>
                <th className="px-4 py-3">Phân môn</th>
                <th className="px-4 py-3">Tiêu đề Bài học</th>
                <th className="px-4 py-3">Chủ đề / Lớp</th>
                <th className="px-4 py-3">Thời lượng</th>
                <th className="px-4 py-3">Trạng thái</th>
                {canEdit && <th className="px-4 py-3">Thao tác</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {lessons.map((l) => (
                <tr key={l.lesson_id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-semibold">#{l.lesson_id}</td>
                  <td className="px-4 py-3"><span className="px-2 py-0.5 rounded bg-sky-50 text-[#1F4E79] text-xs font-bold">{l.subject_code}</span></td>
                  <td className="px-4 py-3 font-medium text-slate-800">{l.title}</td>
                  <td className="px-4 py-3 text-xs text-slate-600">{l.topic_title} (Lớp {l.grade_level})</td>
                  <td className="px-4 py-3 text-xs">{l.duration_min} phút</td>
                  <td className="px-4 py-3"><span className="px-2 py-0.5 rounded-full text-xs bg-emerald-50 text-emerald-700 font-semibold">{l.status}</span></td>
                  {canEdit && (
                    <td className="px-4 py-3 space-x-2 text-xs">
                      <button
                        onClick={() => {
                          setEditingLessonId(l.lesson_id);
                          setLessonForm({ topic_id: l.topic_id, title: l.title, content_md: l.content_md, duration_min: l.duration_min, status: l.status });
                        }}
                        className="text-[#1F4E79] font-semibold hover:underline"
                      >
                        Sửa
                      </button>
                      <button onClick={() => handleDeleteLesson(l.lesson_id)} className="text-red-600 font-semibold hover:underline">Xóa</button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </AppShell>
  );
}
