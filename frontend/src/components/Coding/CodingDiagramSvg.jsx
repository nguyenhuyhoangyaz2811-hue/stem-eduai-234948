import React from 'react';
import { Layers } from 'lucide-react';

const DIAGRAM_META = {
  VARIABLE_BOX: {
    title: 'Sơ đồ Hộp Biến trong Bộ nhớ',
    caption: 'Mỗi biến là một ô nhớ gắn nhãn: dấu = đặt giá trị mới vào hộp và ghi đè giá trị cũ.',
  },
  FLOWCHART_IF: {
    title: 'Lưu đồ Rẽ nhánh Điều kiện (if / else)',
    caption: 'Máy tính kiểm tra biểu thức điều kiện rồi chỉ đi theo duy nhất 1 nhánh Đúng hoặc Sai.',
  },
  LOOP_CYCLE: {
    title: 'Chu trình Vòng lặp (for / while)',
    caption: 'Lặp 4 bước: Khởi tạo → Kiểm tra điều kiện → Chạy thân lệnh → Cập nhật biến đếm cho tới khi Sai.',
  },
  ARRAY_INDEX: {
    title: 'Mảng Ô nhớ Liên tiếp & Chỉ số từ 0',
    caption: 'Các phần tử xếp sát nhau trong RAM: ô đầu mang chỉ số 0, ô cuối mang chỉ số n - 1.',
  },
  POINTER_MEMORY: {
    title: 'Bản đồ Địa chỉ RAM & Con trỏ (*p, &x)',
    caption: 'Biến con trỏ p lưu địa chỉ ô nhớ của x (&x); dùng *p để đọc/ghi trực tiếp lên ô nhớ gốc.',
  },
  OOP_CLASS_OBJECT: {
    title: 'Khuôn mẫu Class & Đối tượng Object (OOP)',
    caption: 'Một Class định nghĩa thuộc tính và phương thức chung, từ đó khởi tạo nhiều Object độc lập.',
  },
  HTML_DOM_TREE: {
    title: 'Cây Cấu trúc Thẻ DOM (HTML)',
    caption: 'Trình duyệt phân tích các thẻ lồng nhau thành cây cha – con để dựng khung nội dung trang web.',
  },
  CSS_BOX_MODEL: {
    title: 'Mô hình Hộp CSS 4 Lớp (Box Model)',
    caption: 'Mọi phần tử gồm 4 lớp từ trong ra ngoài: Content → Padding → Border → Margin.',
  },
};

function renderDiagramBody(type, accentColor) {
  const accent = accentColor || 'var(--color-primary)';

  switch (type) {
    case 'FLOWCHART_IF':
      return (
        <g>
          <rect x="245" y="14" width="150" height="34" rx="8" fill="var(--bg-subtle)" stroke="var(--border-default)" strokeWidth="1.5" />
          <text x="320" y="36" textAnchor="middle" fill="var(--text-primary)" fontSize="13" fontWeight="600">Đầu vào (biến)</text>
          <line x1="320" y1="48" x2="320" y2="70" stroke="var(--text-muted)" strokeWidth="1.5" markerEnd="url(#coding-arrow)" />

          <polygon points="320,72 415,108 320,144 225,108" fill="var(--color-primary-soft)" stroke={accent} strokeWidth="1.8" />
          <text x="320" y="112" textAnchor="middle" fill="var(--text-primary)" fontSize="13" fontWeight="700">Điều kiện?</text>

          {/* Nhánh Đúng */}
          <polyline points="225,108 115,108 115,146" fill="none" stroke="var(--color-success)" strokeWidth="1.8" markerEnd="url(#coding-arrow-ok)" />
          <text x="165" y="100" textAnchor="middle" fill="var(--color-success)" fontSize="12" fontWeight="700">Đúng (True)</text>
          <rect x="35" y="148" width="160" height="44" rx="8" fill="var(--bg-success-soft)" stroke="var(--color-success)" strokeWidth="1.5" />
          <text x="115" y="175" textAnchor="middle" fill="var(--text-primary)" fontSize="12.5" fontWeight="600">Chạy nhánh if</text>

          {/* Nhánh Sai */}
          <polyline points="415,108 525,108 525,146" fill="none" stroke="var(--color-accent)" strokeWidth="1.8" markerEnd="url(#coding-arrow-warn)" />
          <text x="475" y="100" textAnchor="middle" fill="var(--color-accent)" fontSize="12" fontWeight="700">Sai (False)</text>
          <rect x="445" y="148" width="160" height="44" rx="8" fill="var(--color-accent-soft)" stroke="var(--color-accent)" strokeWidth="1.5" />
          <text x="525" y="175" textAnchor="middle" fill="var(--text-primary)" fontSize="12.5" fontWeight="600">Chạy nhánh else</text>
        </g>
      );

    case 'LOOP_CYCLE':
      return (
        <g>
          <rect x="24" y="80" width="120" height="48" rx="8" fill="var(--bg-subtle)" stroke="var(--border-default)" strokeWidth="1.5" />
          <text x="84" y="100" textAnchor="middle" fill="var(--text-muted)" fontSize="11" fontWeight="600">1. KHỞI TẠO</text>
          <text x="84" y="118" textAnchor="middle" fill="var(--text-primary)" fontSize="13" fontWeight="700">i = 1</text>
          <line x1="144" y1="104" x2="180" y2="104" stroke="var(--text-muted)" strokeWidth="1.6" markerEnd="url(#coding-arrow)" />

          <polygon points="248,66 314,104 248,142 182,104" fill="var(--color-primary-soft)" stroke={accent} strokeWidth="1.8" />
          <text x="248" y="100" textAnchor="middle" fill="var(--text-muted)" fontSize="10.5" fontWeight="600">2. KIỂM TRA</text>
          <text x="248" y="116" textAnchor="middle" fill="var(--text-primary)" fontSize="12.5" fontWeight="700">i &lt;= n ?</text>

          {/* Đúng -> Thân vòng lặp */}
          <line x1="314" y1="104" x2="366" y2="104" stroke="var(--color-success)" strokeWidth="1.8" markerEnd="url(#coding-arrow-ok)" />
          <text x="340" y="96" textAnchor="middle" fill="var(--color-success)" fontSize="11.5" fontWeight="700">Đúng</text>
          <rect x="368" y="74" width="136" height="60" rx="8" fill="var(--bg-success-soft)" stroke="var(--color-success)" strokeWidth="1.5" />
          <text x="436" y="98" textAnchor="middle" fill="var(--text-muted)" fontSize="10.5" fontWeight="600">3. THỰC THI</text>
          <text x="436" y="118" textAnchor="middle" fill="var(--text-primary)" fontSize="12.5" fontWeight="700">sum += i</text>

          {/* Cập nhật vòng quay lại */}
          <polyline points="436,74 436,30 248,30 248,62" fill="none" stroke={accent} strokeWidth="1.7" strokeDasharray="5 3" markerEnd="url(#coding-arrow)" />
          <rect x="292" y="16" width="108" height="26" rx="6" fill="var(--bg-surface)" stroke={accent} strokeWidth="1.3" />
          <text x="346" y="33" textAnchor="middle" fill="var(--text-primary)" fontSize="11.5" fontWeight="700">4. Cập nhật i++</text>

          {/* Sai -> Dừng */}
          <polyline points="248,142 248,180 520,180" fill="none" stroke="var(--color-accent)" strokeWidth="1.7" markerEnd="url(#coding-arrow-warn)" />
          <text x="284" y="172" fill="var(--color-accent)" fontSize="11.5" fontWeight="700">Sai → Thoát</text>
          <rect x="524" y="160" width="94" height="38" rx="8" fill="var(--color-accent-soft)" stroke="var(--color-accent)" strokeWidth="1.5" />
          <text x="571" y="184" textAnchor="middle" fill="var(--text-primary)" fontSize="12.5" fontWeight="700">Kết thúc</text>
        </g>
      );

    case 'ARRAY_INDEX': {
      const cells = [
        { idx: 0, val: '7', tag: 'Đầu: a[0]' },
        { idx: 1, val: '9', tag: '' },
        { idx: 2, val: '8', tag: '' },
        { idx: 3, val: '6', tag: '' },
        { idx: 4, val: '10', tag: 'Cuối: a[n-1]' },
      ];
      return (
        <g>
          <text x="320" y="34" textAnchor="middle" fill="var(--text-secondary)" fontSize="12.5" fontWeight="600">
            Bộ nhớ cấp phát liền kề — truy cập trực tiếp O(1) theo chỉ số
          </text>
          {cells.map((c, i) => {
            const x = 60 + i * 104;
            const highlight = i === 0 || i === cells.length - 1;
            return (
              <g key={c.idx}>
                <rect
                  x={x}
                  y="60"
                  width="96"
                  height="68"
                  rx="8"
                  fill={highlight ? 'var(--color-primary-soft)' : 'var(--bg-subtle)'}
                  stroke={highlight ? accent : 'var(--border-default)'}
                  strokeWidth={highlight ? '2' : '1.5'}
                />
                <text x={x + 48} y="102" textAnchor="middle" fill="var(--text-primary)" fontSize="20" fontWeight="700">
                  {c.val}
                </text>
                <text x={x + 48} y="150" textAnchor="middle" fill="var(--text-muted)" fontSize="12.5" fontWeight="600">
                  chỉ số [{c.idx}]
                </text>
                {c.tag && (
                  <text x={x + 48} y="176" textAnchor="middle" fill={accent} fontSize="11.5" fontWeight="700">
                    {c.tag}
                  </text>
                )}
              </g>
            );
          })}
        </g>
      );
    }

    case 'POINTER_MEMORY':
      return (
        <g>
          {/* Biến con trỏ p */}
          <rect x="46" y="48" width="190" height="114" rx="10" fill="var(--color-primary-soft)" stroke={accent} strokeWidth="1.8" />
          <text x="141" y="72" textAnchor="middle" fill={accent} fontSize="12" fontWeight="700">CON TRỎ: int *p</text>
          <rect x="68" y="84" width="146" height="44" rx="6" fill="var(--bg-surface)" stroke="var(--border-default)" strokeWidth="1.4" />
          <text x="141" y="111" textAnchor="middle" fill="var(--text-primary)" fontSize="15" fontWeight="700">0x7ff0</text>
          <text x="141" y="148" textAnchor="middle" fill="var(--text-muted)" fontSize="11.5">Địa chỉ riêng: 0x7ff8</text>

          {/* Mũi tên trỏ từ p -> x */}
          <path d="M 238 106 C 300 106, 330 106, 392 106" fill="none" stroke="var(--color-accent)" strokeWidth="2.2" markerEnd="url(#coding-arrow-warn)" />
          <rect x="268" y="70" width="98" height="24" rx="6" fill="var(--color-accent-soft)" stroke="var(--color-accent)" strokeWidth="1.2" />
          <text x="317" y="86" textAnchor="middle" fill="var(--color-accent)" fontSize="12" fontWeight="700">p = &amp;x | *p</text>

          {/* Biến gốc x */}
          <rect x="398" y="48" width="196" height="114" rx="10" fill="var(--bg-success-soft)" stroke="var(--color-success)" strokeWidth="1.8" />
          <text x="496" y="72" textAnchor="middle" fill="var(--color-success)" fontSize="12" fontWeight="700">BIẾN GỐC: int x</text>
          <rect x="420" y="84" width="152" height="44" rx="6" fill="var(--bg-surface)" stroke="var(--border-default)" strokeWidth="1.4" />
          <text x="496" y="111" textAnchor="middle" fill="var(--text-primary)" fontSize="16" fontWeight="700">6 → 12</text>
          <text x="496" y="148" textAnchor="middle" fill="var(--text-primary)" fontSize="12" fontWeight="700">Địa chỉ RAM: 0x7ff0</text>
        </g>
      );

    case 'OOP_CLASS_OBJECT':
      return (
        <g>
          {/* Khuôn mẫu Class */}
          <rect x="32" y="30" width="210" height="150" rx="10" fill="var(--color-primary-soft)" stroke={accent} strokeWidth="1.8" />
          <text x="137" y="54" textAnchor="middle" fill={accent} fontSize="13" fontWeight="700">CLASS (Khuôn mẫu)</text>
          <line x1="48" y1="66" x2="226" y2="66" stroke="var(--border-default)" strokeWidth="1.2" />
          <text x="52" y="88" fill="var(--text-primary)" fontSize="12" fontWeight="600">Thuộc tính (private):</text>
          <text x="60" y="106" fill="var(--text-secondary)" fontSize="12">- ten, diem / canh</text>
          <line x1="48" y1="118" x2="226" y2="118" stroke="var(--border-default)" strokeWidth="1.2" />
          <text x="52" y="140" fill="var(--text-primary)" fontSize="12" fontWeight="600">Phương thức (public):</text>
          <text x="60" y="158" fill="var(--text-secondary)" fontSize="12">+ cong_diem(), dienTich()</text>

          {/* Mũi tên sinh đối tượng */}
          <line x1="242" y1="80" x2="342" y2="62" stroke="var(--text-muted)" strokeWidth="1.6" markerEnd="url(#coding-arrow)" />
          <line x1="242" y1="130" x2="342" y2="148" stroke="var(--text-muted)" strokeWidth="1.6" markerEnd="url(#coding-arrow)" />
          <text x="292" y="110" textAnchor="middle" fill="var(--text-muted)" fontSize="11" fontWeight="600">khởi tạo</text>

          {/* Object 1 */}
          <rect x="348" y="24" width="256" height="72" rx="10" fill="var(--bg-subtle)" stroke="var(--color-success)" strokeWidth="1.6" />
          <text x="366" y="48" fill="var(--color-success)" fontSize="12.5" fontWeight="700">Object 1: hs1</text>
          <text x="366" y="72" fill="var(--text-primary)" fontSize="12.5">ten = &quot;An&quot;  •  diem = 9.0</text>

          {/* Object 2 */}
          <rect x="348" y="114" width="256" height="72" rx="10" fill="var(--bg-subtle)" stroke="var(--color-accent)" strokeWidth="1.6" />
          <text x="366" y="138" fill="var(--color-accent)" fontSize="12.5" fontWeight="700">Object 2: hs2</text>
          <text x="366" y="162" fill="var(--text-primary)" fontSize="12.5">ten = &quot;Bình&quot;  •  diem = 8.5</text>
        </g>
      );

    case 'HTML_DOM_TREE':
      return (
        <g>
          <rect x="250" y="12" width="140" height="32" rx="8" fill="var(--color-primary-soft)" stroke={accent} strokeWidth="1.7" />
          <text x="320" y="33" textAnchor="middle" fill="var(--text-primary)" fontSize="13" fontWeight="700">&lt;html&gt; / &lt;body&gt;</text>
          <line x1="320" y1="44" x2="320" y2="68" stroke="var(--text-muted)" strokeWidth="1.5" markerEnd="url(#coding-arrow)" />

          <rect x="235" y="72" width="170" height="32" rx="8" fill="var(--bg-subtle)" stroke="var(--border-default)" strokeWidth="1.5" />
          <text x="320" y="93" textAnchor="middle" fill="var(--text-primary)" fontSize="12.5" fontWeight="700">&lt;article class=&quot;card&quot;&gt;</text>

          {/* 3 nhánh con */}
          <line x1="270" y1="104" x2="120" y2="144" stroke="var(--text-muted)" strokeWidth="1.5" markerEnd="url(#coding-arrow)" />
          <line x1="320" y1="104" x2="320" y2="144" stroke="var(--text-muted)" strokeWidth="1.5" markerEnd="url(#coding-arrow)" />
          <line x1="370" y1="104" x2="520" y2="144" stroke="var(--text-muted)" strokeWidth="1.5" markerEnd="url(#coding-arrow)" />

          <rect x="52" y="148" width="136" height="44" rx="8" fill="var(--bg-success-soft)" stroke="var(--color-success)" strokeWidth="1.5" />
          <text x="120" y="168" textAnchor="middle" fill="var(--text-primary)" fontSize="12.5" fontWeight="700">&lt;h1&gt;</text>
          <text x="120" y="184" textAnchor="middle" fill="var(--text-secondary)" fontSize="11">Tiêu đề chính</text>

          <rect x="252" y="148" width="136" height="44" rx="8" fill="var(--bg-subtle)" stroke="var(--border-default)" strokeWidth="1.5" />
          <text x="320" y="168" textAnchor="middle" fill="var(--text-primary)" fontSize="12.5" fontWeight="700">&lt;p&gt;</text>
          <text x="320" y="184" textAnchor="middle" fill="var(--text-secondary)" fontSize="11">Đoạn văn bản</text>

          <rect x="452" y="148" width="136" height="44" rx="8" fill="var(--color-accent-soft)" stroke="var(--color-accent)" strokeWidth="1.5" />
          <text x="520" y="168" textAnchor="middle" fill="var(--text-primary)" fontSize="12.5" fontWeight="700">&lt;ul&gt; → &lt;li&gt;</text>
          <text x="520" y="184" textAnchor="middle" fill="var(--text-secondary)" fontSize="11">Danh sách mục</text>
        </g>
      );

    case 'CSS_BOX_MODEL':
      return (
        <g>
          {/* Margin */}
          <rect x="64" y="14" width="380" height="184" rx="10" fill="var(--color-accent-soft)" stroke="var(--color-accent)" strokeWidth="1.5" strokeDasharray="5 3" />
          <text x="80" y="34" fill="var(--color-accent)" fontSize="11.5" fontWeight="700">MARGIN (khoảng cách ngoài thẻ)</text>

          {/* Border */}
          <rect x="94" y="44" width="320" height="132" rx="8" fill="var(--bg-subtle)" stroke={accent} strokeWidth="2.2" />
          <text x="110" y="63" fill={accent} fontSize="11.5" fontWeight="700">BORDER (viền 1px • border-radius)</text>

          {/* Padding */}
          <rect x="124" y="74" width="260" height="82" rx="6" fill="var(--bg-success-soft)" stroke="var(--color-success)" strokeWidth="1.4" />
          <text x="140" y="92" fill="var(--color-success)" fontSize="11" fontWeight="700">PADDING (đệm trong)</text>

          {/* Content */}
          <rect x="156" y="102" width="196" height="38" rx="6" fill="var(--bg-surface)" stroke="var(--border-default)" strokeWidth="1.4" />
          <text x="254" y="126" textAnchor="middle" fill="var(--text-primary)" fontSize="13" fontWeight="700">CONTENT (Chữ / Ảnh)</text>

          {/* Ghi chú border-box bên phải */}
          <rect x="464" y="44" width="152" height="132" rx="10" fill="var(--bg-subtle)" stroke="var(--border-default)" strokeWidth="1.4" />
          <text x="540" y="72" textAnchor="middle" fill={accent} fontSize="11.5" fontWeight="700">box-sizing:</text>
          <text x="540" y="90" textAnchor="middle" fill="var(--text-primary)" fontSize="12.5" fontWeight="700">border-box</text>
          <text x="540" y="116" textAnchor="middle" fill="var(--text-secondary)" fontSize="11">Giữ đúng width</text>
          <text x="540" y="133" textAnchor="middle" fill="var(--text-secondary)" fontSize="11">không bị phình khi</text>
          <text x="540" y="150" textAnchor="middle" fill="var(--text-secondary)" fontSize="11">thêm padding/border</text>
        </g>
      );

    case 'VARIABLE_BOX':
    default:
      return (
        <g>
          {/* Hộp biến 1 */}
          <rect x="44" y="42" width="176" height="122" rx="10" fill="var(--color-primary-soft)" stroke={accent} strokeWidth="1.8" />
          <text x="132" y="66" textAnchor="middle" fill={accent} fontSize="12" fontWeight="700">Nhãn biến: ten</text>
          <rect x="68" y="80" width="128" height="46" rx="8" fill="var(--bg-surface)" stroke="var(--border-default)" strokeWidth="1.5" />
          <text x="132" y="109" textAnchor="middle" fill="var(--text-primary)" fontSize="16" fontWeight="700">&quot;Minh&quot;</text>
          <text x="132" y="148" textAnchor="middle" fill="var(--text-muted)" fontSize="11.5">Kiểu: Chuỗi (String)</text>

          {/* Hộp biến 2 — Cập nhật giá trị */}
          <rect x="264" y="42" width="176" height="122" rx="10" fill="var(--bg-success-soft)" stroke="var(--color-success)" strokeWidth="1.8" />
          <text x="352" y="66" textAnchor="middle" fill="var(--color-success)" fontSize="12" fontWeight="700">Nhãn biến: diem</text>
          <rect x="288" y="80" width="128" height="46" rx="8" fill="var(--bg-surface)" stroke="var(--border-default)" strokeWidth="1.5" />
          <text x="352" y="109" textAnchor="middle" fill="var(--text-primary)" fontSize="16" fontWeight="700">8 → 10</text>
          <text x="352" y="148" textAnchor="middle" fill="var(--text-muted)" fontSize="11.5">Ghi đè: diem = diem + 2</text>

          {/* Mũi tên in ra màn hình */}
          <line x1="444" y1="103" x2="486" y2="103" stroke="var(--color-accent)" strokeWidth="2" markerEnd="url(#coding-arrow-warn)" />
          <rect x="490" y="58" width="118" height="90" rx="10" fill="var(--bg-subtle)" stroke="var(--border-default)" strokeWidth="1.5" />
          <text x="549" y="84" textAnchor="middle" fill="var(--text-muted)" fontSize="11" fontWeight="700">MÀN HÌNH</text>
          <text x="549" y="108" textAnchor="middle" fill="var(--text-primary)" fontSize="13" fontWeight="700">Minh • 10</text>
          <text x="549" y="130" textAnchor="middle" fill="var(--color-accent)" fontSize="11">print / cout</text>
        </g>
      );
  }
}

export default function CodingDiagramSvg({ diagramType = 'VARIABLE_BOX', accentColor }) {
  const meta = DIAGRAM_META[diagramType] || DIAGRAM_META.VARIABLE_BOX;

  return (
    <figure className="card-paper overflow-hidden">
      <div className="px-4 py-2.5 bg-subtle border-b border-borderline flex items-center justify-between gap-2">
        <span className="inline-flex items-center gap-2 font-heading text-[13.5px] font-bold text-ink">
          <Layers size={15} strokeWidth={1.75} className="text-primary" aria-hidden="true" />
          <span>{meta.title}</span>
        </span>
        <span className="text-[11px] font-mono text-ink-muted uppercase">{diagramType}</span>
      </div>

      <div className="p-4 bg-surface">
        <svg
          viewBox="0 0 640 212"
          role="img"
          aria-label={meta.title}
          className="w-full h-auto block select-none"
        >
          <defs>
            <marker id="coding-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
              <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--text-muted)" />
            </marker>
            <marker id="coding-arrow-ok" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
              <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--color-success)" />
            </marker>
            <marker id="coding-arrow-warn" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
              <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--color-accent)" />
            </marker>
          </defs>
          {renderDiagramBody(diagramType, accentColor)}
        </svg>
      </div>

      <figcaption className="px-4 py-2.5 bg-subtle/60 border-t border-bordersubtle text-[12px] text-ink-secondary">
        {meta.caption}
      </figcaption>
    </figure>
  );
}
