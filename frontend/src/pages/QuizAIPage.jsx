import React, { useEffect, useState } from 'react';
import AppShell from '../components/Layout/AppShell';
import api from '../services/api';

const LEVEL_STYLES = {
  NEEDS_SUPPORT: { label: 'Cần hỗ trợ', cls: 'bg-red-100 text-red-700 border-red-200' },
  AVERAGE: { label: 'Trung bình', cls: 'bg-amber-100 text-amber-800 border-amber-200' },
  GOOD: { label: 'Khá tốt', cls: 'bg-sky-100 text-sky-800 border-sky-200' },
  EXCELLENT: { label: 'Xuất sắc', cls: 'bg-emerald-100 text-emerald-800 border-emerald-200' },
};

export default function QuizAIPage() {
  const [quizzes, setQuizzes] = useState([]);
  const [selectedQuiz, setSelectedQuiz] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState({});
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [isTaking, setIsTaking] = useState(false);
  const [result, setResult] = useState(null);
  const [myRecs, setMyRecs] = useState([]);
  const [submitting, setSubmitting] = useState(false);
  const [msg, setMsg] = useState('');

  const loadInitial = async () => {
    const [qRes, rRes] = await Promise.all([
      api.get('/quizzes', { params: { only_active: true } }),
      api.get('/ai/recommendations/me'),
    ]);
    setQuizzes(qRes.data);
    setMyRecs(rRes.data);
  };

  useEffect(() => { loadInitial(); }, []);

  // Đồng hồ đếm ngược khi làm bài
  useEffect(() => {
    if (!isTaking || secondsLeft <= 0) return;
    const timer = setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          handleSubmitQuiz(true);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, [isTaking, secondsLeft]);

  const startQuiz = async (quiz) => {
    setResult(null);
    setMsg('');
    const { data } = await api.get(`/quizzes/${quiz.quiz_id}/take`);
    if (data.length === 0) {
      setMsg('Đề kiểm tra này chưa có câu hỏi nào.');
      return;
    }
    const savedDraft = localStorage.getItem(`quiz_draft_${quiz.quiz_id}`);
    setAnswers(savedDraft ? JSON.parse(savedDraft) : {});
    setSelectedQuiz(quiz);
    setQuestions(data);
    setSecondsLeft(quiz.time_limit_min * 60);
    setIsTaking(true);
  };

  const pickAnswer = (qid, opt) => {
    const next = { ...answers, [String(qid)]: opt };
    setAnswers(next);
    if (selectedQuiz) {
      localStorage.setItem(`quiz_draft_${selectedQuiz.quiz_id}`, JSON.stringify(next));
    }
  };

  const handleSubmitQuiz = async (auto = false) => {
    if (!selectedQuiz || submitting) return;
    if (!auto && !window.confirm('Xác nhận nộp bài kiểm tra và nhận đánh giá AI?')) return;
    setSubmitting(true);
    const totalSec = selectedQuiz.time_limit_min * 60;
    const spent = Math.max(1, totalSec - secondsLeft);
    try {
      const { data } = await api.post('/quizzes/submit', {
        quiz_id: selectedQuiz.quiz_id,
        answers,
        time_spent_sec: spent,
      });
      localStorage.removeItem(`quiz_draft_${selectedQuiz.quiz_id}`);
      setIsTaking(false);
      setResult(data);
      const rRes = await api.get('/ai/recommendations/me');
      setMyRecs(rRes.data);
    } catch (err) {
      setMsg(err.response?.data?.detail || 'Lỗi khi nộp bài.');
    } finally {
      setSubmitting(false);
    }
  };

  const rateRec = async (recId, stars) => {
    await api.patch(`/ai/recommendations/${recId}/rate`, { user_rating: stars });
    if (result?.ai_recommendation?.rec_id === recId) {
      setResult({
        ...result,
        ai_recommendation: { ...result.ai_recommendation, user_rating: stars },
      });
    }
    const rRes = await api.get('/ai/recommendations/me');
    setMyRecs(rRes.data);
    setMsg(`Đã ghi nhận đánh giá ${stars} sao cho gợi ý AI #${recId}.`);
  };

  const toggleCompleteRec = async (recId) => {
    const { data } = await api.patch(`/ai/recommendations/${recId}/complete`);
    if (result?.ai_recommendation?.rec_id === recId) {
      setResult({
        ...result,
        ai_recommendation: { ...result.ai_recommendation, is_completed: data.is_completed },
      });
    }
    const rRes = await api.get('/ai/recommendations/me');
    setMyRecs(rRes.data);
  };

  const fmtTime = (sec) => `${String(Math.floor(sec / 60)).padStart(2, '0')}:${String(sec % 60).padStart(2, '0')}`;

  return (
    <AppShell title="UI-03: Kiểm tra Tự động (ACID) & Lộ trình AI Gợi ý (FR-10, FR-11)">
      {msg && <div className="mb-4 p-3 rounded-lg bg-teal-50 border border-teal-200 text-xs font-semibold text-[#0F766E]">{msg}</div>}

      {/* Danh sách đề thi sẵn sàng */}
      {!isTaking && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
          {quizzes.map((q) => (
            <div key={q.quiz_id} className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm flex flex-col justify-between">
              <div>
                <span className="text-[11px] font-bold px-2 py-0.5 rounded bg-sky-50 text-[#1F4E79]">{q.subject_code}</span>
                <h3 className="text-sm font-bold text-slate-800 mt-2">{q.title}</h3>
                <p className="text-xs text-slate-500 mt-1">
                  {q.question_count} câu hỏi • {q.time_limit_min} phút • Điểm đạt: {q.pass_score}/10
                </p>
              </div>
              <button
                onClick={() => startQuiz(q)}
                className="mt-4 w-full bg-[#1F4E79] hover:bg-sky-900 text-white text-xs font-semibold py-2 rounded-lg"
              >
                Bắt đầu làm bài
              </button>
            </div>
          ))}
        </div>
      )}

      {/* Giao diện làm bài có đồng hồ đếm ngược */}
      {isTaking && selectedQuiz && (
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm mb-6">
          <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-200 mb-5">
            <div>
              <h3 className="text-base font-bold text-[#1F4E79]">{selectedQuiz.title}</h3>
              <p className="text-xs text-slate-500">
                Đã chọn {Object.keys(answers).length}/{questions.length} câu (tự động lưu nháp LocalStorage)
              </p>
            </div>
            <div className="flex items-center gap-3">
              <span className="px-3 py-1.5 rounded-lg bg-amber-50 border border-amber-300 text-amber-800 font-mono font-bold text-sm">
                ⏱ {fmtTime(secondsLeft)}
              </span>
              <button
                disabled={submitting}
                onClick={() => handleSubmitQuiz(false)}
                className="bg-[#0F766E] text-white text-xs font-bold px-4 py-2 rounded-lg"
              >
                {submitting ? 'Đang chấm & gọi AI...' : 'NỘP BÀI CHẤM ĐIỂM'}
              </button>
            </div>
          </div>

          <div className="space-y-5">
            {questions.map((q, idx) => (
              <div key={q.question_id} className="p-4 rounded-xl bg-slate-50 border border-slate-200">
                <p className="text-sm font-semibold text-slate-800 mb-3">
                  Câu {idx + 1} <span className="text-xs text-slate-500">[{q.difficulty} • Trọng số {q.weight}]</span>: {q.content}
                </p>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                  {['A', 'B', 'C', 'D'].map((opt) => {
                    const text = q[`option_${opt.toLowerCase()}`];
                    const selected = answers[String(q.question_id)] === opt;
                    return (
                      <button
                        type="button"
                        key={opt}
                        onClick={() => pickAnswer(q.question_id, opt)}
                        className={`text-left px-3 py-2 rounded-lg border text-xs transition ${
                          selected
                            ? 'bg-[#1F4E79] text-white border-[#1F4E79] font-semibold'
                            : 'bg-white border-slate-300 hover:border-slate-500'
                        }`}
                      >
                        <b>{opt}.</b> {text}
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Kết quả chấm điểm & Khung AI Recommendation */}
      {result && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
          <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200 mb-4">
              <div>
                <h3 className="text-base font-bold text-[#1F4E79]">Kết quả: {result.quiz_title}</h3>
                <p className="text-xs text-slate-500">
                  Đúng {result.correct_count}/{result.total_questions} câu • Thời gian: {result.time_spent_sec}s
                </p>
              </div>
              <div className="text-right">
                <p className="text-2xl font-extrabold text-[#0F766E]">{result.score} / 10</p>
                <span className={`text-xs font-bold px-2 py-0.5 rounded-full ${result.passed ? 'bg-emerald-100 text-emerald-700' : 'bg-red-100 text-red-700'}`}>
                  {result.passed ? 'ĐẠT YÊU CẦU' : 'CẦN ÔN TẬP'}
                </span>
              </div>
            </div>
            <div className="space-y-3">
              {result.breakdown.map((b, i) => (
                <div key={b.question_id} className={`p-3 rounded-lg border text-xs ${b.is_correct ? 'bg-emerald-50/60 border-emerald-200' : 'bg-red-50/60 border-red-200'}`}>
                  <p className="font-semibold text-slate-800">Câu {i + 1}: {b.content}</p>
                  <p className="mt-1">
                    Bạn chọn: <b>{b.chosen_option || 'Bỏ trống'}</b> • Đáp án đúng: <b className="text-emerald-700">{b.correct_option}</b>
                  </p>
                  <p className="mt-1 text-slate-600"><b>Giải thích:</b> {b.explanation}</p>
                </div>
              ))}
            </div>
          </div>

          {/* Thẻ AI Phân loại năng lực & Đánh giá 1-5 sao */}
          <div className="bg-amber-50/70 rounded-xl border border-amber-300 p-5 shadow-sm space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-[#B45309]">AI Đánh giá & Lộ trình học</h3>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-white border border-amber-300">
                {result.ai_recommendation.ai_source}
              </span>
            </div>
            <div>
              <span className={`inline-block text-xs font-bold px-2.5 py-1 rounded-full border ${(LEVEL_STYLES[result.ai_recommendation.competency_level] || LEVEL_STYLES.AVERAGE).cls}`}>
                Mức năng lực: {(LEVEL_STYLES[result.ai_recommendation.competency_level] || LEVEL_STYLES.AVERAGE).label}
              </span>
            </div>
            <p className="text-xs text-slate-700 leading-relaxed bg-white p-3 rounded-lg border border-amber-200">
              {result.ai_recommendation.ai_feedback}
            </p>
            <div>
              <p className="text-xs font-bold text-slate-700 mb-2">Gợi ý hành động tiếp theo:</p>
              <ul className="space-y-1.5 text-xs text-slate-700 list-disc pl-4">
                {result.ai_recommendation.recommended_items.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
            </div>
            <div className="pt-3 border-t border-amber-200 space-y-2">
              <p className="text-xs font-semibold text-slate-700">Đánh giá mức hữu ích của AI (1–5 sao):</p>
              <div className="flex gap-1.5">
                {[1, 2, 3, 4, 5].map((star) => (
                  <button
                    key={star}
                    onClick={() => rateRec(result.ai_recommendation.rec_id, star)}
                    className={`px-2.5 py-1 rounded text-xs font-bold border ${
                      (result.ai_recommendation.user_rating || 0) >= star
                        ? 'bg-amber-400 text-white border-amber-500'
                        : 'bg-white text-slate-500 border-slate-300'
                    }`}
                  >
                    {star}★
                  </button>
                ))}
              </div>
              <button
                onClick={() => toggleCompleteRec(result.ai_recommendation.rec_id)}
                className="w-full mt-2 py-2 rounded-lg text-xs font-bold bg-[#1F4E79] text-white"
              >
                {result.ai_recommendation.is_completed ? '✓ Đã hoàn thành lộ trình gợi ý' : 'Đánh dấu đã hoàn thành lộ trình'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Lịch sử lộ trình AI đã lưu */}
      <div className="bg-white rounded-xl border border-slate-200 p-4">
        <h3 className="text-sm font-bold text-[#1F4E79] mb-3">Lịch sử đánh giá & gợi ý AI của tôi ({myRecs.length})</h3>
        <div className="space-y-2.5">
          {myRecs.map((r) => (
            <div key={r.rec_id} className="p-3 rounded-lg border border-slate-200 bg-slate-50 flex flex-wrap items-center justify-between gap-2 text-xs">
              <div className="max-w-3xl">
                <span className="font-bold text-[#1F4E79]">[{r.topic_title}]</span>{' '}
                <span className="font-mono text-[11px] text-amber-700">({r.competency_level} • {r.ai_source})</span>
                <p className="text-slate-600 mt-1">{r.ai_feedback}</p>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-amber-600 font-bold">{r.user_rating ? `${r.user_rating}★` : 'Chưa chấm sao'}</span>
                <button onClick={() => toggleCompleteRec(r.rec_id)} className="px-2.5 py-1 rounded border bg-white text-[11px] font-semibold">
                  {r.is_completed ? 'Đã xong' : 'Đánh dấu xong'}
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </AppShell>
  );
}
