import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  Award,
  CheckCircle2,
  Clock,
  Compass,
  GraduationCap,
  Languages,
  MessageSquare,
  Mic,
  PenTool,
  RefreshCw,
  Search,
  Volume2,
} from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import PlacementCheckModal from '../components/English/PlacementCheckModal';
import SpeakingCoachPanel from '../components/English/SpeakingCoachPanel';
import WritingCoachPanel from '../components/English/WritingCoachPanel';
import PlayfulPageBanner from '../components/UI/PlayfulPageBanner';
import PageSkeleton from '../components/UI/PageSkeleton';
import EmptyStateCard from '../components/UI/EmptyStateCard';
import {
  getEnglishLessons,
  getEnglishOverview,
  updateEnglishPreferences,
} from '../services/api';

const K12_CLUSTERS = [
  { id: 'PRIMARY', label: 'Tiểu học (Pre-A1 → A1)', grades: [1, 2, 3, 4, 5] },
  { id: 'MIDDLE', label: 'THCS (A1+ → A2+)', grades: [6, 7, 8, 9] },
  { id: 'HIGH', label: 'THPT (B1 → B1+ Ôn thi TN)', grades: [10, 11, 12] },
];

const COMM_LEVELS = [
  {
    code: 'ZERO',
    cefr: 'Pre-A1',
    title: 'Cấp 0 — Mất gốc hoàn toàn',
    desc: 'Phiên âm IPA cơ bản, âm cuối và ghép câu 3 thành phần S + V + O.',
  },
  {
    code: 'BASIC',
    cefr: 'A1',
    title: 'Cấp 1 — Giao tiếp Sơ cấp',
    desc: 'Giới thiệu bản thân, gọi món, hỏi giá, hỏi đường và sinh hoạt hằng ngày.',
  },
  {
    code: 'CONVERSATIONAL',
    cefr: 'A2',
    title: 'Cấp 2 — Giao tiếp Ổn áp',
    desc: 'Hẹn lịch, hỏi lại lịch sự, xử lý tình huống học nhóm và công sở.',
  },
  {
    code: 'CONFIDENT',
    cefr: 'B1',
    title: 'Cấp 3 — Tự tin & Học thuật',
    desc: 'Trình bày quan điểm theo khung P-R-E, phỏng vấn và thuật ngữ STEM.',
  },
];

const CERT_CARDS = [
  {
    code: 'IELTS',
    name: 'IELTS Academic',
    targets: ['Band 5.0', 'Band 6.0', 'Band 6.5+'],
    desc: 'Reading Paraphrasing, True/False/Not Given, Writing Task 1–2 & Speaking.',
    color: '#1D4ED8',
  },
  {
    code: 'TOEIC',
    name: 'TOEIC Công sở',
    targets: ['Target 450', 'Target 600', 'Target 750+'],
    desc: 'Bẫy từ loại Part 5, đọc nhanh Email/Thông báo Part 7 và Listening công sở.',
    color: '#059669',
  },
  {
    code: 'VSTEP',
    name: 'VSTEP B1–B2 (VN)',
    targets: ['Bậc 3 (B1)', 'Bậc 4 (B2)'],
    desc: 'Chuẩn đầu ra đại học Việt Nam: viết Thư trang trọng/thân mật & bài luận.',
    color: '#EA580C',
  },
  {
    code: 'CAMBRIDGE',
    name: 'Cambridge (KET / PET)',
    targets: ['Starters–Flyers', 'KET (A2)', 'PET (B1)'],
    desc: 'Đọc biển báo, ghép câu tương đương và phản xạ Speaking thiếu nhi/thiếu niên.',
    color: '#BE123C',
  },
];

const CATEGORY_ICONS = {
  K12: GraduationCap,
  COMMUNICATION: MessageSquare,
  CERTIFICATE: Award,
};

const SPEAKING_DRILLS = {
  IPA_ZERO: [
    {
      tag: 'Âm ngắn/dài',
      en: 'I see a big ship near the beach.',
      ipa: '/aɪ siː ə bɪɡ ʃɪp nɪr ðə biːtʃ/',
      vi: 'Tôi nhìn thấy một con tàu lớn gần bãi biển.',
    },
    {
      tag: 'Ghép S-V-O',
      en: 'I study English every morning with my friends.',
      ipa: '/aɪ ˈstʌdi ˈɪŋɡlɪʃ ˈevri ˈmɔːrnɪŋ wɪð maɪ frendz/',
      vi: 'Tôi học Tiếng Anh mỗi buổi sáng cùng các bạn.',
    },
  ],
  DAILY: [
    {
      tag: 'Gọi món',
      en: "I'd like an iced milk coffee with less sugar, please.",
      ipa: '/aɪd laɪk ən aɪst mɪlk ˈkɔːfi wɪð les ˈʃʊɡər pliːz/',
      vi: 'Cho tôi một ly cà phê sữa đá ít đường nhé.',
    },
    {
      tag: 'Đổi lịch',
      en: 'Could we reschedule our project meeting to Thursday afternoon?',
      ipa: '/kʊd wiː ˌriːˈskedʒuːl aʊər ˈprɑːdʒekt ˈmiːtɪŋ tuː ˈθɜːrzdeɪ ˌæftərˈnuːn/',
      vi: 'Chúng ta dời lịch họp dự án sang chiều Thứ Năm được không?',
    },
  ],
  CERT: [
    {
      tag: 'IELTS Speaking',
      en: 'From my perspective, interactive simulations help students understand physics much better.',
      ipa: '/frʌm maɪ pərˈspektɪv ˌɪntərˈæktɪv ˌsɪmjuˈleɪʃnz help ˈstuːdnts ˌʌndərˈstænd ˈfɪzɪks mʌtʃ ˈbetər/',
      vi: 'Theo góc nhìn của tôi, mô phỏng tương tác giúp học sinh hiểu Vật lý tốt hơn nhiều.',
    },
    {
      tag: 'VSTEP B1-B2',
      en: 'Although technology saves time, we should still practice critical thinking daily.',
      ipa: '/ɔːlˈðoʊ tekˈnɑːlədʒi seɪvz taɪm wiː ʃʊd stɪl ˈpræktɪs ˈkrɪtɪkl ˈθɪŋkɪŋ ˈdeɪli/',
      vi: 'Mặc dù công nghệ tiết kiệm thời gian, ta vẫn nên rèn tư duy phản biện hằng ngày.',
    },
  ],
};

export default function EnglishStudioPage() {
  const [overview, setOverview] = useState(null);
  const [lessons, setLessons] = useState([]);
  const [category, setCategory] = useState('K12');
  const [selectedGrade, setSelectedGrade] = useState(8);
  const [showAllGrades, setShowAllGrades] = useState(false);
  const [commLevel, setCommLevel] = useState('ZERO');
  const [showAllComm, setShowAllComm] = useState(true);
  const [targetCert, setTargetCert] = useState('IELTS');
  const [showAllCerts, setShowAllCerts] = useState(true);
  const [certGoalByCode, setCertGoalByCode] = useState({
    IELTS: 'Band 6.0',
    TOEIC: 'Target 600',
    VSTEP: 'Bậc 3 (B1)',
    CAMBRIDGE: 'KET (A2)',
  });
  const [searchQuery, setSearchQuery] = useState('');
  const [placementOpen, setPlacementOpen] = useState(false);
  const [speakingOpen, setSpeakingOpen] = useState(false);
  const [speakingGroup, setSpeakingGroup] = useState('IPA_ZERO');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Tải tổng quan & khôi phục cấu hình trình độ cá nhân đã lưu trên SQLite
  const loadOverview = useCallback(async () => {
    try {
      const ov = await getEnglishOverview();
      setOverview(ov);
      if (ov?.prefs) {
        setCategory(ov.prefs.selected_category || 'K12');
        setSelectedGrade(Number(ov.prefs.k12_grade) || 8);
        setCommLevel(ov.prefs.comm_level || 'ZERO');
        setTargetCert(ov.prefs.target_cert || 'IELTS');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Không tải được dữ liệu English Studio.');
    }
  }, []);

  useEffect(() => {
    loadOverview();
  }, [loadOverview]);

  // Tải danh sách bài học theo đúng phân hệ & trình độ đang chọn
  const loadLessons = useCallback(async () => {
    if (category === 'WRITING') {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError('');
    try {
      const params = { category };
      if (category === 'K12' && !showAllGrades && selectedGrade) {
        params.grade_number = selectedGrade;
      }
      if (category === 'COMMUNICATION' && !showAllComm && commLevel) {
        params.level_code = commLevel;
      }
      if (category === 'CERTIFICATE' && !showAllCerts && targetCert) {
        params.cert_code = targetCert;
      }
      if (searchQuery.trim()) {
        params.q = searchQuery.trim();
      }
      const data = await getEnglishLessons(params);
      setLessons(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không tải được danh sách bài học Tiếng Anh.');
    } finally {
      setLoading(false);
    }
  }, [category, selectedGrade, showAllGrades, commLevel, showAllComm, targetCert, showAllCerts, searchQuery]);

  useEffect(() => {
    loadLessons();
  }, [loadLessons]);

  const persistPref = (patch) => {
    updateEnglishPreferences(patch).catch(() => {});
  };

  const handleSwitchCategory = (nextCat) => {
    setCategory(nextCat);
    if (nextCat !== 'WRITING') {
      persistPref({ selected_category: nextCat });
    }
  };

  const handleSelectGrade = (g) => {
    setSelectedGrade(g);
    setShowAllGrades(false);
    persistPref({ selected_category: 'K12', k12_grade: g });
  };

  const handleSelectCommLevel = (lv) => {
    setCommLevel(lv);
    setShowAllComm(false);
    persistPref({ selected_category: 'COMMUNICATION', comm_level: lv });
  };

  const handleSelectCert = (code) => {
    setTargetCert(code);
    setShowAllCerts(false);
    persistPref({ selected_category: 'CERTIFICATE', target_cert: code });
  };

  const handlePlacementApplied = (prefs) => {
    if (!prefs) return;
    setCategory(prefs.selected_category || 'COMMUNICATION');
    if (prefs.comm_level) {
      setCommLevel(prefs.comm_level);
      setShowAllComm(false);
    }
    if (prefs.k12_grade) setSelectedGrade(Number(prefs.k12_grade));
    if (prefs.target_cert) setTargetCert(prefs.target_cert);
    loadOverview();
  };

  const tracks = useMemo(() => overview?.tracks || [], [overview]);
  const summary = overview?.summary || { total_lessons: 20, completed_lessons: 0, progress_pct: 0 };

  return (
    <AppShell
      title="Tiếng Anh & Chứng chỉ (Lớp 1–12 • Giao tiếp • IELTS/TOEIC/VSTEP)"
      actions={
        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={() => setSpeakingOpen((v) => !v)}
            className={
              speakingOpen
                ? 'btn-tactile-primary px-4 py-2 text-[12.5px]'
                : 'btn-tactile-secondary px-4 py-2 text-[12.5px] text-primary'
            }
          >
            <Mic size={15} strokeWidth={2.1} />
            <span>{speakingOpen ? 'Thu gọn Phòng Luyện Nói' : 'Phòng Luyện Nói'}</span>
          </button>
          <button
            type="button"
            onClick={() => handleSwitchCategory(category === 'WRITING' ? 'K12' : 'WRITING')}
            className={
              category === 'WRITING'
                ? 'btn-tactile-primary px-4 py-2 text-[12.5px]'
                : 'btn-tactile-secondary px-4 py-2 text-[12.5px] text-ink'
            }
          >
            <PenTool size={15} strokeWidth={2.1} />
            <span>Luyện Viết AI (Writing)</span>
          </button>
          <button
            type="button"
            onClick={() => setPlacementOpen(true)}
            className="btn-tactile-accent px-4 py-2 text-[12.5px]"
          >
            <Compass size={15} strokeWidth={2.1} />
            <span>Kiểm tra trình độ (2 phút)</span>
          </button>
        </div>
      }
    >
      <div className="space-y-6">
        {/* Khối tiêu đề Tactile & tiến độ tổng quan */}
        <PlayfulPageBanner
          icon={Languages}
          tone="accent"
          badge="English Studio • 3 Lộ trình chuẩn Việt Nam • Phát âm US / UK"
          title="Học từ mất gốc đến giao tiếp & luyện thi chứng chỉ"
          subtitle="Từ vựng IPA + phát âm US/UK, luyện nói chấm phát âm từng từ, hội thoại song ngữ và bài tập tự chấm."
          mascotMood="wave"
          actions={
            <div className="px-4 py-2.5 rounded-[12px] bg-subtle border-2 border-borderline tabular-nums">
              <p className="text-[10.5px] font-heading font-extrabold uppercase tracking-wide text-ink-muted">
                Tiến độ Tiếng Anh
              </p>
              <p className="font-heading text-[19px] font-extrabold text-ink leading-tight">
                {summary.completed_lessons}/{summary.total_lessons}{' '}
                <span className="text-[13px] font-bold text-accent">bài ({summary.progress_pct}%)</span>
              </p>
            </div>
          }
        />

        {/* Phòng Luyện Nói chấm phát âm từng từ (mở nhanh ngay trên English Studio) */}
        {speakingOpen && (
          <section className="card-paper p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-bordersubtle">
              <div className="flex items-center gap-2">
                <Mic size={17} strokeWidth={1.75} className="text-accent" />
                <div>
                  <h3 className="font-heading text-[15.5px] font-bold text-ink">
                    Phòng Luyện Nói &amp; Chấm Phát âm Từng Từ
                  </h3>
                  <p className="text-[12px] text-ink-secondary">
                    Chọn nhóm câu theo mục tiêu rồi bấm Micro đọc to — tô xanh/vàng/đỏ từng từ và cộng +15 XP khi đạt ≥ 75%.
                  </p>
                </div>
              </div>
              <div className="inline-flex p-0.5 rounded-[10px] bg-subtle border border-borderline">
                {[
                  { id: 'IPA_ZERO', label: 'Mất gốc IPA' },
                  { id: 'DAILY', label: 'Giao tiếp đời sống' },
                  { id: 'CERT', label: 'IELTS / VSTEP' },
                ].map((grp) => (
                  <button
                    key={grp.id}
                    type="button"
                    onClick={() => setSpeakingGroup(grp.id)}
                    className={`px-2.5 py-1 rounded-lg text-[12px] font-semibold transition duration-150 ${
                      speakingGroup === grp.id
                        ? 'bg-surface text-primary shadow-sm'
                        : 'text-ink-secondary hover:text-ink'
                    }`}
                  >
                    {grp.label}
                  </button>
                ))}
              </div>
            </div>

            <SpeakingCoachPanel
              prompts={SPEAKING_DRILLS[speakingGroup] || SPEAKING_DRILLS.IPA_ZERO}
              accent={overview?.prefs?.accent || 'en-US'}
            />
          </section>
        )}

        {/* Thanh 4 phân hệ chính (3 lộ trình bài học + Tab Luyện Viết AI 4 tiêu chí) */}
        <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3.5">
          {(tracks.length > 0
            ? tracks
            : [
                { category: 'K12', name: 'Phổ thông Lớp 1–12', tagline: 'GDPT 2018 từ Pre-A1 đến B1+', accent_color: '#1D4ED8', completed_lessons: 0, total_lessons: 14, progress_pct: 0 },
                { category: 'COMMUNICATION', name: 'Mất gốc → Giao tiếp', tagline: '4 nấc từ IPA đến phản xạ tự tin', accent_color: '#059669', completed_lessons: 0, total_lessons: 8, progress_pct: 0 },
                { category: 'CERTIFICATE', name: 'Chứng chỉ & Bằng cấp', tagline: 'IELTS, TOEIC, VSTEP, Cambridge', accent_color: '#EA580C', completed_lessons: 0, total_lessons: 8, progress_pct: 0 },
              ]
          ).map((tr) => {
            const active = category === tr.category;
            const IconComp = CATEGORY_ICONS[tr.category] || Languages;
            return (
              <button
                key={tr.category}
                type="button"
                onClick={() => handleSwitchCategory(tr.category)}
                style={{ '--card-accent': tr.accent_color }}
                className={`text-left card-tactile card-interactive p-4 flex flex-col justify-between gap-3 ${
                  active ? 'border-primary border-b-primary bg-primary-soft/35' : ''
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <span
                    className="w-9 h-9 rounded-lg flex items-center justify-center text-white shrink-0"
                    style={{ backgroundColor: tr.accent_color }}
                  >
                    <IconComp size={18} strokeWidth={1.75} />
                  </span>
                  <span className="px-2 py-0.5 rounded-full bg-subtle border border-bordersubtle text-[11.5px] font-semibold text-ink-secondary tabular-nums">
                    {tr.completed_lessons}/{tr.total_lessons} bài
                  </span>
                </div>
                <div className="space-y-1">
                  <p className="font-heading text-[15.5px] font-bold text-ink">{tr.name}</p>
                  <p className="text-[12.5px] text-ink-secondary leading-snug">{tr.tagline}</p>
                </div>
                <div className="h-1 w-full rounded-full bg-subtle overflow-hidden">
                  <div
                    className="h-full rounded-full transition-all duration-200"
                    style={{
                      width: `${tr.progress_pct > 0 ? Math.max(8, tr.progress_pct) : 0}%`,
                      backgroundColor: tr.accent_color,
                    }}
                  />
                </div>
              </button>
            );
          })}

          {/* Thẻ Tab thứ 4: Luyện Viết AI 4 tiêu chí */}
          <button
            type="button"
            onClick={() => handleSwitchCategory('WRITING')}
            style={{ '--card-accent': '#0284C7' }}
            className={`text-left card-tactile card-interactive p-4 flex flex-col justify-between gap-3 ${
              category === 'WRITING' ? 'border-primary border-b-primary bg-primary-soft/35' : ''
            }`}
          >
            <div className="flex items-start justify-between gap-2">
              <span className="w-9 h-9 rounded-lg flex items-center justify-center text-white shrink-0 bg-sky-600">
                <PenTool size={18} strokeWidth={1.75} />
              </span>
              <span className="px-2 py-0.5 rounded-full bg-success-soft border border-emerald-400/60 text-[11px] font-heading font-extrabold text-success">
                AI 4 Tiêu chí
              </span>
            </div>
            <div className="space-y-1">
              <p className="font-heading text-[15.5px] font-bold text-ink">Luyện Viết AI (Writing)</p>
              <p className="text-[12.5px] text-ink-secondary leading-snug">
                Chấm bài IELTS, VSTEP &amp; THPT 4 tiêu chí, bắt lỗi người Việt &amp; đoạn mẫu nâng cấp.
              </p>
            </div>
            <div className="h-1 w-full rounded-full bg-sky-600/30 overflow-hidden">
              <div className="h-full w-full rounded-full bg-sky-600" />
            </div>
          </button>
        </section>

        {category === 'WRITING' ? (
          <WritingCoachPanel />
        ) : (
        <>
        {/* BỘ ĐIỀU CHỈNH TRÌNH ĐỘ THEO PHÂN HỆ ĐANG CHỌN */}
        <section className="card-paper p-4 md:p-5 space-y-4">
          {category === 'K12' && (
            <div className="space-y-3.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="font-heading text-[15px] font-bold text-ink">
                    Chọn đúng Khối lớp Phổ thông (Lớp 1 đến Lớp 12)
                  </h3>
                  <p className="text-[12px] text-ink-secondary">
                    Bám sát GDPT 2018 (Global Success / i-Learn Smart World / Friends Global) — tự nhớ lớp đã chọn.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setShowAllGrades((v) => !v)}
                  className={`px-3 py-1.5 rounded-[10px] border text-[12px] font-semibold transition duration-150 ${
                    showAllGrades
                      ? 'bg-primary-solid text-white border-primary-solid'
                      : 'bg-surface text-primary border-primary/40 hover:bg-primary-soft'
                  }`}
                >
                  {showAllGrades ? `Đang xem cả 12 lớp • Lọc Lớp ${selectedGrade}` : 'Xem tất cả 12 lớp'}
                </button>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-3 gap-3">
                {K12_CLUSTERS.map((cluster) => (
                  <div key={cluster.id} className="p-3 rounded-[10px] bg-subtle/60 border border-bordersubtle space-y-2">
                    <p className="text-[11.5px] font-bold text-ink-secondary">{cluster.label}</p>
                    <div className="grid grid-cols-4 sm:grid-cols-5 lg:grid-cols-5 gap-1.5">
                      {cluster.grades.map((g) => {
                        const active = !showAllGrades && selectedGrade === g;
                        return (
                          <button
                            key={g}
                            type="button"
                            onClick={() => handleSelectGrade(g)}
                            className={`py-1.5 px-1 rounded-lg border text-[12px] font-semibold tabular-nums transition duration-150 ${
                              active
                                ? 'bg-primary-solid text-white border-primary-solid'
                                : 'bg-surface text-ink border-borderline hover:border-primary hover:text-primary'
                            }`}
                          >
                            Lớp {g}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {category === 'COMMUNICATION' && (
            <div className="space-y-3.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="font-heading text-[15px] font-bold text-ink">
                    Điều chỉnh Trình độ: Từ Mất gốc đến Giao tiếp Tự tin (4 nấc)
                  </h3>
                  <p className="text-[12px] text-ink-secondary">
                    Bấm chọn mức phù hợp nhất với bạn — hoặc bấm nút &quot;Kiểm tra trình độ (2 phút)&quot; ở góc trên.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setShowAllComm((v) => !v)}
                  className={`px-3 py-1.5 rounded-[10px] border text-[12px] font-semibold transition duration-150 ${
                    showAllComm
                      ? 'bg-primary-solid text-white border-primary-solid'
                      : 'bg-surface text-primary border-primary/40 hover:bg-primary-soft'
                  }`}
                >
                  {showAllComm ? 'Đang xem đủ 4 cấp' : 'Xem đủ cả 4 cấp'}
                </button>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                {COMM_LEVELS.map((lv) => {
                  const active = !showAllComm && commLevel === lv.code;
                  return (
                    <button
                      key={lv.code}
                      type="button"
                      onClick={() => handleSelectCommLevel(lv.code)}
                      className={`text-left p-3.5 rounded-[10px] border transition duration-150 space-y-1.5 ${
                        active
                          ? 'bg-primary-soft border-primary'
                          : 'bg-subtle/50 border-borderline hover:bg-subtle hover:border-primary/40'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="px-2 py-0.5 rounded-full bg-surface border border-borderline text-[11px] font-mono font-bold text-primary">
                          {lv.cefr}
                        </span>
                        {commLevel === lv.code && (
                          <span className="text-[10.5px] font-bold text-success">Mức của bạn</span>
                        )}
                      </div>
                      <p className="font-heading text-[13.5px] font-bold text-ink leading-snug">{lv.title}</p>
                      <p className="text-[12px] text-ink-secondary leading-snug">{lv.desc}</p>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {category === 'CERTIFICATE' && (
            <div className="space-y-3.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="font-heading text-[15px] font-bold text-ink">
                    Chọn Chứng chỉ &amp; Mục tiêu Điểm số / Bậc năng lực
                  </h3>
                  <p className="text-[12px] text-ink-secondary">
                    Ôn đúng định dạng đề thi thực tế của 4 chứng chỉ phổ biến nhất tại Việt Nam.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setShowAllCerts((v) => !v)}
                  className={`px-3 py-1.5 rounded-[10px] border text-[12px] font-semibold transition duration-150 ${
                    showAllCerts
                      ? 'bg-primary-solid text-white border-primary-solid'
                      : 'bg-surface text-primary border-primary/40 hover:bg-primary-soft'
                  }`}
                >
                  {showAllCerts ? 'Đang xem cả 4 chứng chỉ' : 'Xem cả 4 chứng chỉ'}
                </button>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                {CERT_CARDS.map((cert) => {
                  const active = !showAllCerts && targetCert === cert.code;
                  return (
                    <div
                      key={cert.code}
                      className={`p-3.5 rounded-[10px] border transition duration-150 flex flex-col justify-between gap-3 ${
                        active
                          ? 'bg-primary-soft/60 border-primary'
                          : 'bg-subtle/50 border-borderline hover:border-primary/40'
                      }`}
                    >
                      <button
                        type="button"
                        onClick={() => handleSelectCert(cert.code)}
                        className="text-left space-y-1.5"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span
                            className="px-2 py-0.5 rounded-full text-white text-[11px] font-bold"
                            style={{ backgroundColor: cert.color }}
                          >
                            {cert.code}
                          </span>
                          {targetCert === cert.code && (
                            <span className="text-[10.5px] font-bold text-primary">Mục tiêu</span>
                          )}
                        </div>
                        <p className="font-heading text-[14px] font-bold text-ink">{cert.name}</p>
                        <p className="text-[12px] text-ink-secondary leading-snug">{cert.desc}</p>
                      </button>

                      {/* Mục tiêu điểm/bậc của từng chứng chỉ */}
                      <div className="flex flex-wrap gap-1 pt-2 border-t border-bordersubtle">
                        {cert.targets.map((tg) => {
                          const selectedGoal = certGoalByCode[cert.code] === tg;
                          return (
                            <button
                              key={tg}
                              type="button"
                              onClick={() => {
                                setCertGoalByCode((prev) => ({ ...prev, [cert.code]: tg }));
                                handleSelectCert(cert.code);
                              }}
                              className={`px-2 py-0.5 rounded text-[11px] font-semibold border transition duration-150 ${
                                selectedGoal
                                  ? 'bg-surface border-primary text-primary'
                                  : 'bg-transparent border-borderline text-ink-muted hover:text-ink'
                              }`}
                            >
                              {tg}
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Ô tìm kiếm nhanh bài học */}
          <div className="pt-3 border-t border-bordersubtle flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <p className="text-[12.5px] text-ink-secondary tabular-nums">
              Hiển thị <b className="text-ink">{lessons.length}</b> bài học phù hợp bộ lọc hiện tại
            </p>
            <div className="relative w-full sm:w-72">
              <Search
                size={15}
                strokeWidth={1.75}
                className="absolute left-3 top-1/2 -translate-y-1/2 text-ink-muted pointer-events-none"
              />
              <input
                type="search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Tìm bài học, thì, IPA, IELTS..."
                className="w-full pl-9 pr-3 py-1.5 rounded-[10px] border border-borderline bg-subtle focus:bg-surface text-[13px] text-ink"
              />
            </div>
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
              onClick={loadLessons}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-surface border border-borderline text-[12px] font-semibold text-ink hover:bg-subtle"
            >
              <RefreshCw size={14} strokeWidth={1.75} /> Thử lại
            </button>
          </div>
        )}

        {/* Danh sách Bài học & Lộ trình */}
        {loading ? (
          <PageSkeleton variant="grid" />
        ) : lessons.length === 0 ? (
          <EmptyStateCard
            mood="thinking"
            title="Không tìm thấy bài học Tiếng Anh khớp bộ lọc"
            description='Thử xóa từ khóa tìm kiếm hoặc bấm "Xem tất cả" để xem đủ 30 bài học trong English Studio.'
          />
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {lessons.map((les) => (
              <article
                key={les.lesson_id}
                style={{ '--card-accent': les.track_color }}
                className="card-paper card-interactive p-5 flex flex-col justify-between gap-4"
              >
                <div className="space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-[11.5px]">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="px-2 py-0.5 rounded-full bg-primary-soft text-primary font-mono font-bold">
                        CEFR {les.cefr_level}
                      </span>
                      {les.grade_number && (
                        <span className="px-2 py-0.5 rounded-full bg-subtle border border-borderline text-ink-secondary font-semibold tabular-nums">
                          Lớp {les.grade_number}
                        </span>
                      )}
                      {les.cert_code && (
                        <span className="px-2 py-0.5 rounded-full bg-accent-soft text-accent font-bold">
                          {les.cert_code}
                        </span>
                      )}
                    </div>

                    {les.is_completed ? (
                      <span className="inline-flex items-center gap-1 text-success font-semibold">
                        <CheckCircle2 size={14} strokeWidth={2} />
                        <span>Đã hoàn thành</span>
                      </span>
                    ) : (
                      <span className="text-ink-muted font-mono tabular-nums">
                        {les.solved_count}/{les.exercise_count} bài tập
                      </span>
                    )}
                  </div>

                  <Link
                    to={`/english/lessons/${les.slug}`}
                    className="block font-heading text-[16px] font-bold text-ink hover:text-primary leading-snug"
                  >
                    {les.title}
                  </Link>

                  <p className="text-[13px] text-ink-secondary leading-relaxed">{les.summary}</p>
                </div>

                <div className="pt-3 border-t border-bordersubtle flex flex-wrap items-center justify-between gap-3">
                  <div className="flex flex-wrap items-center gap-3 text-[12px] text-ink-muted tabular-nums">
                    <span className="inline-flex items-center gap-1">
                      <Clock size={13} strokeWidth={1.75} />
                      <span>{les.duration_min} phút</span>
                    </span>
                    <span className="inline-flex items-center gap-1">
                      <Volume2 size={13} strokeWidth={1.75} />
                      <span>{les.vocab_count} từ IPA</span>
                    </span>
                    <span>{les.exercise_count} bài tập</span>
                  </div>

                  <Link
                    to={`/english/lessons/${les.slug}`}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[12.5px] font-semibold transition duration-150"
                  >
                    <span>{les.is_completed ? 'Ôn lại bài' : 'Vào học & luyện tập'}</span>
                    <ArrowRight size={14} strokeWidth={1.75} />
                  </Link>
                </div>
              </article>
            ))}
          </div>
        )}
        </>
        )}
      </div>

      <PlacementCheckModal
        open={placementOpen}
        onClose={() => setPlacementOpen(false)}
        onApplied={handlePlacementApplied}
      />
    </AppShell>
  );
}
