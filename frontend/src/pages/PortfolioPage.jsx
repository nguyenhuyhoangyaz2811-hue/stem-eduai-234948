import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  Award,
  CheckCircle2,
  Code2,
  FileText,
  FlaskConical,
  Languages,
  Lock,
  Printer,
  RefreshCw,
  ShieldCheck,
  Trophy,
} from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import ActivityHeatmap from '../components/UI/ActivityHeatmap';
import CertificateModal from '../components/UI/CertificateModal';
import DisciplineArt from '../components/UI/DisciplineArt';
import PageSkeleton from '../components/UI/PageSkeleton';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import {
  APP_RELEASE_LABEL,
  DISCIPLINE_META,
  TT22_RANK_META,
  formatDateTimeVN,
  getDisciplineColor,
  getEducationLevel,
  getTextbookName,
} from '../constants/stemConstants';
import api from '../services/api';

export default function PortfolioPage() {
  const { user } = useAuth();
  const { isDark } = useTheme();
  const [portfolio, setPortfolio] = useState(null);
  const [transcript, setTranscript] = useState(null);
  const [transcriptSem, setTranscriptSem] = useState('all');
  const [selectedCert, setSelectedCert] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadPortfolio = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [pfRes, trRes] = await Promise.all([
        api.get('/student/portfolio'),
        api.get('/student/tt22-transcript', { params: { semester: transcriptSem } }),
      ]);
      setPortfolio(pfRes.data);
      setTranscript(trRes.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không tải được Học bạ năng lực STEM.');
    } finally {
      setLoading(false);
    }
  }, [transcriptSem]);

  useEffect(() => {
    loadPortfolio();
    // Đồng bộ lại Học bạ TT22 (KHTN THCS vs Lý-Hóa-Sinh THPT) ngay khi học sinh đổi khối lớp
  }, [loadPortfolio, user?.grade_level, user?.preferred_textbook]);

  const student = portfolio?.student;
  const gamification = portfolio?.gamification;
  const level = gamification?.level;

  const openCertificateFor = (disc) => {
    if (!disc.certificate_eligible) return;
    setSelectedCert({
      discipline_code: disc.code,
      discipline_name: disc.name,
      completed_lessons: disc.completed_lessons,
      total_lessons: disc.total_lessons,
      sim_sessions: disc.sim_sessions,
      avg_score: disc.quiz_attempts > 0 ? disc.avg_score : null,
      verify_code: disc.certificate_code,
    });
  };

  return (
    <AppShell
      title="Học bạ Điện tử Thông tư 22 & Chứng nhận STEM A4"
      actions={
        <button
          type="button"
          onClick={() => window.print()}
          className="btn-tactile-primary px-4 py-1.5 text-[12.5px]"
        >
          <Printer size={14.5} strokeWidth={2.1} />
          <span>In Phiếu Học bạ A4</span>
        </button>
      }
    >
      {error && (
        <div className="mb-5 p-4 rounded-[10px] bg-danger-soft border border-red-300 dark:border-red-800 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-[13px] font-medium text-danger">
            <AlertCircle size={17} />
            <span>{error}</span>
          </div>
          <button
            type="button"
            onClick={loadPortfolio}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-surface border border-borderline text-[12px] font-semibold"
          >
            <RefreshCw size={14} /> Thử lại
          </button>
        </div>
      )}

      {loading || !portfolio ? (
        <PageSkeleton variant="dashboard" />
      ) : (
        <div className="space-y-6">
          {/* HÀNG 1: TIÊU ĐỀ HỌC BẠ ĐIỆN TỬ (EDITORIAL BLUEPRINT) */}
          <section className="card-paper overflow-hidden">
            <div className="blueprint-header px-6 py-5 border-b border-borderline flex flex-col lg:flex-row lg:items-center justify-between gap-4">
              <div className="space-y-1">
                <p className="text-[11px] font-heading font-extrabold uppercase tracking-wider text-primary">
                  Học bạ Điện tử Thông tư 22/2021/TT-BGDĐT • STEM-EduAI {APP_RELEASE_LABEL}
                </p>
                <h2 className="font-heading text-[22px] font-extrabold text-ink">
                  {student.full_name}
                </h2>
                <p className="text-[13px] text-ink-secondary tabular-nums">
                  @{student.username} •{' '}
                  {student.grade_level
                    ? `Lớp ${student.grade_level} (${getEducationLevel(student.grade_level)})`
                    : student.role}
                  {user?.preferred_textbook ? ` • SGK ${getTextbookName(user.preferred_textbook)}` : ''}
                  {level ? ` • Cấp ${level.level_num}: ${level.level_title}` : ''}
                </p>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 tabular-nums">
                <div className="px-3.5 py-2.5 rounded-[10px] bg-surface border border-borderline">
                  <p className="text-[11px] text-ink-muted">Tổng điểm XP</p>
                  <p className="font-mono text-[17px] font-bold text-accent">{gamification.total_xp}</p>
                </div>
                <div className="px-3.5 py-2.5 rounded-[10px] bg-surface border border-borderline">
                  <p className="text-[11px] text-ink-muted">Thành thạo Bloom</p>
                  <p className="font-mono text-[17px] font-bold text-primary">{portfolio.overall_mastery_pct}%</p>
                </div>
                <div className="px-3.5 py-2.5 rounded-[10px] bg-surface border border-borderline">
                  <p className="text-[11px] text-ink-muted">Chứng nhận đạt</p>
                  <p className="font-mono text-[17px] font-bold text-success">
                    {portfolio.certificates.length}/8
                  </p>
                </div>
                <div className="px-3.5 py-2.5 rounded-[10px] bg-surface border border-borderline">
                  <p className="text-[11px] text-ink-muted">Huy hiệu mở khóa</p>
                  <p className="font-mono text-[17px] font-bold text-ink">
                    {gamification.unlocked_badge_count}/{gamification.total_badge_count}
                  </p>
                </div>
              </div>
            </div>

            {/* BIỂU ĐỒ NHIỆT CHUYÊN CẦN 12 TUẦN (84 NGÀY) */}
            <div className="p-6">
              <ActivityHeatmap
                days={portfolio.activity_heatmap}
                totalActivities={portfolio.total_activities_84d}
                activeDays={portfolio.active_days_84d}
              />
            </div>
          </section>

          {/* HÀNG 1B: BẢNG TỔNG KẾT ĐIỂM MÔN HỌC CHUẨN THÔNG TƯ 22/2021/TT-BGDĐT */}
          {transcript && (
            <section className="card-paper overflow-hidden print-break-inside-avoid">
              <div className="px-5 py-4 border-b border-borderline flex flex-wrap items-center justify-between gap-3">
                <div className="space-y-0.5">
                  <h2 className="font-heading text-[16px] font-bold text-ink">
                    Bảng Tổng kết Điểm Môn học — Chuẩn Thông tư 22 ({transcript.student?.education_level})
                  </h2>
                  <p className="text-[12px] text-ink-secondary">
                    {transcript.semester_label} • Hệ số TX (×1) – GK (×2) – CK (×3) •{' '}
                    {transcript.overall_dtb !== null ? (
                      <span className="font-semibold text-primary tabular-nums">
                        ĐTB chung: {transcript.overall_dtb.toFixed(1)} ({transcript.overall_rank_label})
                      </span>
                    ) : (
                      <span>Chưa có điểm tổng kết trong giai đoạn này</span>
                    )}
                  </p>
                </div>

                <div className="no-print inline-flex p-0.5 rounded-[10px] bg-subtle border border-borderline">
                  {[
                    { code: '1', label: 'Học kỳ I' },
                    { code: '2', label: 'Học kỳ II' },
                    { code: 'all', label: 'Cả năm' },
                  ].map((tab) => (
                    <button
                      key={tab.code}
                      type="button"
                      onClick={() => setTranscriptSem(tab.code)}
                      className={`px-3 py-1 rounded-lg text-[12px] font-semibold transition duration-150 ease-out ${
                        transcriptSem === tab.code
                          ? 'bg-surface text-primary shadow-sm'
                          : 'text-ink-secondary hover:text-ink'
                      }`}
                    >
                      {tab.label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-[13px] text-left tabular-nums">
                  <thead className="bg-subtle border-b border-borderline text-[11px] uppercase text-ink-secondary">
                    <tr>
                      <th className="px-4 py-3 min-w-[165px]">Môn học (GDPT 2018)</th>
                      <th className="px-3 py-3 min-w-[120px]">ĐĐGtx (×1)</th>
                      <th className="px-3 py-3 text-center">ĐĐGgk (×2)</th>
                      <th className="px-3 py-3 text-center">ĐĐGck (×3)</th>
                      <th className="px-3 py-3 text-center">ĐTBmhk</th>
                      <th className="px-3 py-3 text-center">Xếp loại</th>
                      <th className="px-4 py-3 min-w-[210px]">Nhận xét năng lực</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-borderline">
                    {(transcript.subjects || []).map((sub) => {
                      const rMeta = TT22_RANK_META[sub.rank_code] || TT22_RANK_META.CHUA_CO;
                      return (
                        <tr key={sub.subject_key} className="hover:bg-subtle/40">
                          <td className="px-4 py-2.5 font-sans font-semibold text-ink">
                            <span className="inline-flex items-center gap-2">
                              <span
                                className="w-2.5 h-2.5 rounded-full shrink-0"
                                style={{ backgroundColor: sub.accent_color }}
                              />
                              <span>{sub.subject_name}</span>
                            </span>
                          </td>
                          <td className="px-3 py-2.5 font-mono text-[12px] text-ink-secondary">
                            {sub.tx_scores.length > 0 ? sub.tx_scores.join(' ; ') : '—'}
                          </td>
                          <td className="px-3 py-2.5 text-center font-mono font-semibold text-primary">
                            {sub.gk_scores.length > 0 ? sub.gk_scores.join(' ; ') : '—'}
                          </td>
                          <td className="px-3 py-2.5 text-center font-mono font-semibold text-accent">
                            {sub.ck_scores.length > 0 ? sub.ck_scores.join(' ; ') : '—'}
                          </td>
                          <td className="px-3 py-2.5 text-center">
                            <span className="font-mono text-[14px] font-extrabold text-ink">
                              {sub.dtb_mhk !== null ? sub.dtb_mhk.toFixed(1) : '—'}
                            </span>
                            {sub.is_provisional && sub.dtb_mhk !== null && (
                              <span className="block text-[10px] font-sans text-ai font-semibold">
                                Tạm tính
                              </span>
                            )}
                          </td>
                          <td className="px-3 py-2.5 text-center font-sans">
                            <span
                              className={`inline-block px-2.5 py-0.5 rounded-full text-[11px] font-semibold border ${rMeta.badgeClass}`}
                            >
                              {sub.rank_label}
                            </span>
                          </td>
                          <td className="px-4 py-2.5 font-sans text-[12px] text-ink-secondary">
                            {sub.comment}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {/* HÀNG 2: BẢNG ĐIỂM & CHỨNG NHẬN HOÀN THÀNH 8 MÔN HỌC CHUYÊN SÂU */}
          <section className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Award size={18} strokeWidth={1.75} style={{ color: 'var(--color-cert-gold)' }} />
                <h2 className="font-heading text-[16.5px] font-bold text-ink">
                  Bảng điểm 8 Môn học STEM & Chứng nhận Chuẩn A4
                </h2>
              </div>
              <p className="text-[12px] text-ink-muted">
                Hoàn thành tối thiểu 1 chuyên đề 5E (hoặc 1 phiên Lab + kiểm tra ≥ 6.5) để mở khóa Chứng nhận môn học.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
              {portfolio.disciplines.map((d) => {
                const discColor = getDisciplineColor(d.code, isDark, d.accent_color);
                const meta = DISCIPLINE_META[d.code] || {};
                const pctWidth = d.progress_pct > 0 ? Math.max(4, d.progress_pct) : 0;
                return (
                <article
                  key={d.code}
                  style={{ '--card-accent': discColor }}
                  className="card-tactile subject-tile p-4 flex flex-col justify-between gap-4 print-break-inside-avoid"
                >
                  <div className="space-y-3">
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2.5 min-w-0">
                        <span
                          className={`w-10 h-10 rounded-[11px] border-2 ${meta.iconBadgeClass || 'bg-subtle border-borderline'} flex items-center justify-center shrink-0`}
                        >
                          <DisciplineArt code={d.code} color={discColor} size={26} />
                        </span>
                        <div className="min-w-0">
                          <h3 className="font-heading text-[14px] font-bold text-ink truncate">{d.name}</h3>
                          <p className="text-[11px] font-mono text-ink-muted">{d.subject_code}</p>
                        </div>
                      </div>
                      <span className="font-mono text-[12px] font-bold text-ink tabular-nums">
                        {d.progress_pct}%
                      </span>
                    </div>

                    <div
                      role="progressbar"
                      aria-valuenow={d.progress_pct}
                      aria-valuemin={0}
                      aria-valuemax={100}
                      aria-label={`Tiến độ môn ${d.name}: ${d.progress_pct}%`}
                      className="h-2 rounded-full bg-subtle dark:bg-[#111624] border border-borderline/80 overflow-hidden"
                    >
                      <div
                        className="h-full rounded-full transition-all duration-200"
                        style={{ width: `${pctWidth}%`, backgroundColor: discColor }}
                      />
                    </div>

                    <div className="grid grid-cols-3 gap-2 text-center text-[11.5px] tabular-nums">
                      <div className="p-2 rounded-lg bg-subtle/60">
                        <p className="text-ink-muted">Bài 5E</p>
                        <p className="font-mono font-bold text-ink">
                          {d.completed_lessons}/{d.total_lessons}
                        </p>
                      </div>
                      <div className="p-2 rounded-lg bg-subtle/60">
                        <p className="text-ink-muted">Phiên Lab</p>
                        <p className="font-mono font-bold text-ink">{d.sim_sessions}</p>
                      </div>
                      <div className="p-2 rounded-lg bg-subtle/60">
                        <p className="text-ink-muted">Điểm cao</p>
                        <p className="font-mono font-bold text-primary">
                          {d.quiz_attempts > 0 ? d.best_score : '—'}
                        </p>
                      </div>
                    </div>
                  </div>

                  {d.certificate_eligible ? (
                    <button
                      type="button"
                      onClick={() => openCertificateFor(d)}
                      className="no-print w-full inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[12px] font-semibold transition duration-150"
                    >
                      <ShieldCheck size={14.5} strokeWidth={1.75} />
                      <span>Xem & In Chứng nhận A4</span>
                    </button>
                  ) : (
                    <Link
                      to={`/curriculum?discipline=${d.code}`}
                      className="no-print w-full inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-[10px] border border-borderline bg-subtle hover:bg-surface text-[12px] font-medium text-ink-secondary"
                    >
                      <Lock size={13.5} strokeWidth={1.75} />
                      <span>Học tiếp để mở Chứng nhận</span>
                    </Link>
                  )}
                </article>
                );
              })}
            </div>
          </section>

          {/* HÀNG 2B (V8.0-B): THÀNH TÍCH MỞ RỘNG — LẬP TRÌNH · TIẾNG ANH · TÀI LIỆU AI (HIỂN THỊ CẢ BẢN IN A4) */}
          {portfolio.extended_achievements && (
            <section className="space-y-3 print-break-inside-avoid">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="font-heading text-[16.5px] font-bold text-ink">
                  Thành tích Mở rộng: Lập trình · Tiếng Anh · Tài liệu AI
                </h2>
                <span className="text-[12px] text-ink-muted">
                  Liên thông trực tiếp từ Coding Academy, English Studio &amp; Trợ lý Tài liệu AI
                </span>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 tabular-nums">
                {/* 1. Học Lập trình */}
                <article className="card-tactile p-4 space-y-3">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="w-9 h-9 rounded-[10px] bg-emerald-500 text-white border-2 border-emerald-700 flex items-center justify-center shrink-0">
                        <Code2 size={18} strokeWidth={2.1} />
                      </span>
                      <div>
                        <h3 className="font-heading text-[14px] font-extrabold text-ink">Học Lập trình</h3>
                        <p className="text-[11px] text-ink-muted">
                          {portfolio.extended_achievements.coding.top_track_name
                            ? `Thế mạnh: ${portfolio.extended_achievements.coding.top_track_name}`
                            : 'Python · C · C++ · Java · Web'}
                        </p>
                      </div>
                    </div>
                    <span className="font-mono text-[13px] font-extrabold text-success">
                      {portfolio.extended_achievements.coding.progress_pct}%
                    </span>
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-center text-[11.5px]">
                    <div className="p-2 rounded-lg bg-subtle border border-bordersubtle">
                      <p className="text-ink-muted">Bài hoàn thành</p>
                      <p className="font-mono font-bold text-ink">
                        {portfolio.extended_achievements.coding.completed_lessons}/{portfolio.extended_achievements.coding.total_lessons}
                      </p>
                    </div>
                    <div className="p-2 rounded-lg bg-subtle border border-bordersubtle">
                      <p className="text-ink-muted">Bài tập đã giải</p>
                      <p className="font-mono font-bold text-success">
                        {portfolio.extended_achievements.coding.solved_exercises}/{portfolio.extended_achievements.coding.total_exercises}
                      </p>
                    </div>
                  </div>
                </article>

                {/* 2. Tiếng Anh (Bài học · Nói · Viết) */}
                <article className="card-tactile p-4 space-y-3">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="w-9 h-9 rounded-[10px] bg-orange-500 text-white border-2 border-orange-700 flex items-center justify-center shrink-0">
                        <Languages size={18} strokeWidth={2.1} />
                      </span>
                      <div>
                        <h3 className="font-heading text-[14px] font-extrabold text-ink">Tiếng Anh Toàn diện</h3>
                        <p className="text-[11px] text-ink-muted">
                          {portfolio.extended_achievements.english.total_practice_runs} lượt Luyện Nói &amp; Viết AI
                        </p>
                      </div>
                    </div>
                    <span className="font-mono text-[13px] font-extrabold text-accent">
                      {portfolio.extended_achievements.english.progress_pct}%
                    </span>
                  </div>
                  <div className="grid grid-cols-3 gap-1.5 text-center text-[11px]">
                    <div className="p-2 rounded-lg bg-subtle border border-bordersubtle">
                      <p className="text-ink-muted">Bài học</p>
                      <p className="font-mono font-bold text-ink">
                        {portfolio.extended_achievements.english.completed_lessons}/{portfolio.extended_achievements.english.total_lessons}
                      </p>
                    </div>
                    <div className="p-2 rounded-lg bg-subtle border border-bordersubtle">
                      <p className="text-ink-muted">TB Nói</p>
                      <p className="font-mono font-bold text-primary">
                        {portfolio.extended_achievements.english.speaking_attempts > 0
                          ? `${portfolio.extended_achievements.english.speaking_avg_pct}%`
                          : '—'}
                      </p>
                    </div>
                    <div className="p-2 rounded-lg bg-subtle border border-bordersubtle">
                      <p className="text-ink-muted">TB Viết</p>
                      <p className="font-mono font-bold text-accent">
                        {portfolio.extended_achievements.english.writing_submissions > 0
                          ? portfolio.extended_achievements.english.writing_avg_score
                          : '—'}
                      </p>
                    </div>
                  </div>
                </article>

                {/* 3. Tài liệu AI & Thẻ SM-2 */}
                <article className="card-tactile p-4 space-y-3">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="w-9 h-9 rounded-[10px] bg-amber-400 text-[#1A1D26] border-2 border-amber-700 flex items-center justify-center shrink-0">
                        <FileText size={18} strokeWidth={2.1} />
                      </span>
                      <div>
                        <h3 className="font-heading text-[14px] font-extrabold text-ink">Tài liệu AI cá nhân</h3>
                        <p className="text-[11px] text-ink-muted">PDF · DOCX · TXT · MD</p>
                      </div>
                    </div>
                    <span className="font-mono text-[13px] font-extrabold text-ai">
                      {portfolio.extended_achievements.documents.total_documents} tệp
                    </span>
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-center text-[11.5px]">
                    <div className="p-2 rounded-lg bg-subtle border border-bordersubtle">
                      <p className="text-ink-muted">Đã nạp SM-2</p>
                      <p className="font-mono font-bold text-success">
                        {portfolio.extended_achievements.documents.sm2_imported_count} bộ thẻ
                      </p>
                    </div>
                    <div className="p-2 rounded-lg bg-subtle border border-bordersubtle">
                      <p className="text-ink-muted">Tổng số từ AI đọc</p>
                      <p className="font-mono font-bold text-ink">
                        {portfolio.extended_achievements.documents.total_words_analyzed.toLocaleString('vi-VN')}
                      </p>
                    </div>
                  </div>
                </article>
              </div>
            </section>
          )}

          {/* HÀNG 3: THANG TƯ DUY BLOOM + HUY HIỆU + PHIẾU THỰC HÀNH LAB */}
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
            <section className="xl:col-span-5 card-paper p-5 space-y-4 print-break-inside-avoid">
              <div className="flex items-center gap-2">
                <Trophy size={16} strokeWidth={1.75} className="text-accent" />
                <h2 className="font-heading text-[15px] font-bold text-ink">
                  Thang Tư duy Bloom & Huy hiệu Khoa học
                </h2>
              </div>

              <div className="space-y-2.5 tabular-nums">
                {(portfolio.bloom_profile || []).map((b) => (
                  <div key={b.level} className="space-y-1">
                    <div className="flex justify-between text-[12.5px]">
                      <span className="font-medium text-ink">{b.label}</span>
                      <span className="font-mono font-bold text-primary">{b.accuracy_pct}%</span>
                    </div>
                    <div className="h-2 rounded-full bg-subtle overflow-hidden">
                      <div
                        className="h-full rounded-full bg-primary"
                        style={{ width: `${Math.max(3, b.accuracy_pct)}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>

              <div className="pt-3 border-t border-bordersubtle">
                <p className="text-[12px] font-semibold text-ink-secondary mb-2.5">
                  Huy hiệu đã đạt ({gamification.unlocked_badge_count}/{gamification.total_badge_count})
                </p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {(gamification.badges || []).map((bg) => (
                    <div
                      key={bg.badge_id}
                      className={`p-2.5 rounded-lg border text-[12px] flex items-start gap-2 ${
                        bg.unlocked
                          ? 'bg-success-soft/50 border-emerald-300 dark:border-emerald-800'
                          : 'bg-subtle/40 border-borderline opacity-60'
                      }`}
                    >
                      <CheckCircle2
                        size={14.5}
                        className={bg.unlocked ? 'text-success shrink-0 mt-0.5' : 'text-ink-muted shrink-0 mt-0.5'}
                      />
                      <div className="min-w-0">
                        <p className="font-semibold text-ink truncate">{bg.title}</p>
                        <p className="text-[11px] text-ink-muted line-clamp-1">{bg.description}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </section>

            <section className="xl:col-span-7 card-paper p-5 space-y-4 print-break-inside-avoid">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <FlaskConical size={16} strokeWidth={1.75} className="text-primary" />
                  <h2 className="font-heading text-[15px] font-bold text-ink">
                    Nhật ký Phiếu Thực hành Phòng Lab Gần đây
                  </h2>
                </div>
                <Link to="/simulations" className="no-print text-[12px] font-semibold text-primary hover:underline">
                  Mở 20 Phòng Lab →
                </Link>
              </div>

              {portfolio.lab_reports.length === 0 ? (
                <p className="text-[13px] text-ink-secondary">
                  Chưa có phiên thí nghiệm nào được lưu. Mở bất kỳ phòng Lab nào và nhấn &quot;Lưu kết quả thực hành&quot; để lưu vào Học bạ.
                </p>
              ) : (
                <div className="divide-y divide-bordersubtle">
                  {portfolio.lab_reports.map((rep) => (
                    <div key={rep.interaction_id} className="py-3 space-y-1">
                      <div className="flex flex-wrap items-center justify-between gap-2 text-[12px]">
                        <Link
                          to={`/simulations/${rep.sim_id}`}
                          className="font-heading font-bold text-ink hover:text-primary"
                        >
                          {rep.sim_title}
                        </Link>
                        <span className="font-mono text-ink-muted tabular-nums">
                          {rep.discipline_name} • {rep.duration_sec}s • {formatDateTimeVN(rep.created_at)}
                        </span>
                      </div>
                      {rep.hypothesis && (
                        <p className="text-[12.5px] text-ink-secondary">
                          <b>Giả thuyết:</b> {rep.hypothesis}
                        </p>
                      )}
                      {rep.conclusion && (
                        <p className="text-[12.5px] text-ink-secondary">
                          <b>Kết luận:</b> {rep.conclusion}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </section>
          </div>
        </div>
      )}

      <CertificateModal
        open={Boolean(selectedCert)}
        onClose={() => setSelectedCert(null)}
        student={student}
        certificate={selectedCert}
      />
    </AppShell>
  );
}
