import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  FlaskConical,
  FunctionSquare,
  GraduationCap,
  RefreshCw,
  Search,
  Target,
} from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import SimulationThumbnail from '../components/Simulations/SimulationThumbnail';
import { getSimulationSpec } from '../components/Simulations/simulationRegistry';
import DisciplineArt from '../components/UI/DisciplineArt';
import PlayfulPageBanner from '../components/UI/PlayfulPageBanner';
import { CardSkeleton } from '../components/UI/Skeleton';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { DISCIPLINE_META, THCS_MAX_GRADE, getDisciplineColor, getEducationLevel } from '../constants/stemConstants';
import api from '../services/api';

const PILLAR_PILLS = [
  { code: 'ALL', label: 'Tất cả' },
  { code: 'SCI', label: 'S • Khoa học' },
  { code: 'TECH', label: 'T • Công nghệ' },
  { code: 'ENG', label: 'E • Kỹ thuật' },
  { code: 'MATH', label: 'M • Toán học' },
];

export default function SimulationCatalogPage() {
  const { user } = useAuth();
  const { isDark } = useTheme();
  const studentGrade = user?.role === 'STUDENT' && user?.grade_level ? Number(user.grade_level) : null;
  const studentEduLevel = studentGrade ? getEducationLevel(studentGrade) : null;

  const [simulations, setSimulations] = useState([]);
  const [disciplines, setDisciplines] = useState([]);
  const [practiceCounts, setPracticeCounts] = useState({});
  const [activePillar, setActivePillar] = useState('ALL');
  const [activeDisc, setActiveDisc] = useState('');
  const [activeEduLevel, setActiveEduLevel] = useState('ALL');
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const prevGradeRef = React.useRef(studentGrade);

  // Tự động kích hoạt lọc theo cấp học mới ngay khi học sinh đổi khối lớp qua Modal
  useEffect(() => {
    if (studentGrade && prevGradeRef.current && prevGradeRef.current !== studentGrade) {
      setActiveEduLevel('MY_GRADE');
    }
    prevGradeRef.current = studentGrade;
  }, [studentGrade]);

  const loadCatalog = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [simRes, discRes, myRes] = await Promise.all([
        api.get('/simulations'),
        api.get('/disciplines').catch(() => ({ data: [] })),
        api.get('/simulations/interactions/me').catch(() => ({ data: [] })),
      ]);
      setSimulations(Array.isArray(simRes.data) ? simRes.data : []);
      setDisciplines(Array.isArray(discRes.data) ? discRes.data : []);
      const counts = {};
      (Array.isArray(myRes.data) ? myRes.data : []).forEach((row) => {
        counts[row.sim_id] = (counts[row.sim_id] || 0) + 1;
      });
      setPracticeCounts(counts);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không tải được danh sách 20 phòng thí nghiệm ảo.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadCatalog();
  }, [loadCatalog]);

  const countsByPillar = useMemo(() => {
    const map = { ALL: simulations.length, SCI: 0, TECH: 0, ENG: 0, MATH: 0 };
    simulations.forEach((s) => {
      if (s.subject_code in map) map[s.subject_code] += 1;
    });
    return map;
  }, [simulations]);

  const filtered = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const list = simulations.filter((sim) => {
      if (activePillar !== 'ALL' && sim.subject_code !== activePillar) return false;
      if (activeDisc && sim.discipline_code !== activeDisc) return false;
      const g = Number(sim.grade_level || 10);
      if (activeEduLevel === 'THCS' && g > THCS_MAX_GRADE) return false;
      if (activeEduLevel === 'THPT' && g <= THCS_MAX_GRADE) return false;
      if (activeEduLevel === 'MY_GRADE' && studentEduLevel) {
        if (studentEduLevel === 'THCS' && g > THCS_MAX_GRADE) return false;
        if (studentEduLevel === 'THPT' && g <= THCS_MAX_GRADE) return false;
      }
      if (!q) return true;
      const spec = getSimulationSpec(sim.sim_type);
      const hay = `${sim.title} ${sim.topic_title} ${sim.discipline_name || ''} ${spec.tagline}`.toLowerCase();
      return hay.includes(q);
    });
    if (!studentGrade) return list;
    // Ưu tiên phòng Lab sát khối lớp học sinh đang chọn lên trước
    return [...list].sort(
      (a, b) =>
        Math.abs(Number(a.grade_level || 10) - studentGrade) -
        Math.abs(Number(b.grade_level || 10) - studentGrade)
    );
  }, [simulations, activePillar, activeDisc, activeEduLevel, searchQuery, studentGrade, studentEduLevel]);

  const totalPracticedLabs = Object.keys(practiceCounts).length;

  return (
    <AppShell
      title="20 Phòng Thí nghiệm Ảo STEM"
      actions={
        <Link
          to="/sandbox"
          className="btn-tactile-secondary px-3.5 py-1.5 text-[12.5px] text-primary"
        >
          <FunctionSquare size={15} strokeWidth={2.1} />
          <span>Xưởng Đồ thị & Thuật toán</span>
        </Link>
      }
    >
      <div className="space-y-5">
        <PlayfulPageBanner
          icon={FlaskConical}
          tone="primary"
          badge="20 Phòng Lab HTML5 Canvas • 60 FPS"
          title="Thí nghiệm tương tác trực quan theo 8 môn STEM"
          subtitle="Kéo thả thông số, chốt đường cong so sánh, hoàn thành nhiệm vụ Lab và xuất dữ liệu CSV."
          mascotMood="focus"
          actions={
            <span className="pill-playful px-3 py-1 bg-success-soft border-emerald-400/70 text-success text-[12px]">
              Đã thực hành {totalPracticedLabs}/{simulations.length} phòng
            </span>
          }
        />
        {/* Thanh lọc 4 trụ cột + Ô tìm kiếm */}
        <section className="space-y-3 pb-4 border-b border-borderline">
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2">
              {PILLAR_PILLS.map((pill) => {
                const active = activePillar === pill.code && !activeDisc;
                const count = countsByPillar[pill.code] ?? 0;
                return (
                  <button
                    key={pill.code}
                    type="button"
                    onClick={() => {
                      setActivePillar(pill.code);
                      setActiveDisc('');
                    }}
                    className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] text-[12.5px] font-semibold border transition duration-150 tabular-nums ${
                      active
                        ? 'bg-primary-solid text-white border-transparent'
                        : 'bg-surface text-ink-secondary border-borderline hover:text-ink hover:bg-subtle'
                    }`}
                  >
                    <span>{pill.label}</span>
                    <span className={`text-[11px] font-mono ${active ? 'text-white/80' : 'text-ink-muted'}`}>
                      ({count})
                    </span>
                  </button>
                );
              })}
            </div>

            <div className="flex items-center gap-3">
              <span className="hidden sm:inline text-[12px] text-ink-muted tabular-nums">
                Đã thực hành: <b className="text-ink">{totalPracticedLabs}/{simulations.length}</b> phòng
              </span>
              <div className="relative flex-1 sm:w-64">
                <Search
                  size={15}
                  strokeWidth={1.75}
                  className="absolute left-3 top-1/2 -translate-y-1/2 text-ink-muted pointer-events-none"
                />
                <input
                  type="search"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Tìm thí nghiệm, môn học..."
                  className="w-full pl-9 pr-3 py-1.5 rounded-[10px] border border-borderline bg-surface text-[13px] text-ink"
                />
              </div>
            </div>
          </div>

          {/* Dải lọc nhanh Phù hợp Lớp X & Cấp học THCS (6–9) / THPT (10–12) */}
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2">
              {studentGrade && (
                <button
                  type="button"
                  onClick={() =>
                    setActiveEduLevel((prev) => (prev === 'MY_GRADE' ? 'ALL' : 'MY_GRADE'))
                  }
                  className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-[10px] border text-[12px] font-semibold transition duration-150 tabular-nums ${
                    activeEduLevel === 'MY_GRADE'
                      ? 'bg-primary-solid text-white border-primary-solid'
                      : 'bg-surface text-primary border-primary/40 hover:bg-primary-soft'
                  }`}
                >
                  <GraduationCap size={14} strokeWidth={1.75} />
                  <span>
                    {activeEduLevel === 'MY_GRADE'
                      ? `Phù hợp Lớp ${studentGrade} (${studentEduLevel})`
                      : `Phù hợp Lớp ${studentGrade}`}
                  </span>
                </button>
              )}
              <div className="inline-flex p-0.5 rounded-[10px] bg-subtle border border-borderline">
                {[
                  { code: 'ALL', label: `Tất cả 6–12 (${simulations.length})` },
                  {
                    code: 'THCS',
                    label: `THCS 6–9 (${simulations.filter((s) => Number(s.grade_level || 10) <= THCS_MAX_GRADE).length})`,
                  },
                  {
                    code: 'THPT',
                    label: `THPT 10–12 (${simulations.filter((s) => Number(s.grade_level || 10) > THCS_MAX_GRADE).length})`,
                  },
                ].map((lvl) => (
                  <button
                    key={lvl.code}
                    type="button"
                    onClick={() => setActiveEduLevel(lvl.code)}
                    className={`px-2.5 py-1 rounded-lg text-[11.5px] font-semibold transition duration-150 tabular-nums ${
                      activeEduLevel === lvl.code
                        ? 'bg-surface text-primary shadow-sm'
                        : 'text-ink-secondary hover:text-ink'
                    }`}
                  >
                    {lvl.label}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {disciplines.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5">
              {disciplines.map((disc) => {
                const active = activeDisc === disc.code;
                const discColor = getDisciplineColor(disc.code, isDark, disc.accent_color);
                return (
                  <button
                    key={disc.code}
                    type="button"
                    aria-pressed={active}
                    onClick={() => {
                      setActiveDisc(active ? '' : disc.code);
                      setActivePillar('ALL');
                    }}
                    className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border text-[12px] font-medium cursor-pointer transition duration-150 ${
                      active
                        ? 'bg-primary-soft border-primary text-primary font-semibold'
                        : 'bg-surface border-borderline text-ink-secondary hover:bg-subtle hover:text-ink'
                    }`}
                  >
                    <DisciplineArt code={disc.code} color={discColor} size={18} />
                    <span>{DISCIPLINE_META[disc.code]?.shortName || disc.name}</span>
                    <span className="text-[10.5px] font-mono text-ink-muted">({disc.sim_count})</span>
                  </button>
                );
              })}
            </div>
          )}
        </section>

        {error && (
          <div className="p-4 rounded-[10px] bg-danger-soft border border-red-300 dark:border-red-800 flex items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-[13px] font-medium text-danger">
              <AlertCircle size={17} strokeWidth={1.75} />
              <span>{error}</span>
            </div>
            <button
              type="button"
              onClick={loadCatalog}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-surface border border-borderline text-[12px] font-semibold text-ink hover:bg-subtle"
            >
              <RefreshCw size={14} strokeWidth={1.75} /> Thử lại
            </button>
          </div>
        )}

        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
            {Array.from({ length: 6 }).map((_, idx) => (
              <CardSkeleton key={idx} lines={4} />
            ))}
          </div>
        ) : filtered.length === 0 ? (
          <div className="card-paper p-10 text-center space-y-2">
            <FlaskConical size={28} strokeWidth={1.5} className="mx-auto text-ink-muted" />
            <p className="font-heading text-[15px] font-semibold text-ink">
              Không tìm thấy phòng mô phỏng phù hợp
            </p>
            <p className="text-[13px] text-ink-muted">
              Thử đổi bộ lọc 8 môn học hoặc xóa từ khóa tìm kiếm.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
            {filtered.map((sim) => {
              const discMeta = DISCIPLINE_META[sim.discipline_code] || DISCIPLINE_META.PHYSICS;
              const simColor = getDisciplineColor(sim.discipline_code, isDark, sim.discipline_color || discMeta.color);
              const spec = getSimulationSpec(sim.sim_type);
              const sessions = practiceCounts[sim.sim_id] || 0;

              return (
                <article
                  key={sim.sim_id}
                  style={{ '--card-accent': simColor }}
                  className="card-tactile card-interactive overflow-hidden flex flex-col"
                >
                  <Link to={`/simulations/${sim.sim_id}`} className="block">
                    <SimulationThumbnail simType={sim.sim_type} />
                  </Link>

                  <div className="p-4 flex-1 flex flex-col justify-between gap-4">
                    <div className="space-y-2">
                      <div className="flex items-center justify-between gap-2 text-[11.5px]">
                        <span className="inline-flex items-center gap-1.5 font-semibold text-ink-secondary">
                          <span
                            className="w-2.5 h-2.5 rounded-full"
                            style={{ backgroundColor: simColor }}
                          />
                          <span>{sim.discipline_name || discMeta.name}</span>
                          {sim.grade_level && (
                            <span className="text-ink-muted font-normal">• Khối {sim.grade_level}</span>
                          )}
                        </span>

                        {sessions > 0 && (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-success-soft text-success font-semibold tabular-nums">
                            <CheckCircle2 size={12} strokeWidth={1.75} />
                            <span>{sessions} phiên</span>
                          </span>
                        )}
                      </div>

                      <Link
                        to={`/simulations/${sim.sim_id}`}
                        className="block font-heading text-[15px] font-bold text-ink hover:text-primary leading-snug"
                      >
                        {sim.title}
                      </Link>

                      <p className="text-[12.5px] text-ink-secondary leading-relaxed line-clamp-2">
                        {spec.tagline}
                      </p>
                    </div>

                    <div className="pt-3 border-t border-bordersubtle flex items-center justify-between gap-2">
                      <span className="inline-flex items-center gap-1.5 text-[12px] text-ink-muted tabular-nums">
                        <Target size={13} strokeWidth={1.75} />
                        <span>{spec.missions.length} nhiệm vụ Lab</span>
                      </span>

                      <Link
                        to={`/simulations/${sim.sim_id}`}
                        className="btn-tactile-primary px-3.5 py-1.5 text-[12.5px]"
                      >
                        <span>Vào phòng Lab</span>
                        <ArrowRight size={14} strokeWidth={2.1} />
                      </Link>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </div>
    </AppShell>
  );
}
