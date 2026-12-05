import React, { useEffect, useState } from 'react';
import { AlertCircle, FileSpreadsheet, Printer, X } from 'lucide-react';
import MathMarkdown from '../UI/MathMarkdown';
import api from '../../services/api';
import { ASSESSMENT_TYPE_META, BLOOM_ORDER, BLOOM_META } from '../../constants/stemConstants';

/**
 * Bản xem trước & In Đề kiểm tra 3 Phần chuẩn Bộ GD&ĐT 2025 + Ma trận Đặc tả + Đáp án A4.
 * Sử dụng @media print nền trắng #FFFFFF, chữ đen #000000, không cài thêm thư viện PDF nặng.
 */
export default function ExamPrintModal({ open, quizId, onClose }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [includeMatrix, setIncludeMatrix] = useState(true);
  const [includeAnswerKey, setIncludeAnswerKey] = useState(true);

  useEffect(() => {
    if (!open || !quizId) return;
    let active = true;
    setLoading(true);
    setError('');
    api
      .get(`/quizzes/${quizId}/matrix`)
      .then((res) => {
        if (active) setData(res.data);
      })
      .catch((err) => {
        if (active) {
          setError(err.response?.data?.detail || 'Không tải được Ma trận và bản in đề kiểm tra.');
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [open, quizId]);

  if (!open) return null;

  const quiz = data?.quiz || {};
  const assessMeta = ASSESSMENT_TYPE_META[quiz.assessment_type] || ASSESSMENT_TYPE_META.TX;
  const part1 = data?.parts?.find((p) => p.part === 1)?.questions || [];
  const part2 = data?.parts?.find((p) => p.part === 2)?.questions || [];
  const part3 = data?.parts?.find((p) => p.part === 3)?.questions || [];
  const examHeading =
    quiz.assessment_type === 'CK'
      ? `ĐỀ KIỂM TRA CUỐI KỲ ${quiz.semester === 2 ? 'II' : 'I'}`
      : quiz.assessment_type === 'GK'
        ? `ĐỀ KIỂM TRA GIỮA KỲ ${quiz.semester === 2 ? 'II' : 'I'}`
        : `ĐỀ KIỂM TRA THƯỜNG XUYÊN — HỌC KỲ ${quiz.semester === 2 ? 'II' : 'I'}`;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Xem trước bản in Đề kiểm tra và Ma trận Đặc tả A4"
      className="exam-print-overlay fixed inset-0 z-50 bg-black/55 flex items-start justify-center p-3 sm:p-6 overflow-y-auto"
    >
      <div className="w-full max-w-4xl bg-surface border border-borderline rounded-[10px] shadow-2xl overflow-hidden my-auto">
        {/* Thanh công cụ điều khiển (ẩn khi in A4) */}
        <div className="no-print px-5 py-3.5 border-b border-borderline flex flex-wrap items-center justify-between gap-3 bg-surface">
          <div className="flex items-center gap-2">
            <FileSpreadsheet size={18} strokeWidth={1.75} className="text-primary" />
            <h2 className="font-heading text-[15px] font-bold text-ink">
              Bản in Đề thi 3 Phần 2025 &amp; Ma trận Đặc tả (A4)
            </h2>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <label className="inline-flex items-center gap-1.5 text-[12px] font-medium text-ink-secondary cursor-pointer">
              <input
                type="checkbox"
                checked={includeMatrix}
                onChange={(e) => setIncludeMatrix(e.target.checked)}
                className="rounded border-borderline"
              />
              <span>Kèm Ma trận đặc tả</span>
            </label>
            <label className="inline-flex items-center gap-1.5 text-[12px] font-medium text-ink-secondary cursor-pointer">
              <input
                type="checkbox"
                checked={includeAnswerKey}
                onChange={(e) => setIncludeAnswerKey(e.target.checked)}
                className="rounded border-borderline"
              />
              <span>Kèm Đáp án &amp; Hướng dẫn chấm</span>
            </label>
            <button
              type="button"
              disabled={!data}
              onClick={() => window.print()}
              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover disabled:opacity-50 text-white text-[12.5px] font-semibold transition duration-150"
            >
              <Printer size={14} strokeWidth={1.75} />
              <span>In Đề &amp; Ma trận A4</span>
            </button>
            <button
              type="button"
              onClick={onClose}
              aria-label="Đóng cửa sổ in đề"
              className="p-1.5 rounded-[10px] border border-borderline text-ink-secondary hover:text-ink hover:bg-subtle"
            >
              <X size={16} strokeWidth={1.75} />
            </button>
          </div>
        </div>

        {/* Nội dung khổ giấy A4 */}
        <div className="p-4 sm:p-6 bg-subtle/40 max-h-[82vh] overflow-y-auto print:max-h-none print:overflow-visible print:p-0 print:bg-white">
          {loading ? (
            <div className="p-10 text-center text-[13.5px] text-ink-secondary">
              Đang tổng hợp đề kiểm tra 3 phần và bảng ma trận đặc tả...
            </div>
          ) : error ? (
            <div className="p-6 rounded-[10px] bg-danger-soft border border-red-300 text-danger flex items-center gap-2 text-[13px]">
              <AlertCircle size={17} />
              <span>{error}</span>
            </div>
          ) : (
            data && (
              <div className="exam-print-surface bg-white text-[#111111] border border-[#D4D4D8] rounded-[6px] p-6 sm:p-9 space-y-6 text-[13.5px] leading-relaxed">
                {/* ====================================================== */}
                {/* KHU VỰC 1: ĐỀ KIỂM TRA CHUẨN 3 PHẦN BỘ GD&ĐT 2025      */}
                {/* ====================================================== */}
                <section className="space-y-5">
                  {/* Tiêu ngữ hành chính chuẩn trường học Việt Nam */}
                  <div className="grid grid-cols-1 sm:grid-cols-12 gap-4 pb-3 border-b-2 border-[#18181B]">
                    <div className="sm:col-span-5 text-center space-y-0.5">
                      <p className="text-[11.5px] font-semibold uppercase tracking-wide">
                        SỞ GIÁO DỤC VÀ ĐÀO TẠO
                      </p>
                      <p className="text-[12.5px] font-bold uppercase">
                        TRƯỜNG THCS &amp; THPT STEM-EDUAI
                      </p>
                      <p className="text-[11px] italic text-[#3F3F46]">
                        Đề chính thức (Cấu trúc 2025)
                      </p>
                    </div>
                    <div className="sm:col-span-7 text-center space-y-0.5">
                      <p className="text-[13px] font-extrabold uppercase">{examHeading}</p>
                      <p className="text-[12px] font-bold uppercase">
                        NĂM HỌC 2026 – 2027 • MÔN: {quiz.discipline_name || quiz.subject_name} — KHỐI {quiz.grade_level}
                      </p>
                      <p className="text-[11.5px] text-[#3F3F46] tabular-nums">
                        Thời gian làm bài: <b>{quiz.time_limit_min} phút</b> (không kể thời gian phát đề) • Cột điểm: {assessMeta.label}
                      </p>
                    </div>
                  </div>

                  {/* Khung thông tin thí sinh */}
                  <div className="grid grid-cols-1 sm:grid-cols-12 gap-2 px-3 py-2 border border-[#18181B] text-[12.5px]">
                    <div className="sm:col-span-6">
                      Họ và tên thí sinh: ...................................................................
                    </div>
                    <div className="sm:col-span-3">Lớp: ..................</div>
                    <div className="sm:col-span-3">SBD: ..................</div>
                  </div>

                  <div className="text-center">
                    <h3 className="text-[15px] font-bold uppercase">{quiz.title}</h3>
                  </div>

                  {/* PHẦN I */}
                  {part1.length > 0 && (
                    <div className="space-y-3">
                      <h4 className="font-bold text-[13.5px] uppercase border-b border-[#D4D4D8] pb-1">
                        PHẦN I. Câu trắc nghiệm nhiều phương án lựa chọn ({part1.length} câu)
                      </h4>
                      <p className="text-[12px] italic text-[#3F3F46]">
                        Thí sinh trả lời từ câu 1 đến câu {part1.length}. Mỗi câu hỏi thí sinh chỉ chọn một phương án.
                      </p>
                      <div className="space-y-3">
                        {part1.map((q, idx) => (
                          <div key={q.question_id} className="print-break-inside-avoid space-y-1.5">
                            <div className="font-medium">
                              <b>Câu {idx + 1}. </b>
                              <MathMarkdown content={q.content} inline />
                            </div>
                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-1 pl-4 text-[13px]">
                              <div>
                                <b>A.</b> <MathMarkdown content={q.option_a} inline />
                              </div>
                              <div>
                                <b>B.</b> <MathMarkdown content={q.option_b} inline />
                              </div>
                              <div>
                                <b>C.</b> <MathMarkdown content={q.option_c} inline />
                              </div>
                              <div>
                                <b>D.</b> <MathMarkdown content={q.option_d} inline />
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* PHẦN II */}
                  {part2.length > 0 && (
                    <div className="space-y-3">
                      <h4 className="font-bold text-[13.5px] uppercase border-b border-[#D4D4D8] pb-1">
                        PHẦN II. Câu trắc nghiệm đúng sai ({part2.length} câu)
                      </h4>
                      <p className="text-[12px] italic text-[#3F3F46]">
                        Trong mỗi ý a), b), c), d) ở mỗi câu, thí sinh chọn Đúng hoặc Sai. Điểm lũy tiến: đúng 1 ý (0,1) · 2 ý (0,25) · 3 ý (0,5) · 4 ý (1,0) × trọng số câu.
                      </p>
                      <div className="space-y-4">
                        {part2.map((q, idx) => (
                          <div key={q.question_id} className="print-break-inside-avoid space-y-2">
                            <div className="font-medium">
                              <b>Câu {idx + 1}. </b>
                              <MathMarkdown content={q.content} inline />
                            </div>
                            {q.question_type === 'TRUE_FALSE_GROUP' && q.sub_items?.length > 0 ? (
                              <table className="w-full border-collapse border border-[#71717A] text-[12.5px]">
                                <thead>
                                  <tr className="bg-[#F4F4F5]">
                                    <th className="border border-[#71717A] px-2 py-1 text-left w-10">Ý</th>
                                    <th className="border border-[#71717A] px-2.5 py-1 text-left">Mệnh đề nhận định</th>
                                    <th className="border border-[#71717A] px-2 py-1 text-center w-16">Đúng</th>
                                    <th className="border border-[#71717A] px-2 py-1 text-center w-16">Sai</th>
                                  </tr>
                                </thead>
                                <tbody>
                                  {q.sub_items.map((it) => (
                                    <tr key={it.key}>
                                      <td className="border border-[#71717A] px-2 py-1 font-bold text-center">
                                        {it.key})
                                      </td>
                                      <td className="border border-[#71717A] px-2.5 py-1">
                                        <MathMarkdown content={it.text} inline />
                                      </td>
                                      <td className="border border-[#71717A] px-2 py-1 text-center">☐</td>
                                      <td className="border border-[#71717A] px-2 py-1 text-center">☐</td>
                                    </tr>
                                  ))}
                                </tbody>
                              </table>
                            ) : (
                              <p className="pl-4 text-[12.5px]">☐ Đúng &nbsp;&nbsp;&nbsp;&nbsp; ☐ Sai</p>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* PHẦN III */}
                  {part3.length > 0 && (
                    <div className="space-y-3">
                      <h4 className="font-bold text-[13.5px] uppercase border-b border-[#D4D4D8] pb-1">
                        PHẦN III. Câu trắc nghiệm trả lời ngắn ({part3.length} câu)
                      </h4>
                      <div className="space-y-3">
                        {part3.map((q, idx) => (
                          <div key={q.question_id} className="print-break-inside-avoid space-y-1">
                            <div className="font-medium">
                              <b>Câu {idx + 1}. </b>
                              <MathMarkdown content={q.content} inline />
                            </div>
                            <p className="pl-4 text-[12.5px] text-[#3F3F46]">
                              Đáp số: .................................... {q.unit ? `(${q.unit})` : ''}
                            </p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  <p className="text-center font-bold text-[12.5px] pt-2">
                    —————— HẾT ——————
                  </p>
                </section>

                {/* ====================================================== */}
                {/* KHU VỰC 2: BẢNG MA TRẬN & BẢN ĐẶC TẢ ĐỀ KIỂM TRA       */}
                {/* ====================================================== */}
                {includeMatrix && (
                  <section className="print-page-break pt-5 border-t-2 border-dashed border-[#A1A1AA] print:border-t-0 print:pt-0 space-y-3">
                    <div className="text-center space-y-0.5">
                      <h4 className="text-[14.5px] font-extrabold uppercase">
                        MA TRẬN &amp; BẢN ĐẶC TẢ ĐỀ KIỂM TRA (CHUẨN BỘ GD&amp;ĐT 2025)
                      </h4>
                      <p className="text-[12px] text-[#3F3F46]">
                        {quiz.title} • Tổng {data.total_questions} câu hỏi • Tổng trọng số {data.total_weight} (quy thang 10,0 điểm)
                      </p>
                    </div>

                    {quiz.yccd_text && (
                      <div className="p-2.5 border border-[#A1A1AA] bg-[#FAFAFA] text-[12px]">
                        <b>Yêu cầu cần đạt trọng tâm ({quiz.yccd_code || 'GDPT 2018'}): </b>
                        {quiz.yccd_text}
                      </div>
                    )}

                    <div className="overflow-x-auto">
                      <table className="w-full border-collapse border border-[#52525B] text-[12px] tabular-nums">
                        <thead>
                          <tr className="bg-[#F4F4F5]">
                            <th rowSpan={2} className="border border-[#52525B] px-2.5 py-1.5 text-left">
                              Cấu trúc Phần đề thi
                            </th>
                            <th colSpan={4} className="border border-[#52525B] px-2 py-1 text-center">
                              Số câu theo 4 mức độ nhận thức
                            </th>
                            <th rowSpan={2} className="border border-[#52525B] px-2 py-1.5 text-center">
                              Tổng câu
                            </th>
                            <th rowSpan={2} className="border border-[#52525B] px-2 py-1.5 text-center">
                              Điểm (/10)
                            </th>
                            <th rowSpan={2} className="border border-[#52525B] px-2 py-1.5 text-center">
                              Tỷ lệ %
                            </th>
                          </tr>
                          <tr className="bg-[#F4F4F5]">
                            {BLOOM_ORDER.map((b) => (
                              <th key={b} className="border border-[#52525B] px-2 py-1 text-center">
                                {BLOOM_META[b].label}
                              </th>
                            ))}
                          </tr>
                        </thead>
                        <tbody>
                          {(data.matrix_rows || []).map((row) => (
                            <tr key={row.part}>
                              <td className="border border-[#52525B] px-2.5 py-1.5 font-medium">
                                {row.title}
                              </td>
                              {BLOOM_ORDER.map((b) => (
                                <td key={b} className="border border-[#52525B] px-2 py-1.5 text-center">
                                  {row.by_bloom?.[b]?.count || 0}
                                </td>
                              ))}
                              <td className="border border-[#52525B] px-2 py-1.5 text-center font-bold">
                                {row.question_count}
                              </td>
                              <td className="border border-[#52525B] px-2 py-1.5 text-center font-bold">
                                {row.points_on_10}
                              </td>
                              <td className="border border-[#52525B] px-2 py-1.5 text-center">
                                {row.score_share_pct}%
                              </td>
                            </tr>
                          ))}
                          <tr className="bg-[#F4F4F5] font-bold">
                            <td className="border border-[#52525B] px-2.5 py-1.5">
                              Tổng cộng toàn đề
                            </td>
                            {(data.bloom_summary || []).map((bs) => (
                              <td key={bs.code} className="border border-[#52525B] px-2 py-1.5 text-center">
                                {bs.count} ({bs.pct_by_count}%)
                              </td>
                            ))}
                            <td className="border border-[#52525B] px-2 py-1.5 text-center">
                              {data.total_questions}
                            </td>
                            <td className="border border-[#52525B] px-2 py-1.5 text-center">10,0</td>
                            <td className="border border-[#52525B] px-2 py-1.5 text-center">100%</td>
                          </tr>
                        </tbody>
                      </table>
                    </div>
                  </section>
                )}

                {/* ====================================================== */}
                {/* KHU VỰC 3: BẢNG ĐÁP ÁN & HƯỚNG DẪN CHẤM CHUẨN 2025     */}
                {/* ====================================================== */}
                {includeAnswerKey && (
                  <section className="print-page-break pt-5 border-t-2 border-dashed border-[#A1A1AA] print:border-t-0 print:pt-0 space-y-3">
                    <h4 className="text-[14.5px] font-extrabold uppercase text-center">
                      BẢNG ĐÁP ÁN &amp; HƯỚNG DẪN CHẤM CHUẨN 2025
                    </h4>

                    {part1.length > 0 && (
                      <div className="space-y-1.5">
                        <p className="font-bold text-[12.5px]">Phần I — Trắc nghiệm nhiều phương án lựa chọn:</p>
                        <div className="flex flex-wrap gap-2 tabular-nums text-[12.5px]">
                          {part1.map((q, idx) => (
                            <span
                              key={q.question_id}
                              className="px-2.5 py-1 border border-[#71717A] rounded bg-[#FAFAFA]"
                            >
                              Câu {idx + 1}: <b>{q.correct_option}</b>
                            </span>
                          ))}
                        </div>
                      </div>
                    )}

                    {part2.length > 0 && (
                      <div className="space-y-1.5">
                        <p className="font-bold text-[12.5px]">
                          Phần II — Đúng/Sai chùm 4 ý (chấm lũy tiến 0,1 – 0,25 – 0,5 – 1,0):
                        </p>
                        <div className="space-y-2 text-[12px]">
                          {part2.map((q, idx) => (
                            <div key={q.question_id} className="p-2.5 border border-[#A1A1AA] rounded">
                              <p className="font-bold">
                                Câu {idx + 1} (Trọng số {q.weight}): {q.correct_display}
                              </p>
                              {q.sub_items?.length > 0 && (
                                <ul className="list-disc pl-5 mt-1 space-y-0.5 text-[#27272A]">
                                  {q.sub_items.map((it) => (
                                    <li key={it.key}>
                                      <b>{it.key}) {it.is_true ? 'Đúng' : 'Sai'}:</b>{' '}
                                      <MathMarkdown content={it.explanation} inline />
                                    </li>
                                  ))}
                                </ul>
                              )}
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {part3.length > 0 && (
                      <div className="space-y-1.5">
                        <p className="font-bold text-[12.5px]">Phần III — Trả lời ngắn:</p>
                        <div className="space-y-1.5 text-[12px]">
                          {part3.map((q, idx) => (
                            <div key={q.question_id} className="p-2 border border-[#A1A1AA] rounded">
                              <b>Câu {idx + 1}:</b> {q.correct_display} —{' '}
                              <MathMarkdown content={q.explanation} inline />
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </section>
                )}
              </div>
            )
          )}
        </div>
      </div>
    </div>
  );
}
