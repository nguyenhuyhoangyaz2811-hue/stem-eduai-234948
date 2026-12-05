import React from 'react';
import Modal from './Modal';

const SHORTCUT_GROUPS = [
  {
    title: 'Điều hướng & Giao diện toàn hệ thống',
    items: [
      { keys: 'Ctrl + K', desc: 'Mở hộp thoại tìm kiếm nhanh học liệu, mô phỏng và đề thi' },
      { keys: 'Alt + P', desc: 'Mở hoặc đóng nhanh Chatbox Gia sư AI Pando (hỏi bài, lập kế hoạch, nhắc việc)' },
      { keys: 'Alt + C', desc: 'Mở Bộ Công cụ STEM (Máy tính khoa học, Đổi đơn vị, Bảng Tuần hoàn)' },
      { keys: 'Alt + T', desc: 'Chuyển nhanh giữa Chế độ Sáng (Editorial Daylight) và Nền Tối (Warm Graphite)' },
      { keys: '[', desc: 'Thu gọn hoặc mở rộng thanh điều hướng Sidebar bên trái' },
      { keys: '?', desc: 'Mở bảng tra cứu phím tắt hiện tại' },
    ],
  },
  {
    title: 'Phòng Làm bài Luyện tập & Kiểm tra',
    items: [
      { keys: '← / →', desc: 'Chuyển nhanh sang câu hỏi trước hoặc câu tiếp theo' },
      { keys: '1 – 4', desc: 'Chọn nhanh phương án A, B, C hoặc D ở câu trắc nghiệm' },
      { keys: 'F', desc: 'Cắm cờ đánh dấu câu hỏi cần xem lại trước khi nộp bài' },
    ],
  },
  {
    title: 'Ôn tập Ngắt quãng SM-2 (Flashcards)',
    items: [
      { keys: 'Space', desc: 'Lật mặt sau xem công thức KaTeX và lời giải' },
      { keys: '1 / 2 / 3', desc: 'Chấm mức độ nhớ: 1 = Quên (1 ngày), 2 = Khó (3 ngày), 3 = Nhớ chắc' },
    ],
  },
];

export default function ShortcutHelpModal({ open, onClose }) {
  return (
    <Modal open={open} title="Bảng phím tắt học tập nhanh (STEM-EduAI V8.3)" onClose={onClose} maxWidth="max-w-xl">
      <div className="space-y-4">
        {SHORTCUT_GROUPS.map((group) => (
          <section key={group.title} className="space-y-2">
            <h4 className="font-heading text-[12.5px] font-bold uppercase tracking-wider text-primary">
              {group.title}
            </h4>
            <div className="divide-y divide-borderline border border-borderline rounded-lg overflow-hidden">
              {group.items.map((item) => (
                <div
                  key={item.keys}
                  className="px-3.5 py-2.5 bg-surface flex items-center justify-between gap-3 text-[13px]"
                >
                  <span className="text-ink-secondary">{item.desc}</span>
                  <kbd className="shrink-0 px-2 py-0.5 rounded bg-subtle border border-borderline font-mono text-[11.5px] font-semibold text-primary">
                    {item.keys}
                  </kbd>
                </div>
              ))}
            </div>
          </section>
        ))}
      </div>
    </Modal>
  );
}
