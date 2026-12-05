import React from 'react';
import { Award, CheckCircle2, Printer, ShieldCheck, X } from 'lucide-react';

/**
 * Cửa sổ xem trước và In Chứng nhận Hoàn thành Môn học STEM chuẩn A4.
 * Khung viền kép màu Xanh Navy Học thuật (#163A5F) và Vàng Đồng (#B45309).
 */
export default function CertificateModal({ open, onClose, student, certificate }) {
  if (!open || !certificate) return null;

  const issueDate = new Date().toLocaleDateString('vi-VN', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  });

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Chứng nhận hoàn thành môn học STEM"
      className="fixed inset-0 z-50 bg-black/55 flex items-center justify-center p-4 overflow-y-auto"
    >
      <div className="w-full max-w-3xl bg-surface border border-borderline rounded-[10px] shadow-2xl overflow-hidden my-auto">
        <div className="no-print px-5 py-3.5 border-b border-borderline flex items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Award size={18} strokeWidth={1.75} style={{ color: 'var(--color-cert-gold)' }} />
            <h2 className="font-heading text-[15px] font-bold text-ink">
              Chứng nhận Học thuật STEM — Chuẩn In A4
            </h2>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[12.5px] font-semibold transition duration-150"
            >
              <Printer size={14} strokeWidth={1.75} />
              <span>In / Lưu PDF A4</span>
            </button>
            <button
              type="button"
              onClick={onClose}
              aria-label="Đóng cửa sổ chứng nhận"
              className="p-1.5 rounded-[10px] border border-borderline text-ink-secondary hover:text-ink hover:bg-subtle"
            >
              <X size={16} strokeWidth={1.75} />
            </button>
          </div>
        </div>

        {/* Khung Chứng nhận A4 nền giấy kem ấm thanh lịch */}
        <div className="p-5 sm:p-7 bg-subtle/50">
          <div
            className="certificate-print-surface bg-[#FFFEFA] text-[#18181B] p-6 sm:p-8 rounded-[6px] relative"
            style={{
              border: '4px solid #163A5F',
              boxShadow: 'inset 0 0 0 5px #FFFEFA, inset 0 0 0 7px #B45309',
            }}
          >
            <div className="text-center space-y-4 py-3 px-2 sm:px-6">
              {/* Quốc hiệu / Đơn vị đào tạo */}
              <div className="space-y-1">
                <p className="text-[11px] font-bold tracking-[0.22em] uppercase text-[#163A5F]">
                  TRƯỜNG ĐẠI HỌC NAM CẦN THƠ • KHOA CÔNG NGHỆ THÔNG TIN
                </p>
                <p className="text-[11.5px] font-semibold tracking-[0.14em] uppercase text-[#B45309]">
                  HỆ THỐNG HỖ TRỢ HỌC TẬP STEM-EDUAI V8.3
                </p>
              </div>

              {/* Biểu trưng hình học học thuật */}
              <div className="flex items-center justify-center gap-3 py-1">
                <span className="h-[1px] w-16 bg-[#B45309]/50" />
                <div className="w-11 h-11 rounded-full border-2 border-[#B45309] bg-[#FEF3C7]/40 flex items-center justify-center">
                  <ShieldCheck size={22} strokeWidth={1.75} className="text-[#163A5F]" />
                </div>
                <span className="h-[1px] w-16 bg-[#B45309]/50" />
              </div>

              <div className="space-y-1.5">
                <h1 className="font-heading text-[24px] sm:text-[28px] font-extrabold tracking-tight text-[#163A5F] uppercase">
                  Chứng nhận Hoàn thành Chuyên đề
                </h1>
                <p className="text-[13px] text-[#52525B]">
                  Trân trọng chứng nhận học sinh
                </p>
              </div>

              <div className="py-1">
                <p className="font-heading text-[26px] sm:text-[30px] font-extrabold text-[#18181B]">
                  {student?.full_name || 'Học sinh STEM'}
                </p>
                <p className="text-[12.5px] font-mono text-[#52525B] mt-0.5">
                  @{student?.username} {student?.grade_level ? `• Khối lớp ${student.grade_level}` : ''}
                </p>
              </div>

              <div className="max-w-xl mx-auto space-y-2 text-[13.5px] leading-relaxed text-[#3F3F46]">
                <p>
                  Đã hoàn thành xuất sắc chương trình học liệu khám phá 5E và thực hành phòng thí nghiệm ảo thuộc phân môn:
                </p>
                <p className="font-heading text-[19px] font-extrabold text-[#1D4ED8]">
                  {certificate.discipline_name}
                </p>
              </div>

              {/* Chỉ số xác thực kết quả */}
              <div className="max-w-lg mx-auto grid grid-cols-3 gap-3 pt-2 text-center tabular-nums">
                <div className="p-2.5 rounded border border-[#E4E1D8] bg-[#F7F6F2]">
                  <p className="text-[10.5px] uppercase text-[#71717A] font-semibold">Bài học 5E</p>
                  <p className="font-mono text-[15px] font-bold text-[#163A5F]">
                    {certificate.completed_lessons}/{certificate.total_lessons}
                  </p>
                </div>
                <div className="p-2.5 rounded border border-[#E4E1D8] bg-[#F7F6F2]">
                  <p className="text-[10.5px] uppercase text-[#71717A] font-semibold">Phiên Lab</p>
                  <p className="font-mono text-[15px] font-bold text-[#163A5F]">
                    {certificate.sim_sessions} phiên
                  </p>
                </div>
                <div className="p-2.5 rounded border border-[#E4E1D8] bg-[#F7F6F2]">
                  <p className="text-[10.5px] uppercase text-[#71717A] font-semibold">Điểm TB</p>
                  <p className="font-mono text-[15px] font-bold text-[#059669]">
                    {certificate.avg_score !== null && certificate.avg_score !== undefined
                      ? `${certificate.avg_score}/10`
                      : 'Đạt chuẩn'}
                  </p>
                </div>
              </div>

              {/* Chân trang mã xác thực & Chữ ký */}
              <div className="pt-6 mt-4 border-t border-[#E4E1D8] flex flex-col sm:flex-row items-center justify-between gap-4 text-[12px] text-[#52525B]">
                <div className="text-left space-y-0.5">
                  <p className="inline-flex items-center gap-1.5 font-semibold text-[#059669]">
                    <CheckCircle2 size={14} strokeWidth={2} />
                    <span>Đã xác thực học bạ điện tử</span>
                  </p>
                  <p className="font-mono text-[11.5px] text-[#163A5F] font-bold">
                    Mã xác thực: {certificate.verify_code}
                  </p>
                  <p className="text-[11px] text-[#71717A]">Ngày cấp: {issueDate}</p>
                </div>

                <div className="text-center sm:text-right space-y-1">
                  <p className="text-[11px] uppercase tracking-wider font-semibold text-[#71717A]">
                    Đại diện Hội đồng Học liệu STEM
                  </p>
                  <p className="font-heading text-[15px] font-bold italic text-[#163A5F]">
                    STEM-EduAI Academic Board
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
