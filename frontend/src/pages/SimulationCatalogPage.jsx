import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  FlaskConical,
  RefreshCw,
  Search,
  Target,
} from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import SimulationThumbnail from '../components/Simulations/SimulationThumbnail';
import { getSimulationSpec } from '../components/Simulations/simulationRegistry';
import { CardSkeleton } from '../components/UI/Skeleton';
import { SUBJECT_META } from '../constants/stemConstants';
import api from '../services/api';

const FILTER_PILLS = [
  { code: 'ALL', label: 'Tất cả' },
  { code: 'SCI', label: 'S • Khoa học' },
  { code: 'TECH', label: 'T • Công nghệ' },
  { code: 'ENG', label: 'E • Kỹ thuật' },
  { code: 'MATH', label: 'M • Toán học' },
];

export default function SimulationCatalogPage() {
  const [simulations, setSimulations] = useState([]);
  const [practiceCounts, setPracticeCounts] = useState({});
  const [activePillar, setActivePillar] = useState('ALL');
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadCatalog = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [simRes, myRes] = await Promise.all([
        api.get('/simulations'),
        api.get('/simulations/interactions/me').catch(() => ({ data: [] })),
      ]);
      setSimulations(Array.isArray(simRes.data) ? simRes.data : []);
      const counts = {};
      (Array.isArray(myRes.data) ? myRes.data : []).forEach((row) => {
        counts[row.sim_id] = (counts[row.sim_id] || 0) + 1;
      });
      setPracticeCounts(counts);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không tải được danh sách 12 phòng thí nghiệm ảo.');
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
    return simulations.filter((sim) => {
      if (activePillar !== 'ALL' && sim.subject_code !== activePillar) return false;
      if (!q) return true;
      const spec = getSimulationSpec(sim.sim_type);
      const hay = `${sim.title} ${sim.topic_title} ${sim.lesson_title} ${spec.tagline}`.toLowerCase();
      return hay.includes(q);
    });
  }, [simulations, activePillar, searchQuery]);

  const totalPracticedLabs = Object.keys(practiceCounts).length;

  return (
    <AppShell title="Phòng Thí nghiệm Ảo STEM">
      <div className="space-y-6">
        {/* Thanh lọc 5 nhóm trụ cột & ô tìm kiếm gọn trong một hàng */}
        <section className="flex flex-col lg:flex-row lg:items-center justify-between gap-3 pb-4 border-b border-borderline">
          <div className="flex flex-wrap items-center gap-2">
            {FILTER_PILLS.map((pill) => {
              const active = activePillar === pill.code;
              const count = countsByPillar[pill.code] ?? 0;
              return (
                <button
                  key={pill.code}
                  type="button"
                  onClick={() => setActivePillar(pill.code)}
                  className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[12.5px] font-semibold border transition duration-150 tabular-nums ${
                    active
                      ? 'bg-primary-solid text-white border-transparent'
                      : 'bg-surface text-ink-secondary border-borderline hover:text-ink hover:bg-subtle'
                  }`}
                >
                  <span>{pill.label}</span>
                  <span
                    className={`text-[11px] font-mono ${
                      active ? 'text-white/80' : 'text-ink-muted'
                    }`}
                  >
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
                placeholder="Tìm thí nghiệm, thuật toán..."
                className="w-full pl-9 pr-3 py-1.5 rounded-lg border border-borderline bg-surface text-[13px] text-ink"
              />
            </div>
          </div>
        </section>

        {error && (
          <div className="p-4 rounded-lg bg-danger-soft border border-red-300 dark:border-red-800 flex items-center justify-between gap-3">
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
          <div className="bg-surface border border-borderline rounded-lg p-10 text-center space-y-2">
            <FlaskConical size={28} strokeWidth={1.5} className="mx-auto text-ink-muted" />
            <p className="font-heading text-[15px] font-semibold text-ink">
              Không tìm thấy phòng mô phỏng phù hợp
            </p>
            <p className="text-[13px] text-ink-muted">
              Thử đổi bộ lọc phân môn S–T–E–M hoặc xóa từ khóa tìm kiếm.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
            {filtered.map((sim) => {
              const subMeta = SUBJECT_META[sim.subject_code] || SUBJECT_META.SCI;
              const spec = getSimulationSpec(sim.sim_type);
              const sessions = practiceCounts[sim.sim_id] || 0;

              return (
                <article
                  key={sim.sim_id}
                  className="bg-surface border border-borderline hover:border-ink-muted/60 rounded-lg overflow-hidden flex flex-col transition duration-150"
                >
                  <Link to={`/simulations/${sim.sim_id}`} className="block">
                    <SimulationThumbnail simType={sim.sim_type} />
                  </Link>

                  <div className="p-4 flex-1 flex flex-col justify-between gap-4">
                    <div className="space-y-2">
                      <div className="flex items-center justify-between gap-2 text-[11.5px]">
                        <span className="inline-flex items-center gap-1.5 font-semibold text-ink-secondary">
                          <span
                            className="w-2 h-2 rounded-full"
                            style={{ backgroundColor: subMeta.accentVar }}
                          />
                          <span>{sim.subject_code}</span>
                          {sim.grade_level && (
                            <span className="text-ink-muted font-normal">• Khối {sim.grade_level}</span>
                          )}
                        </span>

                        {sessions > 0 && (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-accent-soft text-accent font-semibold tabular-nums">
                            <CheckCircle2 size={12} strokeWidth={1.75} />
                            <span>Đã thực hành ({sessions})</span>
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
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-primary-solid hover:bg-primary-solidhover text-white text-[12.5px] font-semibold transition duration-150"
                      >
                        <span>Vào phòng thí nghiệm</span>
                        <ArrowRight size={14} strokeWidth={1.75} />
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
