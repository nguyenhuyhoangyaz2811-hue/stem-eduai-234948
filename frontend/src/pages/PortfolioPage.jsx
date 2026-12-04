import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  Award,
  CheckCircle2,
  FlaskConical,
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
import { CardSkeleton } from '../components/UI/Skeleton';
import { formatDateTimeVN } from '../constants/stemConstants';
import api from '../services/api';

export default function PortfolioPage() {
  const [portfolio, setPortfolio] = useState(null);
  const [selectedCert, setSelectedCert] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadPortfolio = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.get('/student/portfolio');
      setPortfolio(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không tải được Học bạ năng lực STEM.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadPortfolio();
  }, [loadPortfolio]);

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
      title="Học bạ Năng lực STEM & Chứng nhận A4"
      actions={
        <button
          type="button"
          onClick={() => window.print()}
          className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-[10px] border border-borderline bg-surface hover:bg-subtle text-[12.5px] font-semibold text-ink"
        >
          <Printer size={14.5} strokeWidth={1.75} />
          <span>In Học bạ A4</span>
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
        <div className="space-y-5">
          <CardSkeleton lines={4} />
          <CardSkeleton lines={6} />
        </div>
      ) : (
        <div className="space-y-6">
          {/* HÀNG 1: TIÊU ĐỀ HỌC BẠ ĐIỆN TỬ (EDITORIAL BLUEPRINT) */}
          <section className="card-paper overflow-hidden">
            <div className="blueprint-header px-6 py-5 border-b border-borderline flex flex-col lg:flex-row lg:items-center justify-between gap-4">
              <div className="space-y-1">
                <p className="text-[11px] font-bold uppercase tracking-wider text-primary">
                  Học bạ Năng lực Số STEM-EduAI V5.0
                </p>
                <h2 className="font-heading text-[22px] font-extrabold text-ink">
                  {student.full_name}
                </h2>
                <p className="text-[13px] text-ink-secondary">
                  @{student.username} • {student.grade_level ? `Khối lớp ${student.grade_level}` : student.role}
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
              {portfolio.disciplines.map((d) => (
                <article key={d.code} className="card-paper p-4 flex flex-col justify-between gap-4 print-break-inside-avoid">
                  <div className="space-y-3">
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2.5 min-w-0">
                        <DisciplineArt code={d.code} color={d.accent_color} size={32} />
                        <div className="min-w-0">
                          <h3 className="font-heading text-[14px] font-bold text-ink truncate">{d.name}</h3>
                          <p className="text-[11px] font-mono text-ink-muted">{d.subject_code}</p>
                        </div>
                      </div>
                      <span className="font-mono text-[12px] font-bold text-ink tabular-nums">
                        {d.progress_pct}%
                      </span>
                    </div>

                    <div className="h-1.5 rounded-full bg-subtle overflow-hidden">
                      <div
                        className="h-full rounded-full"
                        style={{ width: `${Math.max(4, d.progress_pct)}%`, backgroundColor: d.accent_color }}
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
              ))}
            </div>
          </section>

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
