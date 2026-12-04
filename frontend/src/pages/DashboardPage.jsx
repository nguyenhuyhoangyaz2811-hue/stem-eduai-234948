import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  AlertTriangle,
  Download,
  Layers,
  Printer,
  RefreshCw,
  Star,
  Tag,
} from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import { CardSkeleton, TableSkeleton } from '../components/UI/Skeleton';
import { useToast } from '../components/UI/Toast';
import { useTheme } from '../context/ThemeContext';
import api from '../services/api';
import {
  COMPETENCY_META,
  GRADE_LEVELS,
  formatDateTimeVN,
  getChartPalette,
} from '../constants/stemConstants';

export default function DashboardPage() {
  const { showToast } = useToast();
  const { isDark } = useTheme();
  const chartPalette = useMemo(() => getChartPalette(isDark), [isDark]);

  const [subjects, setSubjects] = useState([]);
  const [subjectId, setSubjectId] = useState('');
  const [gradeLevel, setGradeLevel] = useState('');
  const [data, setData] = useState(null);
  const [insights, setInsights] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    try {
      const filterParams = {
        ...(subjectId && { subject_id: subjectId }),
        ...(gradeLevel && { grade_level: gradeLevel }),
      };
      const [subRes, anaRes, insRes] = await Promise.all([
        api.get('/subjects'),
        api.get('/dashboard/analytics', { params: filterParams }),
        api.get('/dashboard/pedagogy-insights', { params: filterParams }),
      ]);
      setSubjects(subRes.data);
      setData(anaRes.data);
      setInsights(insRes.data);
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không tải được dữ liệu thống kê.', 'error');
    } finally {
      setLoading(false);
    }
  }, [subjectId, gradeLevel, showToast]);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  const handleExportCSV = async () => {
    try {
      const res = await api.get('/dashboard/export-csv', {
        params: {
          ...(subjectId && { subject_id: subjectId }),
          ...(gradeLevel && { grade_level: gradeLevel }),
        },
        responseType: 'blob',
      });
      const url = window.URL.createObjectURL(
        new Blob([res.data], { type: 'text/csv;charset=utf-8;' })
      );
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'bao_cao_ket_qua_stem_eduai.csv');
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      showToast('Đã xuất bảng điểm CSV chuẩn UTF-8 BOM mở trực tiếp trên Excel.');
    } catch {
      showToast('Lỗi khi xuất tệp CSV.', 'error');
    }
  };

  const kpis = data?.kpis || {
    total_students: 0,
    total_submissions: 0,
    average_score: 0,
    pass_rate_pct: 0,
    total_sim_interactions: 0,
    avg_ai_rating: 0,
  };

  const tooltipStyle = {
    backgroundColor: chartPalette.tooltipBg,
    borderColor: chartPalette.tooltipBorder,
    color: chartPalette.tooltipText,
    borderRadius: '8px',
    fontSize: '12.5px',
  };

  return (
    <AppShell
      title="Dashboard Sư phạm Lớp học — Ma trận Bloom & Phân tích Lỗ hổng Tư duy"
      subtitle="Theo dõi điểm số, phân bố 4 mức tư duy Bloom, nguyên nhân lỗi phổ biến và danh sách cảnh báo học sinh cần hỗ trợ"
    >
      {/* Tiêu đề dành riêng cho bản in khổ A4 */}
      <div className="hidden print-only mb-5 pb-3 border-b-2 border-primary">
        <div className="flex justify-between items-start text-[12px]">
          <div>
            <p className="font-bold text-primary">
              TRƯỜNG ĐẠI HỌC NAM CẦN THƠ — KHOA CÔNG NGHỆ THÔNG TIN
            </p>
            <p className="text-ink-secondary">
              Hệ thống Hỗ trợ Học tập STEM (STEM-EduAI V3.0 • Đề tài 125)
            </p>
          </div>
          <p className="text-ink-secondary">
            Ngày in: {new Date().toLocaleDateString('vi-VN')}
          </p>
        </div>
        <h1 className="font-heading text-[18px] font-bold text-center text-primary mt-3 uppercase">
          BÁO CÁO PHÂN TÍCH SƯ PHẠM, MA TRẬN BLOOM & KẾT QUẢ HỌC TẬP STEM
        </h1>
      </div>

      {/* Thanh bộ lọc & xuất dữ liệu */}
      <div className="no-print bg-surface rounded-lg border border-borderline p-4 mb-5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <select
            aria-label="Lọc theo phân môn"
            value={subjectId}
            onChange={(e) => setSubjectId(e.target.value)}
            className="border border-borderline rounded-lg px-3 py-2 text-[12.5px] font-medium bg-subtle text-ink"
          >
            <option value="">Tất cả 4 phân môn S–T–E–M</option>
            {subjects.map((s) => (
              <option key={s.subject_id} value={s.subject_id}>
                {s.code} • {s.name}
              </option>
            ))}
          </select>

          <select
            aria-label="Lọc theo khối lớp"
            value={gradeLevel}
            onChange={(e) => setGradeLevel(e.target.value)}
            className="border border-borderline rounded-lg px-3 py-2 text-[12.5px] font-medium bg-subtle text-ink"
          >
            <option value="">Tất cả khối lớp (6–12)</option>
            {GRADE_LEVELS.map((g) => (
              <option key={g} value={g}>
                Khối lớp {g}
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={loadAnalytics}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-borderline text-[12.5px] font-semibold text-ink hover:bg-subtle"
          >
            <RefreshCw
              size={14}
              strokeWidth={1.75}
              className={loading ? 'animate-spin' : ''}
            />
            <span>Làm mới</span>
          </button>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleExportCSV}
            className="inline-flex items-center gap-1.5 bg-accent-solid hover:bg-accent-solidhover text-white text-[12.5px] font-semibold px-3.5 py-2 rounded-lg transition duration-150"
          >
            <Download size={14} strokeWidth={1.75} />
            <span>Xuất CSV (Excel UTF-8)</span>
          </button>
          <button
            type="button"
            onClick={() => window.print()}
            className="inline-flex items-center gap-1.5 bg-primary-solid hover:bg-primary-solidhover text-white text-[12.5px] font-semibold px-3.5 py-2 rounded-lg transition duration-150"
          >
            <Printer size={14} strokeWidth={1.75} />
            <span>In Báo cáo A4</span>
          </button>
        </div>
      </div>

      {loading && !data ? (
        <div className="space-y-5">
          <div className="grid grid-cols-2 xl:grid-cols-4 gap-4">
            <CardSkeleton lines={2} />
            <CardSkeleton lines={2} />
            <CardSkeleton lines={2} />
            <CardSkeleton lines={2} />
          </div>
          <TableSkeleton rows={5} cols={6} />
        </div>
      ) : (
        <>
          {/* Dải 4 chỉ số KPI tổng quan phẳng với đường chia dọc mảnh */}
          <div className="bg-surface rounded-lg border border-borderline grid grid-cols-2 xl:grid-cols-4 divide-y xl:divide-y-0 xl:divide-x divide-borderline mb-5 tabular-nums">
            <div className="px-5 py-4">
              <p className="text-[12px] text-ink-muted font-medium">Học sinh / Tổng bài nộp</p>
              <p className="font-heading text-[22px] font-bold text-primary mt-1">
                {kpis.total_students}{' '}
                <span className="text-[13px] font-medium text-ink-muted">
                  / {kpis.total_submissions} lượt
                </span>
              </p>
            </div>

            <div className="px-5 py-4">
              <p className="text-[12px] text-ink-muted font-medium">Điểm trung bình & Tỷ lệ đạt</p>
              <p className="font-heading text-[22px] font-bold text-accent mt-1">
                {kpis.average_score}{' '}
                <span className="text-[13px] font-medium text-ink-secondary">
                  ({kpis.pass_rate_pct}% đạt)
                </span>
              </p>
            </div>

            <div className="px-5 py-4">
              <p className="text-[12px] text-ink-muted font-medium">Phiên thực hành Mô phỏng</p>
              <p className="font-heading text-[22px] font-bold text-ink mt-1">
                {kpis.total_sim_interactions} phiên
              </p>
            </div>

            <div className="px-5 py-4">
              <p className="text-[12px] text-ink-muted font-medium">Đánh giá gợi ý AI</p>
              <p className="font-heading text-[22px] font-bold text-ai mt-1 inline-flex items-center gap-1.5">
                <span>{kpis.avg_ai_rating} / 5</span>
                <Star size={18} strokeWidth={1.75} fill="currentColor" />
              </p>
            </div>
          </div>

          {/* GÓC NHÌN SƯ PHẠM V3.0: Ma trận Bloom của lớp & Nhóm lỗi phổ biến */}
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 mb-5 print-break-inside-avoid">
            <section className="xl:col-span-6 bg-surface rounded-lg border border-borderline p-5">
              <div className="flex items-center gap-2 mb-3">
                <Layers size={17} strokeWidth={1.75} className="text-accent" />
                <div>
                  <h2 className="font-heading text-[14.5px] font-bold text-primary">
                    Ma trận Năng lực theo Thang Bloom của lớp (%)
                  </h2>
                  <p className="text-[11.5px] text-ink-muted">
                    Xác định chính xác tầng tư duy lớp đang hụt để điều chỉnh bài giảng
                  </p>
                </div>
              </div>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={insights?.bloom_class_stats || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke={chartPalette.grid} />
                    <XAxis
                      dataKey="label"
                      tick={{ fontSize: 12, fill: chartPalette.axis }}
                      stroke={chartPalette.grid}
                    />
                    <YAxis
                      domain={[0, 100]}
                      unit="%"
                      tick={{ fontSize: 11.5, fill: chartPalette.axis }}
                      stroke={chartPalette.grid}
                    />
                    <Tooltip
                      contentStyle={tooltipStyle}
                      formatter={(val) => [`${val}%`, 'Tỷ lệ đúng trung bình']}
                    />
                    <Bar
                      dataKey="accuracy_pct"
                      name="Độ chính xác (%)"
                      fill={chartPalette.primary}
                      radius={[4, 4, 0, 0]}
                      maxBarSize={42}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>

            <section className="xl:col-span-6 bg-surface rounded-lg border border-borderline p-5">
              <div className="flex items-center gap-2 mb-3">
                <Tag size={17} strokeWidth={1.75} className="text-danger" />
                <div>
                  <h2 className="font-heading text-[14.5px] font-bold text-primary">
                    Phân tích Nguyên nhân Lỗi sai phổ biến (Siêu nhận thức)
                  </h2>
                  <p className="text-[11.5px] text-ink-muted">
                    Tổng hợp từ thẻ tự phản tư lỗi sai của học sinh sau mỗi bài kiểm tra
                  </p>
                </div>
              </div>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={insights?.common_error_categories || []} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke={chartPalette.grid} />
                    <XAxis
                      type="number"
                      allowDecimals={false}
                      tick={{ fontSize: 11.5, fill: chartPalette.axis }}
                      stroke={chartPalette.grid}
                    />
                    <YAxis
                      type="category"
                      dataKey="label"
                      width={165}
                      tick={{ fontSize: 11.5, fill: chartPalette.axis }}
                      stroke={chartPalette.grid}
                    />
                    <Tooltip
                      contentStyle={tooltipStyle}
                      formatter={(val) => [`${val} lượt gắn thẻ`, 'Tần suất']}
                    />
                    <Bar
                      dataKey="count"
                      name="Số lượt lỗi"
                      fill={chartPalette.amber}
                      radius={[0, 4, 4, 0]}
                      maxBarSize={26}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>
          </div>

          {/* Cảnh báo Học sinh cần Hỗ trợ Sớm (Early Warning List) */}
          <section className="bg-surface rounded-lg border border-borderline overflow-hidden mb-5 print-break-inside-avoid">
            <div className="px-4 py-3 bg-danger-soft border-b border-borderline flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-danger">
                <AlertTriangle size={17} strokeWidth={1.75} />
                <h2 className="font-heading text-[14px] font-bold">
                  Cảnh báo Học sinh cần Hỗ trợ Sớm ({insights?.at_risk_students?.length || 0} học sinh)
                </h2>
              </div>
              <span className="text-[11.5px] text-ink-secondary">
                Tiêu chí: Điểm TB &lt; 5.0 hoặc tồn đọng ≥ 3 câu sai chưa khắc phục
              </span>
            </div>

            {!insights?.at_risk_students?.length ? (
              <p className="p-4 text-[13px] text-ink-secondary">
                Hiện không có học sinh nào nằm trong nhóm cảnh báo rủi ro học tập theo bộ lọc này.
              </p>
            ) : (
              <div className="divide-y divide-borderline">
                {insights.at_risk_students.map((st) => (
                  <div
                    key={st.user_id}
                    className="px-4 py-3 flex flex-wrap items-center justify-between gap-3 text-[13px]"
                  >
                    <div>
                      <p className="font-semibold text-ink">
                        {st.full_name}{' '}
                        <span className="font-mono text-[11.5px] font-normal text-ink-muted">
                          (@{st.username} • {st.grade_level ? `Khối ${st.grade_level}` : '—'})
                        </span>
                      </p>
                      <div className="flex flex-wrap gap-1.5 mt-1">
                        {st.risk_reasons.map((reason, idx) => (
                          <span
                            key={idx}
                            className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-danger-soft text-danger border border-red-300 dark:border-red-800"
                          >
                            {reason}
                          </span>
                        ))}
                      </div>
                    </div>

                    <div className="flex items-center gap-4 text-[12px] tabular-nums text-ink-secondary">
                      <span>
                        Điểm TB: <b className="text-danger">{st.avg_score}/10</b>
                      </span>
                      <span>
                        Câu sai tồn: <b className="text-ink">{st.pending_mistakes_count} câu</b>
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* 2 Biểu đồ tổng quan cũ (Điểm TB 4 môn + Phân bố năng lực AI) */}
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 mb-5 print-break-inside-avoid">
            <div className="xl:col-span-7 bg-surface rounded-lg border border-borderline p-5">
              <h2 className="font-heading text-[14.5px] font-bold text-primary mb-4">
                Điểm trung bình (/10) & Phiên thực hành Canvas theo 4 Phân môn STEM
              </h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data?.by_subject || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke={chartPalette.grid} />
                    <XAxis
                      dataKey="code"
                      tick={{ fontSize: 12, fill: chartPalette.axis }}
                      stroke={chartPalette.grid}
                    />
                    <YAxis
                      tick={{ fontSize: 12, fill: chartPalette.axis }}
                      stroke={chartPalette.grid}
                    />
                    <Tooltip contentStyle={tooltipStyle} />
                    <Legend wrapperStyle={{ fontSize: 12, color: chartPalette.axis }} />
                    <Bar
                      dataKey="avg_score"
                      name="Điểm TB (/10)"
                      fill={chartPalette.primary}
                      radius={[4, 4, 0, 0]}
                    />
                    <Bar
                      dataKey="sim_count"
                      name="Phiên mô phỏng"
                      fill={chartPalette.accent}
                      radius={[4, 4, 0, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="xl:col-span-5 bg-surface rounded-lg border border-borderline p-5">
              <h2 className="font-heading text-[14.5px] font-bold text-primary mb-4">
                Phân bố 4 mức Năng lực học tập (AI Engine)
              </h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={data?.competency_distribution || []}
                      dataKey="value"
                      nameKey="label"
                      cx="50%"
                      cy="50%"
                      innerRadius={50}
                      outerRadius={84}
                      paddingAngle={3}
                    >
                      {(data?.competency_distribution || []).map((entry) => (
                        <Cell
                          key={entry.level}
                          fill={COMPETENCY_META[entry.level]?.chartColor || entry.color}
                        />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={tooltipStyle} />
                    <Legend wrapperStyle={{ fontSize: 12, color: chartPalette.axis }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Bảng tổng hợp tiến độ từng Học sinh */}
          <section className="bg-surface rounded-lg border border-borderline overflow-hidden mb-5 print-break-inside-avoid">
            <div className="bg-primary-solid text-white px-4 py-3 text-[12.5px] font-bold uppercase tracking-wide">
              Tổng hợp tiến độ & phân loại năng lực học sinh ({data?.student_reports?.length || 0} học sinh)
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-[13px] text-left">
                <thead className="bg-subtle border-b border-borderline uppercase text-[11px] text-ink-secondary">
                  <tr>
                    <th className="px-4 py-3">Họ tên Học sinh</th>
                    <th className="px-4 py-3">Khối lớp</th>
                    <th className="px-4 py-3 text-center">Số bài thi</th>
                    <th className="px-4 py-3 text-center">Điểm TB</th>
                    <th className="px-4 py-3 text-center">Phiên Canvas</th>
                    <th className="px-4 py-3">Mức năng lực gần nhất</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-borderline tabular-nums text-ink">
                  {(data?.student_reports || []).map((s) => {
                    const badge =
                      COMPETENCY_META[s.latest_competency] || COMPETENCY_META.CHUA_CO;
                    return (
                      <tr key={s.user_id} className="hover:bg-subtle/60">
                        <td className="px-4 py-2.5 font-semibold text-ink font-sans">
                          {s.full_name}{' '}
                          <span className="font-mono font-normal text-ink-muted text-[11.5px]">
                            (@{s.username})
                          </span>
                        </td>
                        <td className="px-4 py-2.5 font-sans text-ink-secondary">
                          {s.grade_level ? `Khối ${s.grade_level}` : '—'}
                        </td>
                        <td className="px-4 py-2.5 text-center">{s.quiz_count}</td>
                        <td className="px-4 py-2.5 text-center font-bold text-primary">
                          {s.avg_score}
                        </td>
                        <td className="px-4 py-2.5 text-center">{s.sim_count}</td>
                        <td className="px-4 py-2.5 font-sans">
                          <span
                            className={`px-2.5 py-0.5 rounded-full font-semibold text-[11px] border ${badge.badgeClass}`}
                          >
                            {badge.label}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>

          {/* Lịch sử bài nộp gần nhất */}
          <section className="bg-surface rounded-lg border border-borderline overflow-hidden print-break-inside-avoid">
            <div className="bg-accent-solid text-white px-4 py-3 text-[12.5px] font-bold uppercase tracking-wide">
              Lịch sử bài kiểm tra nộp gần nhất ({data?.recent_submissions?.length || 0} lượt)
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-[13px] text-left">
                <thead className="bg-subtle border-b border-borderline uppercase text-[11px] text-ink-secondary">
                  <tr>
                    <th className="px-4 py-2.5">Học sinh</th>
                    <th className="px-4 py-2.5">Phân môn</th>
                    <th className="px-4 py-2.5">Đề kiểm tra</th>
                    <th className="px-4 py-2.5 text-center">Điểm số</th>
                    <th className="px-4 py-2.5 text-center">Số câu đúng</th>
                    <th className="px-4 py-2.5">Thời điểm nộp</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-borderline tabular-nums text-ink">
                  {(data?.recent_submissions || []).map((r) => (
                    <tr key={r.submission_id} className="hover:bg-subtle/60">
                      <td className="px-4 py-2.5 font-medium font-sans">
                        {r.full_name} {r.grade_level ? `(Khối ${r.grade_level})` : ''}
                      </td>
                      <td className="px-4 py-2.5 font-bold text-primary font-sans">
                        {r.subject_code}
                      </td>
                      <td className="px-4 py-2.5 font-sans">{r.quiz_title}</td>
                      <td className="px-4 py-2.5 text-center font-bold text-accent">
                        {r.score}/10
                      </td>
                      <td className="px-4 py-2.5 text-center">
                        {r.correct_count}/{r.total_questions}
                      </td>
                      <td className="px-4 py-2.5 text-ink-muted font-sans">
                        {formatDateTimeVN(r.submitted_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </AppShell>
  );
}
