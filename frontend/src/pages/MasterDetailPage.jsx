import React, { useEffect, useState } from 'react';
import AppShell from '../components/Layout/AppShell';
import api from '../services/api';

const EMPTY_Q = {
  content: '', option_a: '', option_b: '', option_c: '', option_d: '',
  correct_option: 'A', difficulty: 'MEDIUM', weight: 1.0, explanation: '',
};

export default function MasterDetailPage() {
  const [lessons, setLessons] = useState([]);
  const [quizzes, setQuizzes] = useState([]);
  const [selectedQuizId, setSelectedQuizId] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [msg, setMsg] = useState('');

  const [quizForm, setQuizForm] = useState({ lesson_id: '', title: '', time_limit_min: 15, pass_score: 5.0, is_active: 1 });
  const [editingQuizId, setEditingQuizId] = useState(null);

  const [qForm, setQForm] = useState(EMPTY_Q);
  const [editingQId, setEditingQId] = useState(null);

  const loadMaster = async () => {
    const [lRes, qRes] = await Promise.all([api.get('/lessons'), api.get('/quizzes')]);
    setLessons(lRes.data);
    setQuizzes(qRes.data);
    if (!quizForm.lesson_id && lRes.data.length > 0) {
      setQuizForm((p) => ({ ...p, lesson_id: lRes.data[0].lesson_id }));
    }
    if (!selectedQuizId && qRes.data.length > 0) {
      setSelectedQuizId(qRes.data[0].quiz_id);
    }
  };

  const loadDetail = async (quizId) => {
    if (!quizId) return setQuestions([]);
    const { data } = await api.get(`/quizzes/${quizId}/questions`);
    setQuestions(data);
  };

  useEffect(() => { loadMaster(); }, []);
  useEffect(() => { loadDetail(selectedQuizId); }, [selectedQuizId]);

  const handleSaveQuiz = async (e) => {
    e.preventDefault();
    const payload = {
      ...quizForm,
      lesson_id: Number(quizForm.lesson_id),
      time_limit_min: Number(quizForm.time_limit_min),
      pass_score: Number(quizForm.pass_score),
      is_active: Number(quizForm.is_active),
    };
    try {
      if (editingQuizId) {
        await api.put(`/quizzes/${editingQuizId}`, payload);
        setMsg(`Đã cập nhật đề kiểm tra #${editingQuizId}.`);
      } else {
        const { data } = await api.post('/quizzes', payload);
        setSelectedQuizId(data.quiz_id);
        setMsg('Đã tạo đề kiểm tra Master mới.');
      }
      setEditingQuizId(null);
      setQuizForm({ lesson_id: lessons[0]?.lesson_id || '', title: '', time_limit_min: 15, pass_score: 5.0, is_active: 1 });
      loadMaster();
    } catch (err) {
      setMsg(err.response?.data?.detail || 'Lỗi lưu đề kiểm tra.');
    }
  };

  const handleDeleteQuiz = async (quizId) => {
    if (!window.confirm(`Xóa đề #${quizId} (sẽ xóa CASCADE toàn bộ câu hỏi thuộc đề)?`)) return;
    await api.delete(`/quizzes/${quizId}`);
    if (selectedQuizId === quizId) setSelectedQuizId(null);
    setMsg(`Đã xóa đề #${quizId}.`);
    loadMaster();
  };

  const handleSaveQuestion = async (e) => {
    e.preventDefault();
    if (!selectedQuizId) return;
    const payload = { ...qForm, weight: Number(qForm.weight) };
    try {
      if (editingQId) {
        await api.put(`/quizzes/questions/${editingQId}`, payload);
        setMsg(`Đã cập nhật câu hỏi #${editingQId}.`);
      } else {
        await api.post(`/quizzes/${selectedQuizId}/questions`, payload);
        setMsg(`Đã thêm câu hỏi vào đề #${selectedQuizId}.`);
      }
      setEditingQId(null);
      setQForm(EMPTY_Q);
      loadDetail(selectedQuizId);
      loadMaster();
    } catch (err) {
      setMsg(err.response?.data?.detail || 'Lỗi lưu câu hỏi.');
    }
  };

  const handleDeleteQuestion = async (qid) => {
    if (!window.confirm(`Xóa câu hỏi #${qid}?`)) return;
    await api.delete(`/quizzes/questions/${qid}`);
    setMsg(`Đã xóa câu hỏi #${qid}.`);
    loadDetail(selectedQuizId);
    loadMaster();
  };

  const activeQuiz = quizzes.find((q) => q.quiz_id === selectedQuizId);

  return (
    <AppShell title="UI-04: Quản lý Đề thi (Master) & Ngân hàng Câu hỏi (Detail) — FR-07">
      {msg && <div className="mb-4 p-3 rounded-lg bg-teal-50 border border-teal-200 text-xs font-semibold text-[#0F766E]">{msg}</div>}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* CỘT TRÁI (MASTER — 5/12): DANH SÁCH & FORM ĐỀ KIỂM TRA */}
        <div className="lg:col-span-5 space-y-4">
          <form onSubmit={handleSaveQuiz} className="bg-white rounded-xl border border-slate-200 p-4 space-y-2.5 shadow-sm">
            <h3 className="text-sm font-bold text-[#1F4E79]">
              {editingQuizId ? `Sửa Đề thi #${editingQuizId} (Master)` : '+ Tạo Đề kiểm tra mới (Master)'}
            </h3>
            <select required value={quizForm.lesson_id} onChange={(e) => setQuizForm({ ...quizForm, lesson_id: e.target.value })} className="w-full border rounded-lg px-2.5 py-2 text-xs">
              {lessons.map((l) => <option key={l.lesson_id} value={l.lesson_id}>Bài #{l.lesson_id}: {l.title}</option>)}
            </select>
            <input required placeholder="Tên đề kiểm tra..." value={quizForm.title} onChange={(e) => setQuizForm({ ...quizForm, title: e.target.value })} className="w-full border rounded-lg px-3 py-2 text-xs" />
            <div className="grid grid-cols-3 gap-2">
              <input type="number" min={1} max={180} value={quizForm.time_limit_min} onChange={(e) => setQuizForm({ ...quizForm, time_limit_min: e.target.value })} className="border rounded-lg px-2 py-1.5 text-xs" placeholder="Phút" />
              <input type="number" min={0} max={10} step="0.5" value={quizForm.pass_score} onChange={(e) => setQuizForm({ ...quizForm, pass_score: e.target.value })} className="border rounded-lg px-2 py-1.5 text-xs" placeholder="Điểm đạt" />
              <select value={quizForm.is_active} onChange={(e) => setQuizForm({ ...quizForm, is_active: e.target.value })} className="border rounded-lg px-2 py-1.5 text-xs">
                <option value={1}>Đang mở</option>
                <option value={0}>Tạm khóa</option>
              </select>
            </div>
            <div className="flex gap-2">
              <button className="bg-[#1F4E79] text-white text-xs font-semibold px-4 py-2 rounded-lg">
                {editingQuizId ? 'Cập nhật Đề' : 'Lưu Đề mới'}
              </button>
              {editingQuizId && (
                <button type="button" onClick={() => setEditingQuizId(null)} className="border px-3 py-2 rounded-lg text-xs">Hủy</button>
              )}
            </div>
          </form>

          <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-sm">
            <div className="bg-[#1F4E79] text-white px-4 py-2.5 text-xs font-bold">
              KHUNG MASTER — DANH SÁCH ĐỀ KIỂM TRA ({quizzes.length})
            </div>
            <div className="divide-y divide-slate-100">
              {quizzes.map((q) => {
                const isSelected = q.quiz_id === selectedQuizId;
                return (
                  <div
                    key={q.quiz_id}
                    onClick={() => setSelectedQuizId(q.quiz_id)}
                    className={`p-3.5 cursor-pointer transition ${isSelected ? 'bg-teal-50 border-l-4 border-[#0F766E]' : 'hover:bg-slate-50'}`}
                  >
                    <div className="flex justify-between items-start gap-2">
                      <div>
                        <p className="text-xs font-bold text-slate-800">#{q.quiz_id} • {q.title}</p>
                        <p className="text-[11px] text-slate-500 mt-0.5">
                          {q.question_count} câu (Tổng trọng số: {q.total_weight}) • {q.time_limit_min}p • Đạt ≥ {q.pass_score}
                        </p>
                      </div>
                      <div className="flex gap-2 text-[11px] shrink-0" onClick={(e) => e.stopPropagation()}>
                        <button
                          onClick={() => {
                            setEditingQuizId(q.quiz_id);
                            setQuizForm({ lesson_id: q.lesson_id, title: q.title, time_limit_min: q.time_limit_min, pass_score: q.pass_score, is_active: q.is_active });
                          }}
                          className="text-[#1F4E79] font-semibold hover:underline"
                        >
                          Sửa
                        </button>
                        <button onClick={() => handleDeleteQuiz(q.quiz_id)} className="text-red-600 font-semibold hover:underline">Xóa</button>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* CỘT PHẢI (DETAIL — 7/12): ĐỒNG BỘ CÂU HỎI THEO ĐỀ ĐANG CHỌN */}
        <div className="lg:col-span-7 space-y-4">
          <form onSubmit={handleSaveQuestion} className="bg-white rounded-xl border border-slate-200 p-4 space-y-2.5 shadow-sm">
            <h3 className="text-sm font-bold text-[#0F766E]">
              {editingQId ? `Sửa Câu hỏi #${editingQId}` : `+ Thêm Câu hỏi (Detail) cho Đề: ${activeQuiz?.title || '...'}`}
            </h3>
            <textarea required rows={2} placeholder="Nội dung câu hỏi..." value={qForm.content} onChange={(e) => setQForm({ ...qForm, content: e.target.value })} className="w-full border rounded-lg px-3 py-2 text-xs" />
            <div className="grid grid-cols-2 gap-2">
              <input required placeholder="Đáp án A *" value={qForm.option_a} onChange={(e) => setQForm({ ...qForm, option_a: e.target.value })} className="border rounded-lg px-2.5 py-1.5 text-xs" />
              <input required placeholder="Đáp án B *" value={qForm.option_b} onChange={(e) => setQForm({ ...qForm, option_b: e.target.value })} className="border rounded-lg px-2.5 py-1.5 text-xs" />
              <input required placeholder="Đáp án C *" value={qForm.option_c} onChange={(e) => setQForm({ ...qForm, option_c: e.target.value })} className="border rounded-lg px-2.5 py-1.5 text-xs" />
              <input required placeholder="Đáp án D *" value={qForm.option_d} onChange={(e) => setQForm({ ...qForm, option_d: e.target.value })} className="border rounded-lg px-2.5 py-1.5 text-xs" />
            </div>
            <div className="grid grid-cols-3 gap-2">
              <select value={qForm.correct_option} onChange={(e) => setQForm({ ...qForm, correct_option: e.target.value })} className="border rounded-lg px-2 py-1.5 text-xs font-bold">
                {['A', 'B', 'C', 'D'].map((o) => <option key={o} value={o}>Đáp án đúng: {o}</option>)}
              </select>
              <select value={qForm.difficulty} onChange={(e) => setQForm({ ...qForm, difficulty: e.target.value })} className="border rounded-lg px-2 py-1.5 text-xs">
                <option value="EASY">EASY</option><option value="MEDIUM">MEDIUM</option><option value="HARD">HARD</option>
              </select>
              <input type="number" step="0.5" min="0.5" max="10" value={qForm.weight} onChange={(e) => setQForm({ ...qForm, weight: e.target.value })} className="border rounded-lg px-2 py-1.5 text-xs" placeholder="Trọng số" />
            </div>
            <input required placeholder="Lời giải chi tiết (hiển thị sau khi học sinh nộp bài)..." value={qForm.explanation} onChange={(e) => setQForm({ ...qForm, explanation: e.target.value })} className="w-full border rounded-lg px-3 py-1.5 text-xs" />
            <div className="flex gap-2">
              <button disabled={!selectedQuizId} className="bg-[#0F766E] text-white text-xs font-semibold px-4 py-2 rounded-lg">
                {editingQId ? 'Cập nhật Câu hỏi' : 'Thêm Câu hỏi vào Đề'}
              </button>
              {editingQId && (
                <button type="button" onClick={() => { setEditingQId(null); setQForm(EMPTY_Q); }} className="border px-3 py-2 rounded-lg text-xs">Hủy sửa</button>
              )}
            </div>
          </form>

          <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-sm">
            <div className="bg-[#0F766E] text-white px-4 py-2.5 text-xs font-bold">
              KHUNG DETAIL — NGÂN HÀNG CÂU HỎI CỦA ĐỀ #{selectedQuizId || '-'} ({questions.length} câu)
            </div>
            <div className="divide-y divide-slate-100">
              {questions.map((q, i) => (
                <div key={q.question_id} className="p-3.5 text-xs space-y-1">
                  <div className="flex justify-between items-start gap-2">
                    <p className="font-bold text-slate-800">
                      Câu {i + 1} [{q.difficulty} • w={q.weight}]: {q.content}
                    </p>
                    <div className="flex gap-2 shrink-0">
                      <button
                        onClick={() => {
                          setEditingQId(q.question_id);
                          setQForm({
                            content: q.content, option_a: q.option_a, option_b: q.option_b, option_c: q.option_c, option_d: q.option_d,
                            correct_option: q.correct_option, difficulty: q.difficulty, weight: q.weight, explanation: q.explanation,
                          });
                        }}
                        className="text-[#1F4E79] font-semibold hover:underline"
                      >
                        Sửa
                      </button>
                      <button onClick={() => handleDeleteQuestion(q.question_id)} className="text-red-600 font-semibold hover:underline">Xóa</button>
                    </div>
                  </div>
                  <p className="text-slate-600">
                    A: {q.option_a} | B: {q.option_b} | C: {q.option_c} | D: {q.option_d} — <b className="text-emerald-700">Đúng: {q.correct_option}</b>
                  </p>
                  <p className="text-slate-500 italic">Giải thích: {q.explanation}</p>
                </div>
              ))}
              {questions.length === 0 && (
                <p className="p-6 text-center text-xs text-slate-400">Đề này chưa có câu hỏi nào. Hãy thêm ở form phía trên.</p>
              )}
            </div>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
