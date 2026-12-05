import React, { useCallback, useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  Circle,
  ClipboardCheck,
  Clock,
  FlaskConical,
  Play,
  RefreshCw,
} from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import DisciplineArt from '../components/UI/DisciplineArt';
import { CardSkeleton } from '../components/UI/Skeleton';
import { useAuth } from '../context/AuthContext';
import { DIFFICULTY_META, getEducationLevel } from '../constants/stemConstants';
import api from '../services/api';

export default function LearningPathPage() {
  const { user } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const selectedDisc = searchParams.get('discipline') || '';

  const [data, setData] = useState(null);
  const [selectedNodeId, setSelectedNodeId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadPath = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const params = selectedDisc ? { discipline_code: selectedDisc } : {};
      const res = await api.get('/student/learning-path', { params });
      setData(res.data);
      const nodes = res.data?.nodes || [];
      const rec = nodes.find((n) => n.status === 'RECOMMENDED') || nodes[0] || null;
      setSelectedNodeId(rec ? rec.lesson_id : null);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không tải được Bản đồ Lộ trình Kỹ năng.');
    } finally {
      setLoading(false);
    }
  }, [selectedDisc]);

  useEffect(() => {
    loadPath();
    // Tự làm mới thứ tự trạm kỹ năng ngay khi học sinh đổi khối lớp
  }, [loadPath, user?.grade_level]);

  const handleSelectDiscipline = (code) => {
    if (!code) {
      setSearchParams({});
    } else {
      setSearchParams({ discipline: code });
    }
  };

  const nodes = data?.nodes || [];
  const activeNode = nodes.find((n) => n.lesson_id === selectedNodeId) || nodes[0] || null;

  return (
    <AppShell title="Cây Lộ trình Kỹ năng STEM">
      <div className="space-y-6">
        {/* Thanh lọc 8 Môn học Chuyên sâu kèm tiến độ từng môn */}
        <section className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-heading text-[17px] font-bold text-ink">
                Chọn môn học để xem tuyến trạm kỹ năng
              </h2>
              <p className="text-[12.5px] text-ink-secondary">
                Mỗi trạm kết nối: Lý thuyết 5E → Phòng Thí nghiệm Canvas → Bài Kiểm tra
                {user?.grade_level
                  ? ` • Đang ưu tiên Lớp ${user.grade_level} (${getEducationLevel(user.grade_level)})`
                  : ''}
              </p>
            </div>
            {data && (
              <div className="text-[12.5px] font-semibold text-ink tabular-nums bg-surface border border-borderline rounded-[10px] px-3.5 py-1.5">
                Tiến độ tuyến đang xem:{' '}
                <span className="text-success">
                  {data.completed_count}/{data.total_count} trạm ({data.completion_pct}%)
                </span>
              </div>
            )}
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => handleSelectDiscipline('')}
              className={`px-3 py-2 rounded-[10px] border text-[12.5px] font-semibold transition duration-150 ${
                !selectedDisc
                  ? 'bg-primary-solid text-white border-transparent'
                  : 'bg-surface text-ink-secondary border-borderline hover:text-ink hover:bg-subtle'
              }`}
            >
              Toàn bộ 8 môn ({data?.disciplines?.reduce((a, d) => a + d.lesson_count, 0) || 16})
            </button>
            {(data?.disciplines || []).map((disc) => {
              const active = selectedDisc === disc.code;
              return (
                <button
                  key={disc.code}
                  type="button"
                  onClick={() => handleSelectDiscipline(disc.code)}
                  className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-[10px] border text-[12.5px] font-semibold transition duration-150 ${
                    active
                      ? 'bg-primary-soft text-primary border-primary'
                      : 'bg-surface text-ink-secondary border-borderline hover:text-ink hover:bg-subtle'
                  }`}
                >
                  <DisciplineArt code={disc.code} color={disc.accent_color} size={20} />
                  <span>{disc.name}</span>
                  <span className="text-[11px] font-mono text-ink-muted tabular-nums">
                    {disc.completed_lessons}/{disc.lesson_count}
                  </span>
                </button>
              );
            })}
          </div>
        </section>

        {error && (
          <div className="p-4 rounded-[10px] bg-danger-soft border border-red-300 dark:border-red-800 flex items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-[13px] font-medium text-danger">
              <AlertCircle size={17} strokeWidth={1.75} />
              <span>{error}</span>
            </div>
            <button
              type="button"
              onClick={loadPath}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-surface border border-borderline text-[12px] font-semibold text-ink hover:bg-subtle"
            >
              <RefreshCw size={14} strokeWidth={1.75} /> Thử lại
            </button>
          </div>
        )}

        {loading ? (
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
            <div className="xl:col-span-7 space-y-3">
              <CardSkeleton lines={3} />
              <CardSkeleton lines={3} />
              <CardSkeleton lines={3} />
            </div>
            <div className="xl:col-span-5">
              <CardSkeleton lines={6} />
            </div>
          </div>
        ) : (
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
            {/* CỘT TRÁI (7/12): Tuyến trạm Kỹ năng tương tác có đường ray SVG sạch sẽ */}
            <section className="xl:col-span-7 card-paper p-5 md:p-6">
              <div className="flex items-center justify-between pb-4 mb-4 border-b border-bordersubtle">
                <p className="font-heading text-[14.5px] font-bold text-ink">
                  Bản đồ Tuyến trạm ({nodes.length} trạm)
                </p>
                <div className="flex items-center gap-3 text-[11.5px] text-ink-muted">
                  <span className="inline-flex items-center gap-1">
                    <span className="w-2.5 h-2.5 rounded-full bg-success" /> Hoàn thành
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <span className="w-2.5 h-2.5 rounded-full bg-accent" /> Khuyến nghị
                  </span>
                </div>
              </div>

              <div className="relative pl-10 space-y-3.5">
                {/* Đường ray SVG dọc kết nối các trạm */}
                <svg
                  aria-hidden="true"
                  className="absolute left-[15px] top-4 bottom-4 w-1 h-[calc(100%-32px)] overflow-visible pointer-events-none"
                >
                  <line
                    x1="2"
                    y1="0"
                    x2="2"
                    y2="100%"
                    stroke="var(--border-default)"
                    strokeWidth="2.5"
                    strokeDasharray="6 5"
                  />
                </svg>

                {nodes.map((node) => {
                  const isSelected = activeNode?.lesson_id === node.lesson_id;
                  const isDone = node.status === 'COMPLETED';
                  const isRec = node.status === 'RECOMMENDED';

                  return (
                    <div key={node.lesson_id} className="relative">
                      {/* Nút trạm tròn nằm trên đường ray */}
                      <span
                        aria-hidden="true"
                        className={`absolute -left-10 top-4 w-8 h-8 rounded-full border-2 flex items-center justify-center font-mono text-[11px] font-bold ${
                          isDone
                            ? 'bg-success text-white border-success'
                            : isRec
                            ? 'bg-accent text-white border-accent'
                            : 'bg-surface text-ink-muted border-borderline'
                        }`}
                      >
                        {isDone ? (
                          <CheckCircle2 size={16} strokeWidth={2} />
                        ) : isRec ? (
                          <Play size={13} strokeWidth={2.2} fill="currentColor" />
                        ) : (
                          node.order
                        )}
                      </span>

                      <button
                        type="button"
                        onClick={() => setSelectedNodeId(node.lesson_id)}
                        className={`w-full text-left p-4 rounded-[10px] border transition duration-150 ${
                          isSelected
                            ? 'bg-primary-soft/70 border-primary shadow-sm'
                            : isRec
                            ? 'bg-accent-soft/50 border-accent/60 hover:bg-accent-soft'
                            : 'bg-surface border-borderline hover:bg-subtle/60'
                        }`}
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                          <div className="flex items-center gap-2 text-[11.5px]">
                            <span
                              className="w-2 h-2 rounded-full"
                              style={{ backgroundColor: node.discipline_color }}
                            />
                            <span className="font-semibold text-ink-secondary">
                              {node.discipline_name}
                            </span>
                            <span className="text-ink-muted tabular-nums">• Khối {node.grade_level}</span>
                            {node.is_current_grade && (
                              <span className="px-1.5 py-0.5 rounded bg-primary-soft text-primary text-[10.5px] font-semibold">
                                Đúng lớp
                              </span>
                            )}
                          </div>

                          {isRec && (
                            <span className="px-2 py-0.5 rounded-full bg-accent text-white text-[10.5px] font-bold">
                              Bắt đầu ngay
                            </span>
                          )}
                          {isDone && (
                            <span className="text-[11px] font-semibold text-success">
                              Đã hoàn thành
                            </span>
                          )}
                        </div>

                        <p className="font-heading text-[14px] font-bold text-ink leading-snug">
                          {node.lesson_title}
                        </p>

                        <div className="mt-2 flex flex-wrap items-center gap-3 text-[11.5px] text-ink-muted">
                          <span className="inline-flex items-center gap-1">
                            <BookOpen size={12.5} strokeWidth={1.75} />
                            Bài 5E ({node.duration_min}p)
                          </span>
                          {node.sim_id && (
                            <span
                              className={`inline-flex items-center gap-1 ${
                                node.sim_practiced ? 'text-success font-medium' : ''
                              }`}
                            >
                              <FlaskConical size={12.5} strokeWidth={1.75} />
                              Phòng Lab {node.sim_practiced ? '✓' : ''}
                            </span>
                          )}
                          {node.quiz_id && (
                            <span
                              className={`inline-flex items-center gap-1 ${
                                node.best_quiz_score != null ? 'text-primary font-medium' : ''
                              }`}
                            >
                              <ClipboardCheck size={12.5} strokeWidth={1.75} />
                              {node.best_quiz_score != null
                                ? `Điểm cao nhất: ${node.best_quiz_score}/10`
                                : 'Bài kiểm tra'}
                            </span>
                          )}
                        </div>
                      </button>
                    </div>
                  );
                })}
              </div>
            </section>

            {/* CỘT PHẢI (5/12): Bảng chi tiết trạm đang chọn */}
            <aside className="xl:col-span-5 xl:sticky xl:top-20 card-paper p-5 md:p-6 space-y-5">
              {activeNode ? (
                <>
                  <div className="flex items-start gap-3.5 pb-4 border-b border-bordersubtle">
                    <div className="p-2.5 rounded-[10px] bg-subtle border border-borderline">
                      <DisciplineArt
                        code={activeNode.discipline_code}
                        color={activeNode.discipline_color}
                        size={34}
                      />
                    </div>
                    <div className="min-w-0 space-y-1">
                      <div className="flex flex-wrap items-center gap-2 text-[11.5px]">
                        <span className="font-semibold text-primary">{activeNode.discipline_name}</span>
                        <span className="text-ink-muted">• Khối {activeNode.grade_level}</span>
                        <span
                          className={`px-2 py-0.5 rounded-full text-[10.5px] font-semibold border ${
                            (DIFFICULTY_META[activeNode.difficulty] || DIFFICULTY_META.MEDIUM)
                              .badgeClass
                          }`}
                        >
                          {(DIFFICULTY_META[activeNode.difficulty] || DIFFICULTY_META.MEDIUM).label}
                        </span>
                      </div>
                      <h3 className="font-heading text-[16.5px] font-bold text-ink leading-snug">
                        {activeNode.lesson_title}
                      </h3>
                      <p className="text-[12px] text-ink-muted flex items-center gap-1.5">
                        <Clock size={12.5} strokeWidth={1.75} />
                        <span>Thời lượng ước tính: {activeNode.duration_min} phút</span>
                      </p>
                    </div>
                  </div>

                  {activeNode.learning_goal && (
                    <div className="space-y-1">
                      <p className="text-[11.5px] font-bold uppercase tracking-wide text-ink-muted">
                        Mục tiêu trọng tâm trạm học
                      </p>
                      <p className="text-[13.5px] text-ink-secondary leading-relaxed">
                        {activeNode.learning_goal}
                      </p>
                    </div>
                  )}

                  {/* 3 bước hoàn thành trạm */}
                  <div className="space-y-2">
                    <p className="text-[11.5px] font-bold uppercase tracking-wide text-ink-muted">
                      Chuỗi hoạt động trong trạm
                    </p>
                    <div className="divide-y divide-bordersubtle border border-borderline rounded-[10px] overflow-hidden">
                      <div className="px-3.5 py-2.5 bg-surface flex items-center justify-between text-[13px]">
                        <span className="inline-flex items-center gap-2 font-medium text-ink">
                          {activeNode.is_completed ? (
                            <CheckCircle2 size={15} className="text-success" />
                          ) : (
                            <Circle size={15} className="text-ink-muted" />
                          )}
                          <span>1. Lý thuyết 5E & Ghi chú Cornell</span>
                        </span>
                        <span className="text-[11.5px] font-mono text-ink-muted">+30 XP</span>
                      </div>
                      {activeNode.sim_id && (
                        <div className="px-3.5 py-2.5 bg-surface flex items-center justify-between text-[13px]">
                          <span className="inline-flex items-center gap-2 font-medium text-ink">
                            {activeNode.sim_practiced ? (
                              <CheckCircle2 size={15} className="text-success" />
                            ) : (
                              <Circle size={15} className="text-ink-muted" />
                            )}
                            <span>2. Thực hành: {activeNode.sim_title}</span>
                          </span>
                          <span className="text-[11.5px] font-mono text-ink-muted">+25 XP</span>
                        </div>
                      )}
                      {activeNode.quiz_id && (
                        <div className="px-3.5 py-2.5 bg-surface flex items-center justify-between text-[13px]">
                          <span className="inline-flex items-center gap-2 font-medium text-ink">
                            {activeNode.best_quiz_score != null ? (
                              <CheckCircle2 size={15} className="text-success" />
                            ) : (
                              <Circle size={15} className="text-ink-muted" />
                            )}
                            <span>3. Đề kiểm tra & Đánh giá AI</span>
                          </span>
                          <span className="text-[11.5px] font-mono text-ink-muted">+40 XP</span>
                        </div>
                      )}
                    </div>
                  </div>

                  {/* 3 nút mở thẳng hành động */}
                  <div className="space-y-2.5 pt-1">
                    <Link
                      to={`/lessons/${activeNode.lesson_id}`}
                      className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[13.5px] font-semibold transition duration-150"
                    >
                      <BookOpen size={16} strokeWidth={1.75} />
                      <span>Đọc bài học 5E ngay</span>
                      <ArrowRight size={15} strokeWidth={1.75} />
                    </Link>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                      {activeNode.sim_id && (
                        <Link
                          to={`/simulations/${activeNode.sim_id}`}
                          className="inline-flex items-center justify-center gap-1.5 px-3.5 py-2 rounded-[10px] border border-borderline bg-subtle hover:bg-surface text-[12.5px] font-semibold text-ink transition duration-150"
                        >
                          <FlaskConical size={15} strokeWidth={1.75} className="text-accent" />
                          <span>Vào phòng thí nghiệm</span>
                        </Link>
                      )}
                      {activeNode.quiz_id && (
                        <Link
                          to={`/quizzes/${activeNode.quiz_id}/result-ai`}
                          className="inline-flex items-center justify-center gap-1.5 px-3.5 py-2 rounded-[10px] border border-borderline bg-subtle hover:bg-surface text-[12.5px] font-semibold text-ink transition duration-150"
                        >
                          <ClipboardCheck size={15} strokeWidth={1.75} className="text-primary" />
                          <span>Làm bài kiểm tra</span>
                        </Link>
                      )}
                    </div>
                  </div>
                </>
              ) : (
                <p className="text-[13px] text-ink-muted">Chọn một trạm bên trái để xem chi tiết.</p>
              )}
            </aside>
          </div>
        )}
      </div>
    </AppShell>
  );
}
