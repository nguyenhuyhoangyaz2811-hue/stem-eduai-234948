import React, { useEffect, useState } from 'react';
import {
  Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts';
import { Download, Printer, RefreshCw } from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import api from '../services/api';

const COMP_BADGE = {
  EXCELLENT: { text: 'Xuất sắc', cls: 'bg-emerald-100 text-emerald-700' },
  GOOD: { text: 'Khá tốt', cls: 'bg-sky-100 text-sky-700' },
  AVERAGE: { text: 'Trung bình', cls: 'bg-amber-100 text-amber-800' },
  NEEDS_SUPPORT: { text: 'Cần hỗ trợ', cls: 'bg-red-100 text-red-700' },
  CHUA_CO: { text: 'Chưa đánh giá', cls: 'bg-slate-100 text-slate-600' },
};

export default function DashboardPage() {
  const [subjects, setSubjects] = useState([]);
  const [subjectId, setSubjectId] = useState('');
  const [gradeLevel, setGradeLevel] = useState('');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState('');

  const loadAnalytics = async () => {
    setLoading(true);
    try {
      const [subRes, anaRes] = await Promise.all([
        api.get('/subjects'),
        api.get('/dashboard/analytics', {
          params: {
            ...(subjectId && { subject_id: subjectId }),
            ...(gradeLevel && { grade_level: gradeLevel }),
          },
        }),
      ]);
      setSubjects(subRes.data);
      setData(anaRes.data);
    } catch (err) {
      setMsg(err.response?.data?.detail || 'Không tải được dữ liệu thống kê.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadAnalytics(); }, [subjectId, gradeLevel]);

  const handleExportCSV = async () => {
    try {
      const res = await api.get('/dashboard/export-csv', {
        params: {
          ...(subjectId && { subject_id: subjectId }),
          ...(gradeLevel && { grade_level: gradeLevel }),
        },
        responseType: 'blob',
      });
      const url = window.URL.createObjectURL(new Blob([res.data], { type: 'text/csv;charset=utf-8;' }));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'bao_cao_ket_qua_stem_eduai.csv');
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      setMsg('Đã xuất file CSV chuẩn UTF-8 BOM (mở Excel không lỗi font tiếng Việt).');
    } catch {
      setMsg('Lỗi khi xuất file CSV.');
    }
  };

  const handlePrintA4 = () => {
    window.print();
  };

  const kpis = data?.kpis || {
    total_students: 0, total_submissions: 0, average_score: 0,
    pass_rate_pct: 0, total_sim_interactions: 0, avg_ai_rating: 0,
  };

  return (
    <AppShell title="UI-05: Dashboard Thống kê Học tập, Biểu đồ Recharts & Xuất Báo cáo (FR-12, FR-13)">
      {/* Tiêu đề trang in chuẩn A4 (ẩn trên màn hình, hiện khi bấm In A4) */}
      <div className="hidden print-only mb-5 pb-3 border-b-2 border-[#1F4E79]">
        <div className="flex justify-between items-start text-xs">
          <div>
            <p className="font-bold text-[#1F4E79]">TRƯỜNG ĐẠI HỌC NAM CẦN THƠ — KHOA CNTT</p>
            <p className="text-slate-600">Hệ thống Hỗ trợ Việc Học STEM (STEM-EduAI • Đề tài 125)</p>
          </div>
          <p className="text-slate-600">Ngày in: {new Date().toLocaleDateString('vi-VN')}</p>
        </div>
        <h1 className="text-lg font-bold text-center text-[#1F4E79] mt-3 uppercase">
          BÁO CÁO THỐNG KÊ KẾT QUẢ HỌC TẬP & NĂNG LỰC STEM
        </h1>
      </div>

      {/* Thanh công cụ lọc & Xuất báo cáo */}
      <div className="no-print bg-white rounded-xl border border-slate-200 p-4 mb-6 flex flex-wrap items-center justify-between gap-3 shadow-sm">
        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={subjectId}
            onChange={(e) => setSubjectId(e.target.value)}
            className="border border-slate-300 rounded-lg px-3 py-2 text-xs font-medium"
          >
            <option value="">Tất cả 4 phân môn S–T–E–M</option>
            {subjects.map((s) => (
              <option key={s.subject_id} value={s.subject_id}>{s.code} • {s.name}</option>
            ))}
          </select>

          <select
            value={gradeLevel}
            onChange={(e) => setGradeLevel(e.target.value)}
            className="border border-slate-300 rounded-lg px-3 py-2 text-xs font-medium"
          >
            <option value="">Tất cả khối lớp (6–12)</option>
            {[6, 7, 8, 9, 10, 11, 12].map((g) => (
              <option key={g} value={g}>Khối lớp {g}</option>
            ))}
          </select>

          <button
            onClick={loadAnalytics}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-300 text-xs font-semibold hover:bg-slate-50"
          >
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} /> Làm mới
          </button>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={handleExportCSV}
            className="inline-flex items-center gap-1.5 bg-[#0F766E] hover:bg-teal-800 text-white text-xs font-semibold px-3.5 py-2 rounded-lg"
          >
            <Download size={14} /> Xuất CSV (Excel UTF-8)
          </button>
          <button
            onClick={handlePrintA4}
            className="inline-flex items-center gap-1.5 bg-[#1F4E79] hover:bg-sky-900 text-white text-xs font-semibold px-3.5 py-2 rounded-lg"
          >
            <Printer size={14} /> In Báo cáo A4
          </button>
        </div>
      </div>

      {msg && <div className="no-print mb-4 p-3 rounded-lg bg-teal-50 border border-teal-200 text-xs font-semibold text-[#0F766E]">{msg}</div>}

      {/* 4 Thẻ KPI tổng quan */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm border-l-4 border-l-[#1F4E79]">
          <p className="text-xs text-slate-500 font-medium">Tổng Học sinh / Bài nộp</p>
          <p className="text-2xl font-extrabold text-[#1F4E79] mt-1">
            {kpis.total_students} <span className="text-sm font-semibold text-slate-400">/ {kpis.total_submissions} bài</span>
          </p>
        </div>
        <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm border-l-4 border-l-[#0F766E]">
          <p className="text-xs text-slate-500 font-medium">Điểm Trung bình & Tỷ lệ đạt</p>
          <p className="text-2xl font-extrabold text-[#0F766E] mt-1">
            {kpis.average_score} <span className="text-sm font-semibold text-slate-500">({kpis.pass_rate_pct}% đạt)</span>
          </p>
        </div>
        <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm border-l-4 border-l-purple-600">
          <p className="text-xs text-slate-500 font-medium">Lượt thực hành Mô phỏng Canvas</p>
          <p className="text-2xl font-extrabold text-purple-700 mt-1">{kpis.total_sim_interactions} lượt</p>
        </div>
        <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm border-l-4 border-l-[#B45309]">
          <p className="text-xs text-slate-500 font-medium">Đánh giá hữu ích AI Engine</p>
          <p className="text-2xl font-extrabold text-[#B45309] mt-1">{kpis.avg_ai_rating} / 5 ★</p>
        </div>
      </div>

      {/* 2 Biểu đồ Recharts: BarChart & Donut PieChart */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 mb-6 print-break-inside-avoid">
        <div className="lg:col-span-7 bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h3 className="text-sm font-bold text-[#1F4E79] mb-4">
            Điểm trung bình (/10) & Lượt thực hành Canvas theo 4 Phân môn STEM
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.by_subject || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="code" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="avg_score" name="Điểm TB (/10)" fill="#1F4E79" radius={[6, 6, 0, 0]} />
                <Bar dataKey="sim_count" name="Lượt mô phỏng" fill="#0F766E" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-5 bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h3 className="text-sm font-bold text-[#1F4E79] mb-4">
            Phân bố 4 mức Năng lực AI (Scikit-learn / Groq)
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={data?.competency_distribution || []}
                  dataKey="value"
                  nameKey="label"
                  cx="50%"
                  cy="50%"
                  innerRadius={52}
                  outerRadius={86}
                  paddingAngle={3}
                >
                  {(data?.competency_distribution || []).map((entry) => (
                    <Cell key={entry.level} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Bảng tổng hợp năng lực từng Học sinh */}
      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-sm mb-6 print-break-inside-avoid">
        <div className="bg-[#1F4E79] text-white px-4 py-3 text-xs font-bold">
          BẢNG TỔNG HỢP TIẾN ĐỘ & PHÂN LOẠI NĂNG LỰC HỌC SINH ({data?.student_reports?.length || 0} học sinh)
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 uppercase text-slate-600">
              <tr>
                <th className="px-4 py-3">Học sinh</th>
                <th className="px-4 py-3">Lớp</th>
                <th className="px-4 py-3 text-center">Số bài KT</th>
                <th className="px-4 py-3 text-center">Điểm TB</th>
                <th className="px-4 py-3 text-center">Lượt Canvas</th>
                <th className="px-4 py-3">Mức năng lực AI gần nhất</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(data?.student_reports || []).map((s) => {
                const badge = COMP_BADGE[s.latest_competency] || COMP_BADGE.CHUA_CO;
                return (
                  <tr key={s.user_id} className="hover:bg-slate-50">
                    <td className="px-4 py-2.5 font-semibold text-slate-800">
                      {s.full_name} <span className="font-mono font-normal text-slate-400">(@{s.username})</span>
                    </td>
                    <td className="px-4 py-2.5">Lớp {s.grade_level || '-'}</td>
                    <td className="px-4 py-2.5 text-center">{s.quiz_count}</td>
                    <td className="px-4 py-2.5 text-center font-bold text-[#1F4E79]">{s.avg_score}</td>
                    <td className="px-4 py-2.5 text-center">{s.sim_count}</td>
                    <td className="px-4 py-2.5">
                      <span className={`px-2.5 py-0.5 rounded-full font-bold text-[11px] ${badge.cls}`}>
                        {badge.text}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Bảng bài nộp gần đây */}
      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-sm print-break-inside-avoid">
        <div className="bg-[#0F766E] text-white px-4 py-3 text-xs font-bold">
          LỊCH SỬ BÀI KIỂM TRA NỘP GẦN NHẤT ({data?.recent_submissions?.length || 0} lượt)
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 uppercase text-slate-600">
              <tr>
                <th className="px-4 py-2.5">Học sinh</th>
                <th className="px-4 py-2.5">Môn</th>
                <th className="px-4 py-2.5">Đề kiểm tra</th>
                <th className="px-4 py-2.5 text-center">Điểm</th>
                <th className="px-4 py-2.5 text-center">Đúng</th>
                <th className="px-4 py-2.5">Thời điểm</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(data?.recent_submissions || []).map((r) => (
                <tr key={r.submission_id}>
                  <td className="px-4 py-2.5 font-medium">{r.full_name} (Lớp {r.grade_level || '-'})</td>
                  <td className="px-4 py-2.5 font-bold text-[#1F4E79]">{r.subject_code}</td>
                  <td className="px-4 py-2.5">{r.quiz_title}</td>
                  <td className="px-4 py-2.5 text-center font-bold text-[#0F766E]">{r.score}/10</td>
                  <td className="px-4 py-2.5 text-center">{r.correct_count}/{r.total_questions}</td>
                  <td className="px-4 py-2.5 text-slate-500">{r.submitted_at}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </AppShell>
  );
}
