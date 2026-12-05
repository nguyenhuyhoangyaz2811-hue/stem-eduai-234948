"""
Dữ liệu chuẩn hóa Chương trình GDPT 2018, ánh xạ 3 bộ SGK (KNTT / CTST / CD),
Yêu cầu cần đạt (YCCĐ), 6 bài học 5E THCS (KHTN 8–9 & Toán 9),
3 Đề kiểm tra chuẩn Cấu trúc 2025 Bộ GD&ĐT (3 Phần I–II–III có câu Đúng/Sai chùm 4 ý)
và cột điểm mẫu Thông tư 22 cho lớp NCT-10A1 (STEM-EduAI V5.1).
"""

from __future__ import annotations

import json
import sqlite3
from typing import Any, Dict, List

STEM_CLUB_TEXTBOOK_MAP = {
    "KNTT": "Tài liệu Chủ đề STEM (CV 3089)",
    "CTST": "Tài liệu Chủ đề STEM (CV 3089)",
    "CD": "Tài liệu Chủ đề STEM (CV 3089)",
}

# Backfill chuẩn GDPT 2018 cho toàn bộ 20 bài học hiện có (theo tiêu đề chính xác)
LESSON_GDPT_BACKFILL: Dict[str, Dict[str, Any]] = {
    "Bài 1: Khảo sát quỹ đạo chuyển động ném xiên trong trọng trường": {
        "semester": 1,
        "curriculum_track": "CORE",
        "periods_count": 3,
        "yccd_code": "VL10.CĐ2.06",
        "yccd_text": "Phân tích được chuyển động ném theo hai phương vuông góc; viết được phương trình quỹ đạo, tính tầm xa, độ cao cực đại và nêu được ảnh hưởng của góc ném trong thực tiễn.",
        "textbook_map": {
            "KNTT": "Vật lý 10 KNTT — Bài 12: Chuyển động ném",
            "CTST": "Vật lý 10 CTST — Bài 9: Chuyển động ném",
            "CD": "Vật lý 10 CD — Chủ đề 1, Bài 4: Chuyển động ném",
        },
    },
    "Bài 2: Các yếu tố ảnh hưởng đến tốc độ phản ứng hóa học": {
        "semester": 2,
        "curriculum_track": "CORE",
        "periods_count": 2,
        "yccd_code": "HH10.CĐ6.02",
        "yccd_text": "Giải thích được ảnh hưởng của nồng độ, nhiệt độ, áp suất, diện tích bề mặt và chất xúc tác đến tốc độ phản ứng; vận dụng hệ số nhiệt độ Van't Hoff.",
        "textbook_map": {
            "KNTT": "Hóa học 10 KNTT — Bài 19: Tốc độ phản ứng hóa học",
            "CTST": "Hóa học 10 CTST — Bài 16: Các yếu tố ảnh hưởng đến tốc độ phản ứng",
            "CD": "Hóa học 10 CD — Bài 16: Tốc độ phản ứng hóa học",
        },
    },
    "Bài 3: Thiết kế mạch tổ hợp với cổng logic AND, OR, NOT, XOR": {
        "semester": 2,
        "curriculum_track": "CORE",
        "periods_count": 3,
        "yccd_code": "CN12.ĐT2.03",
        "yccd_text": "Trình bày được chức năng, ký hiệu, bảng chân trị của các cổng logic cơ bản AND, OR, NOT, XOR và thiết kế được mạch tổ hợp đơn giản như mạch cộng nửa.",
        "textbook_map": {
            "KNTT": "Công nghệ 12 KNTT (Điện–Điện tử) — Bài 22: Các cổng logic cơ bản",
            "CTST": "Công nghệ 12 CTST — Chủ đề Điện tử số: Cổng logic tổ hợp",
            "CD": "Công nghệ 12 CD — Bài 18: Kỹ thuật điện tử số và cổng logic",
        },
    },
    "Bài 4: Trực quan hóa đồ thị hàm số bậc hai y = ax^2 + bx + c": {
        "semester": 1,
        "curriculum_track": "CORE",
        "periods_count": 3,
        "yccd_code": "TO10.HS1.03",
        "yccd_text": "Thiết lập được bảng giá trị, vẽ đồ thị Parabol của hàm số bậc hai; xác định đỉnh, trục đối xứng, khoảng đồng biến/nghịch biến và vận dụng giải bài toán thực tiễn.",
        "textbook_map": {
            "KNTT": "Toán 10 KNTT (Tập 2) — Bài 16: Hàm số bậc hai",
            "CTST": "Toán 10 CTST (Tập 1) — Chương 3, Bài 2: Hàm số bậc hai",
            "CD": "Toán 10 CD (Tập 1) — Chương 3, Bài 2: Hàm số bậc hai. Đồ thị và ứng dụng",
        },
    },
    "Bài 5: Tìm kiếm nhị phân (Binary Search) và độ phức tạp O(log n)": {
        "semester": 2,
        "curriculum_track": "CORE",
        "periods_count": 2,
        "yccd_code": "TH11.GT1.02",
        "yccd_text": "Giải thích được thuật toán tìm kiếm nhị phân trên dãy đã sắp xếp, cài đặt và đánh giá độ phức tạp thời gian O(log n) so với tìm kiếm tuần tự.",
        "textbook_map": {
            "KNTT": "Tin học 11 KNTT (CS) — Bài 21: Thuật toán tìm kiếm nhị phân",
            "CTST": "Tin học 11 CTST (CS) — Chủ đề F: Tìm kiếm nhị phân và độ phức tạp",
            "CD": "Tin học 11 CD (CS) — Chủ đề FCS, Bài 2: Tìm kiếm nhị phân",
        },
    },
    "Bài 6: So sánh sắp xếp nổi bọt (Bubble Sort) và sắp xếp chọn (Selection Sort)": {
        "semester": 1,
        "curriculum_track": "CORE",
        "periods_count": 2,
        "yccd_code": "TH11.GT1.03",
        "yccd_text": "Mô tả từng bước và so sánh số phép so sánh, số phép hoán vị của sắp xếp nổi bọt, sắp xếp chọn và sắp xếp chèn với độ phức tạp O(n²).",
        "textbook_map": {
            "KNTT": "Tin học 11 KNTT (CS) — Bài 22: Các thuật toán sắp xếp đơn giản",
            "CTST": "Tin học 11 CTST (CS) — Chủ đề F: Thuật toán sắp xếp cơ sở",
            "CD": "Tin học 11 CD (CS) — Chủ đề FCS, Bài 3: Thuật toán sắp xếp",
        },
    },
    "Bài 7: Định luật Ohm và tính toán cầu phân áp cho cảm biến": {
        "semester": 1,
        "curriculum_track": "CORE",
        "periods_count": 2,
        "yccd_code": "KHTN9.NL2.01",
        "yccd_text": "Phát biểu và vận dụng được định luật Ôm cho đoạn mạch chứa điện trở; tính toán cầu phân áp nối tiếp ứng dụng đọc cảm biến quang trở/nhiệt điện trở.",
        "textbook_map": {
            "KNTT": "KHTN 9 KNTT — Bài 8: Điện trở. Định luật Ohm",
            "CTST": "KHTN 9 CTST — Bài 8: Điện trở — Định luật Ohm",
            "CD": "KHTN 9 CD — Bài 7: Định luật Ohm. Điện trở",
        },
    },
    "Bài 8: Dao động điều hòa và các đặc trưng của hàm hình sin": {
        "semester": 1,
        "curriculum_track": "CORE",
        "periods_count": 3,
        "yccd_code": "VL11.DĐ1.02",
        "yccd_text": "Mô tả được li độ, biên độ, chu kỳ, tần số, tần số góc và pha ban đầu của dao động điều hòa; liên hệ chuyển động tròn đều với đồ thị hàm sin/cos.",
        "textbook_map": {
            "KNTT": "Vật lý 11 KNTT — Bài 2: Mô tả dao động điều hòa",
            "CTST": "Vật lý 11 CTST — Bài 2: Phương trình dao động điều hòa",
            "CD": "Vật lý 11 CD — Chủ đề 1, Bài 1: Dao động điều hòa",
        },
    },
    "Bài 9: Định luật bảo toàn cơ năng trong trường trọng lực": {
        "semester": 2,
        "curriculum_track": "CORE",
        "periods_count": 2,
        "yccd_code": "VL10.NL1.04",
        "yccd_text": "Phân tích được sự chuyển hóa giữa động năng và thế năng trọng trường; phát biểu và vận dụng định luật bảo toàn cơ năng giải bài toán cơ học.",
        "textbook_map": {
            "KNTT": "Vật lý 10 KNTT — Bài 26: Cơ năng và định luật bảo toàn cơ năng",
            "CTST": "Vật lý 10 CTST — Bài 17: Động năng và thế năng. Định luật bảo toàn cơ năng",
            "CD": "Vật lý 10 CD — Chủ đề 3, Bài 3: Bảo toàn cơ năng",
        },
    },
    "Bài 10: Thuật toán tìm đường trên đồ thị lưới (BFS, DFS & Dijkstra)": {
        "semester": 2,
        "curriculum_track": "ELECTIVE_TOPIC",
        "periods_count": 3,
        "yccd_code": "TH11.CĐ3.02",
        "yccd_text": "Biểu diễn được bản đồ lưới thành đồ thị; vận dụng duyệt theo chiều rộng (BFS), chiều sâu (DFS) và thuật toán Dijkstra tìm đường đi ngắn nhất.",
        "textbook_map": {
            "KNTT": "Chuyên đề Tin học 11 KNTT (CS) — Chuyên đề 3: Thực hành kỹ thuật duyệt đồ thị",
            "CTST": "Chuyên đề Tin học 11 CTST (CS) — Chuyên đề 3: Duyệt đồ thị & Đường đi ngắn nhất",
            "CD": "Chuyên đề Tin học 11 CD (CS) — Chuyên đề 3: Các thuật toán trên đồ thị",
        },
    },
    "Bài 11: Quang hình học — Thấu kính hội tụ và thấu kính phân kỳ": {
        "semester": 1,
        "curriculum_track": "CORE",
        "periods_count": 3,
        "yccd_code": "KHTN9.NL1.04",
        "yccd_text": "Vẽ được sơ đồ đường truyền 3 tia sáng đặc biệt qua thấu kính hội tụ/phân kỳ; vận dụng công thức thấu kính xác định vị trí, tính chất và độ phóng đại ảnh.",
        "textbook_map": {
            "KNTT": "KHTN 9 KNTT — Bài 6: Sự tạo ảnh qua thấu kính. Kính lúp",
            "CTST": "KHTN 9 CTST — Bài 6: Sự tạo ảnh qua thấu kính",
            "CD": "KHTN 9 CD — Bài 5: Thấu kính",
        },
    },
    "Bài 12: Vectơ trong mặt phẳng tọa độ Oxy và tích vô hướng": {
        "semester": 1,
        "curriculum_track": "CORE",
        "periods_count": 3,
        "yccd_code": "TO10.HH1.05",
        "yccd_text": "Thực hiện được phép cộng, trừ, tích vô hướng của hai vectơ theo tọa độ Oxy; tính độ dài vectơ, góc giữa hai vectơ và điều kiện vuông góc.",
        "textbook_map": {
            "KNTT": "Toán 10 KNTT (Tập 1) — Bài 11: Tích vô hướng của hai vectơ",
            "CTST": "Toán 10 CTST (Tập 1) — Chương 5, Bài 4: Tích vô hướng của hai vectơ",
            "CD": "Toán 10 CD (Tập 1) — Chương 4, Bài 6: Tích vô hướng của hai vectơ",
        },
    },
    "Bài 13: Quy luật phân ly Mendel và Sơ đồ bảng Punnett": {
        "semester": 2,
        "curriculum_track": "CORE",
        "periods_count": 2,
        "yccd_code": "KHTN9.VS2.02",
        "yccd_text": "Trình bày được thí nghiệm lai một cặp tính trạng của Mendel, lập bảng Punnett giải thích tỷ lệ kiểu gen 1:2:1, kiểu hình 3:1 và ý nghĩa phép lai phân tích.",
        "textbook_map": {
            "KNTT": "KHTN 9 KNTT — Bài 40: Quy luật di truyền của Mendel",
            "CTST": "KHTN 9 CTST — Bài 37: Quy luật phân li của Mendel",
            "CD": "KHTN 9 CD — Bài 35: Khái quát về di truyền học & Quy luật Mendel",
        },
    },
    "Bài 14: Ba định luật Kepler và Quỹ đạo Elip của Hành tinh": {
        "semester": 2,
        "curriculum_track": "ELECTIVE_TOPIC",
        "periods_count": 3,
        "yccd_code": "VL10.CĐ2.02",
        "yccd_text": "Phát biểu và vận dụng ba định luật Kepler mô tả quỹ đạo elip của hành tinh quanh Mặt Trời, biến thiên tốc độ tại cận nhật/viễn nhật và hệ thức T² = a³.",
        "textbook_map": {
            "KNTT": "Chuyên đề Vật lý 10 KNTT — Chuyên đề 2: Trái Đất và bầu trời (Định luật Kepler)",
            "CTST": "Chuyên đề Vật lý 10 CTST — Chuyên đề 2: Chuyển động hành tinh & Kepler",
            "CD": "Chuyên đề Vật lý 10 CD — Chuyên đề 2: Cơ học thiên thể và các định luật Kepler",
        },
    },
    "Bài 15: Chuẩn độ Axit – Bazơ mạnh và Đường cong pH": {
        "semester": 1,
        "curriculum_track": "CORE",
        "periods_count": 3,
        "yccd_code": "HH11.CB1.04",
        "yccd_text": "Tính được pH dung dịch acid mạnh, base mạnh; trình bày nguyên tắc và thực hành chuẩn độ dung dịch HCl bằng NaOH với chất chỉ thị phenolphtalein.",
        "textbook_map": {
            "KNTT": "Hóa học 11 KNTT — Bài 2: Cân bằng trong dung dịch nước (pH & Chuẩn độ)",
            "CTST": "Hóa học 11 CTST — Bài 2: Cân bằng trong dung dịch nước",
            "CD": "Hóa học 11 CD — Bài 2: Sự điện li, pH và chuẩn độ acid – base",
        },
    },
    "Bài 16: Động học Thuận & Ngược Cánh tay Robot 2 Bậc tự do (2-DOF)": {
        "semester": 2,
        "curriculum_track": "STEM_CLUB",
        "periods_count": 4,
        "yccd_code": "CV3089.STEM.01",
        "yccd_text": "Vận dụng kiến thức lượng giác và định lý Cosin thiết lập động học thuận/ngược cho cánh tay robot 2 bậc tự do và khảo sát vùng làm việc hình vành khăn.",
        "textbook_map": STEM_CLUB_TEXTBOOK_MAP,
    },
    "Bài 17: Giao thoa sóng cơ hai nguồn kết hợp": {
        "semester": 1,
        "curriculum_track": "CORE",
        "periods_count": 2,
        "yccd_code": "VL11.SC2.03",
        "yccd_text": "Mô tả được hiện tượng giao thoa hai sóng kết hợp; vận dụng điều kiện cực đại d₂ - d₁ = kλ và cực tiểu d₂ - d₁ = (k + 0,5)λ để xác định vị trí vân giao thoa.",
        "textbook_map": {
            "KNTT": "Vật lý 11 KNTT — Bài 12: Giao thoa sóng",
            "CTST": "Vật lý 11 CTST — Bài 8: Giao thoa sóng",
            "CD": "Vật lý 11 CD — Chủ đề 2, Bài 3: Giao thoa sóng",
        },
    },
    "Bài 18: Phiên mã DNA sang mRNA, Dịch mã & Đột biến điểm": {
        "semester": 1,
        "curriculum_track": "CORE",
        "periods_count": 3,
        "yccd_code": "SH12.DT1.02",
        "yccd_text": "Trình bày được cơ chế phiên mã tổng hợp mRNA, dịch mã chuỗi polypeptide theo bảng mã di truyền 64 codon và phân tích hậu quả đột biến điểm.",
        "textbook_map": {
            "KNTT": "Sinh học 12 KNTT — Bài 2: Sự biểu hiện thông tin di truyền & Bài 4: Đột biến gen",
            "CTST": "Sinh học 12 CTST — Bài 2: Gene, quá trình truyền đạt thông tin di truyền",
            "CD": "Sinh học 12 CD — Bài 2: Phiên mã, dịch mã và đột biến điểm",
        },
    },
    "Bài 19: Bảng Galton, Phân phối Nhị thức và Đường cong Chuẩn Gauss": {
        "semester": 2,
        "curriculum_track": "ELECTIVE_TOPIC",
        "periods_count": 3,
        "yccd_code": "TO12.CĐ1.02",
        "yccd_text": "Tính được xác suất, kỳ vọng μ = np, độ lệch chuẩn của phân phối Nhị thức B(n, p) và quan sát sự hội tụ thực nghiệm về phân phối Chuẩn Gauss.",
        "textbook_map": {
            "KNTT": "Chuyên đề Toán 12 KNTT — Chuyên đề 1: Biến ngẫu nhiên rời rạc & Phân phối Nhị thức",
            "CTST": "Chuyên đề Toán 12 CTST — Chuyên đề 1: Phân phối Nhị thức & ứng dụng",
            "CD": "Chuyên đề Toán 12 CD — Chuyên đề 1: Phép thử Bernoulli & Phân phối xác suất",
        },
    },
    "Bài 20: Nguyên lý Bộ điều khiển Tự động PID trong Robotics": {
        "semester": 2,
        "curriculum_track": "STEM_CLUB",
        "periods_count": 4,
        "yccd_code": "CV3089.STEM.02",
        "yccd_text": "Hiểu vai trò 3 khâu Tỷ lệ (P), Tích phân (I), Vi phân (D) trong hệ điều khiển phản hồi vòng kín; tinh chỉnh Kp, Ki, Kd tối ưu độ vọt lố và sai số xác lập.",
        "textbook_map": STEM_CLUB_TEXTBOOK_MAP,
    },
}

# 6 chủ đề và bài học 5E chuẩn THCS (KHTN 8–9 & Toán 9) gắn trực tiếp các phòng Lab sẵn có (giữ nguyên đúng 20 simulations)
NEW_THCS_TOPICS_V5_1 = [
    (
        1,
        "CHEMISTRY",
        "KHTN 8 — Phân mạch Chất & Biến đổi: Tốc độ phản ứng",
        8,
        "EASY",
        "Nêu được khái niệm tốc độ phản ứng, các yếu tố ảnh hưởng và vai trò của chất xúc tác trong đời sống.",
        9,
    ),
    (
        1,
        "PHYSICS",
        "KHTN 8 — Phân mạch Năng lượng & Biến đổi: Mạch điện cơ bản",
        8,
        "EASY",
        "Mắc được mạch điện đơn giản, phân biệt cường độ dòng điện, hiệu điện thế và tác dụng của dòng điện.",
        10,
    ),
    (
        1,
        "PHYSICS",
        "KHTN 9 — Phân mạch Năng lượng & Biến đổi: Điện học & Định luật Ôm",
        9,
        "MEDIUM",
        "Thiết lập và vận dụng định luật Ôm cho đoạn mạch nối tiếp, song song và tính công suất điện.",
        11,
    ),
    (
        1,
        "PHYSICS",
        "KHTN 9 — Phân mạch Năng lượng & Biến đổi: Quang học Thấu kính",
        9,
        "MEDIUM",
        "Dựng ảnh qua thấu kính hội tụ, thấu kính phân kỳ và giải thích nguyên lý kính lúp, mắt cận/viễn.",
        12,
    ),
    (
        1,
        "BIOLOGY",
        "KHTN 9 — Phân mạch Vật sống: Di truyền học Mendel",
        9,
        "MEDIUM",
        "Giải thích quy luật phân ly một cặp tính trạng của Mendel bằng bảng Punnett và lai phân tích.",
        13,
    ),
    (
        4,
        "APPLIED_MATH",
        "Toán 9 — Hàm số y = ax² và Phương trình bậc hai",
        9,
        "MEDIUM",
        "Khảo sát tính đối xứng của đồ thị Parabol y = ax² (a ≠ 0) và giải phương trình bậc hai một ẩn.",
        5,
    ),
]

NEW_THCS_LESSONS_V5_1: List[Dict[str, Any]] = [
    {
        "topic_title": "KHTN 8 — Phân mạch Chất & Biến đổi: Tốc độ phản ứng",
        "author_id": 3,
        "title": "Tốc độ phản ứng & Chất xúc tác — KHTN 8",
        "duration_min": 25,
        "semester": 1,
        "curriculum_track": "CORE",
        "periods_count": 3,
        "linked_sim_type": "CHEM_REACTION",
        "yccd_code": "KHTN8.CH1.07",
        "yccd_text": "Nêu được khái niệm tốc độ phản ứng; trình bày và thí nghiệm minh họa ảnh hưởng của nồng độ, nhiệt độ, diện tích tiếp xúc và chất xúc tác đến tốc độ phản ứng.",
        "textbook_map": {
            "KNTT": "KHTN 8 KNTT — Bài 7: Tốc độ phản ứng và chất xúc tác",
            "CTST": "KHTN 8 CTST — Bài 6: Tính theo phương trình hóa học & Tốc độ phản ứng",
            "CD": "KHTN 8 CD — Bài 5: Tốc độ phản ứng hóa học",
        },
        "content_md": (
            "# Tốc độ Phản ứng Hóa học & Chất Xúc tác (KHTN 8)\n\n"
            "## 1. Tốc độ phản ứng là gì?\n"
            "Tốc độ phản ứng là đại lượng đặc trưng cho sự **nhanh hay chậm** của một phản ứng hóa học. "
            "Ví dụ: phản ứng đốt cháy gas xảy ra tức thời, còn quá trình gỉ sét của sắt diễn ra chậm trong nhiều ngày.\n\n"
            "## 2. Năm yếu tố làm thay đổi tốc độ phản ứng\n"
            "- **Nhiệt độ ($T$):** Tăng nhiệt độ làm phân tử chuyển động nhanh hơn, số va chạm hiệu quả tăng mạnh.\n"
            "- **Nồng độ ($C$):** Tăng nồng độ chất tham gia làm tăng mật độ hạt trong một đơn vị thể tích.\n"
            "- **Diện tích bề mặt tiếp xúc:** Chẻ nhỏ củi hoặc nghiền nhỏ đá vôi $\\text{CaCO}_3$ giúp phản ứng xảy ra nhanh hơn.\n"
            "- **Áp suất (đối với chất khí):** Tăng áp suất tương đương tăng nồng độ khí.\n"
            "- **Chất xúc tác:** Là chất làm **tăng tốc độ phản ứng** nhưng **không bị tiêu hao** sau phản ứng (ví dụ: enzyme trong nước bọt, $\\text{MnO}_2$ phân hủy $\\text{H}_2\\text{O}_2$)."
        ),
        "engage_prompt": (
            "Khi hầm xương bằng nồi áp suất hoặc chẻ nhỏ củi trước khi nhóm bếp, món ăn chín nhanh hơn hẳn. "
            "Yếu tố nào đã làm tăng tốc độ các phản ứng hóa học trong hai tình huống quen thuộc này?"
        ),
        "concept_check": {
            "question": "Đặc điểm nào sau đây mô tả ĐÚNG về chất xúc tác trong phản ứng hóa học (KHTN 8)?",
            "options": [
                "Làm tăng tốc độ phản ứng và bị biến đổi hoàn toàn thành sản phẩm mới",
                "Làm tăng tốc độ phản ứng nhưng còn nguyên vẹn về khối lượng và tính chất hóa học sau phản ứng",
                "Chỉ làm giảm nhiệt độ dung dịch chứ không đổi tốc độ phản ứng",
            ],
            "correct_index": 1,
            "explanation": "Chất xúc tác giúp hạ năng lượng hoạt hóa làm phản ứng nhanh hơn và được bảo toàn sau khi phản ứng kết thúc.",
        },
    },
    {
        "topic_title": "KHTN 8 — Phân mạch Năng lượng & Biến đổi: Mạch điện cơ bản",
        "author_id": 2,
        "title": "Mạch điện & Năng lượng điện cơ bản — KHTN 8",
        "duration_min": 25,
        "semester": 2,
        "curriculum_track": "CORE",
        "periods_count": 3,
        "linked_sim_type": "OHM_CIRCUIT",
        "yccd_code": "KHTN8.NL3.02",
        "yccd_text": "Vẽ được sơ đồ mạch điện với các ký hiệu chuẩn; đo được cường độ dòng điện bằng ampe kế và hiệu điện thế bằng vôn kế; nêu được quy tắc an toàn điện.",
        "textbook_map": {
            "KNTT": "KHTN 8 KNTT — Bài 22–24: Mạch điện, Cường độ dòng điện và Hiệu điện thế",
            "CTST": "KHTN 8 CTST — Bài 23–25: Tác dụng của dòng điện & Đo cường độ dòng điện",
            "CD": "KHTN 8 CD — Bài 21–22: Mạch điện đơn giản & Đo dòng điện, hiệu điện thế",
        },
        "content_md": (
            "# Mạch điện Đơn giản, Cường độ Dòng điện & Hiệu điện thế (KHTN 8)\n\n"
            "## 1. Dòng điện và chiều quy ước\n"
            "Dòng điện là dòng chuyển dời có hướng của các hạt mang điện. Theo quy ước trong sơ đồ mạch điện, "
            "chiều dòng điện đi từ **cực dương (+)** qua dây dẫn và thiết bị tiêu thụ điện tới **cực âm (−)** của nguồn.\n\n"
            "## 2. Hai đại lượng đo cơ bản trong mạch\n"
            "- **Cường độ dòng điện ($I$, đơn vị Ampe — A):** Đo bằng **Ampe kế** mắc **nối tiếp** với thiết bị cần đo.\n"
            "- **Hiệu điện thế ($U$, đơn vị Vôn — V):** Đo bằng **Vôn kế** mắc **song song** vào hai đầu nguồn hoặc bóng đèn.\n"
            "- Trong mạch kín gồm nguồn $U$ và hai điện trở nối tiếp $R_1, R_2$, dòng điện qua mọi điểm là như nhau ($I = I_1 = I_2$)."
        ),
        "engage_prompt": (
            "Trong phòng thí nghiệm KHTN 8, khi thay pin $1{,}5\\text{ V}$ bằng bộ nguồn $6\\text{ V}$ nối với cùng một bóng đèn pin, "
            "đèn sáng mạnh hơn rõ rệt. Vì sao tăng hiệu điện thế lại làm tăng cường độ dòng điện chạy qua bóng đèn?"
        ),
        "concept_check": {
            "question": "Để đo đúng cường độ dòng điện chạy qua một bóng đèn đang sáng, ta phải mắc Ampe kế theo cách nào?",
            "options": [
                "Mắc nối tiếp với bóng đèn, chốt (+) hướng về cực dương nguồn điện",
                "Mắc song song trực tiếp vào hai cực của nguồn pin",
                "Mắc nối tiếp nhưng không cần quan tâm cực dương hay cực âm",
            ],
            "correct_index": 0,
            "explanation": "Ampe kế có điện trở rất nhỏ nên bắt buộc mắc nối tiếp với thiết bị cần đo để tránh đoản mạch.",
        },
    },
    {
        "topic_title": "KHTN 9 — Phân mạch Năng lượng & Biến đổi: Điện học & Định luật Ôm",
        "author_id": 2,
        "title": "Định luật Ôm & Đoạn mạch — KHTN 9",
        "duration_min": 25,
        "semester": 1,
        "curriculum_track": "CORE",
        "periods_count": 3,
        "linked_sim_type": "OHM_CIRCUIT",
        "yccd_code": "KHTN9.NL2.02",
        "yccd_text": "Thực hiện thí nghiệm kiểm chứng định luật Ôm; tính được điện trở tương đương, cường độ dòng điện và hiệu điện thế của đoạn mạch nối tiếp và song song.",
        "textbook_map": {
            "KNTT": "KHTN 9 KNTT — Bài 8–9: Định luật Ohm & Đoạn mạch nối tiếp, song song",
            "CTST": "KHTN 9 CTST — Bài 8–9: Điện trở, Định luật Ohm & Đoạn mạch",
            "CD": "KHTN 9 CD — Bài 7–8: Định luật Ohm & Đoạn mạch nối tiếp, song song",
        },
        "content_md": (
            "# Định luật Ôm & Đoạn mạch Nối tiếp – Song song (KHTN 9)\n\n"
            "## 1. Hệ thức Định luật Ôm\n"
            "$$I = \\frac{U}{R} \\implies U = I \\cdot R, \\qquad R = \\frac{U}{I}$$\n\n"
            "## 2. So sánh Đoạn mạch Nối tiếp và Song song gồm $R_1, R_2$\n"
            "| Đại lượng | Mắc nối tiếp | Mắc song song |\n"
            "| --- | --- | --- |\n"
            "| Cường độ dòng điện | $I = I_1 = I_2$ | $I = I_1 + I_2$ |\n"
            "| Hiệu điện thế | $U = U_1 + U_2$ | $U = U_1 = U_2$ |\n"
            "| Điện trở tương đương | $R_{\\text{tđ}} = R_1 + R_2$ | $\\dfrac{1}{R_{\\text{tđ}}} = \\dfrac{1}{R_1} + \\dfrac{1}{R_2}$ |"
        ),
        "engage_prompt": (
            "Hệ thống đèn chiếu sáng trong lớp học được mắc song song hay nối tiếp để khi một bóng đèn bị hỏng, "
            "các bóng còn lại vẫn sáng bình thường và đều dùng đúng hiệu điện thế $220\\text{ V}$?"
        ),
        "concept_check": {
            "question": "Mắc nối tiếp hai điện trở $R_1 = 10\\,\\Omega$ và $R_2 = 20\\,\\Omega$ vào nguồn $U = 12\\text{ V}$. Cường độ dòng điện trong mạch chính bằng bao nhiêu?",
            "options": [
                "$0{,}4\\text{ A}$",
                "$1{,}2\\text{ A}$",
                "$1{,}8\\text{ A}$",
            ],
            "correct_index": 0,
            "explanation": "Điện trở tương đương $R_{\\text{tđ}} = 10 + 20 = 30\\,\\Omega$, suy ra $I = \\frac{12}{30} = 0{,}4\\text{ A}$.",
        },
    },
    {
        "topic_title": "KHTN 9 — Phân mạch Năng lượng & Biến đổi: Quang học Thấu kính",
        "author_id": 2,
        "title": "Thấu kính hội tụ & phân kỳ — KHTN 9",
        "duration_min": 25,
        "semester": 1,
        "curriculum_track": "CORE",
        "periods_count": 3,
        "linked_sim_type": "OPTICS_LENS",
        "yccd_code": "KHTN9.NL1.05",
        "yccd_text": "Giải thích được nguyên lý hoạt động của thấu kính hội tụ và phân kỳ; vẽ đường truyền tia sáng đặc biệt, dựng ảnh của vật và tính kích thước ảnh qua thấu kính.",
        "textbook_map": {
            "KNTT": "KHTN 9 KNTT — Bài 5–6: Khúc xạ ánh sáng & Sự tạo ảnh qua thấu kính",
            "CTST": "KHTN 9 CTST — Bài 5–6: Thấu kính hội tụ, phân kỳ & Kính lúp",
            "CD": "KHTN 9 CD — Bài 5–6: Thấu kính và Sự tạo ảnh qua thấu kính",
        },
        "content_md": (
            "# Thấu kính Hội tụ & Thấu kính Phân kỳ (KHTN 9)\n\n"
            "## 1. Hai tia sáng đặc biệt dựng ảnh nhanh\n"
            "- **Tia qua quang tâm $O$:** Truyền thẳng không đổi hướng.\n"
            "- **Tia tới song song trục chính:** Tia ló (hoặc đường kéo dài của tia ló) đi qua tiêu điểm ảnh chính $F'$.\n\n"
            "## 2. Đặc điểm ảnh của vật đặt trước thấu kính\n"
            "- **Thấu kính hội tụ ($f > 0$):** Đặt vật ngoài khoảng tiêu cự ($d > f$) thu được **ảnh thật, ngược chiều**; đặt vật trong khoảng tiêu cự ($d < f$) thu được **ảnh ảo, cùng chiều, lớn hơn vật** (nguyên lý kính lúp).\n"
            "- **Thấu kính phân kỳ ($f < 0$):** Mọi vị trí vật đều cho **ảnh ảo, cùng chiều, nhỏ hơn vật** và nằm trong khoảng tiêu cự."
        ),
        "engage_prompt": (
            "Tại sao kính đeo của bạn bị cận thị lại có phần rìa dày hơn phần giữa (thấu kính phân kỳ), "
            "trong khi kính lúp soi mẫu vật sinh học lại có phần giữa dày hơn phần rìa (thấu kính hội tụ)?"
        ),
        "concept_check": {
            "question": "Đặt vật sáng $AB$ trước thấu kính phân kỳ có tiêu cự $|f| = 15\\text{ cm}$ tại mọi vị trí trước thấu kính, ảnh $A'B'$ thu được luôn có tính chất gì?",
            "options": [
                "Ảnh ảo, cùng chiều và nhỏ hơn vật",
                "Ảnh thật, ngược chiều và lớn hơn vật",
                "Ảnh ảo, ngược chiều và bằng vật",
            ],
            "correct_index": 0,
            "explanation": "Thấu kính phân kỳ luôn tạo ảnh ảo, cùng chiều và nhỏ hơn vật với mọi vị trí vật thật.",
        },
    },
    {
        "topic_title": "KHTN 9 — Phân mạch Vật sống: Di truyền học Mendel",
        "author_id": 3,
        "title": "Quy luật di truyền Mendel — KHTN 9",
        "duration_min": 25,
        "semester": 2,
        "curriculum_track": "CORE",
        "periods_count": 3,
        "linked_sim_type": "MENDEL_GENETICS",
        "yccd_code": "KHTN9.VS2.03",
        "yccd_text": "Nêu được các khái niệm alen, kiểu gen, kiểu hình, trội/lặn; giải thích thí nghiệm lai một cặp tính trạng của Mendel và viết sơ đồ lai đến F₂.",
        "textbook_map": {
            "KNTT": "KHTN 9 KNTT — Bài 40: Quy luật di truyền của Mendel",
            "CTST": "KHTN 9 CTST — Bài 37: Các quy luật di truyền của Mendel",
            "CD": "KHTN 9 CD — Bài 35: Quy luật phân li và phân li độc lập",
        },
        "content_md": (
            "# Quy luật Di truyền Mendel (KHTN 9)\n\n"
            "## 1. Các khái niệm nền tảng\n"
            "- **Kiểu gen (Genotype):** Tổ hợp các alen quy định tính trạng ($AA$: đồng hợp trội, $Aa$: dị hợp, $aa$: đồng hợp lặn).\n"
            "- **Kiểu hình (Phenotype):** Tính trạng biểu hiện ra bên ngoài (hoa tím / hoa trắng; hạt vàng / hạt xanh).\n\n"
            "## 2. Sơ đồ lai một cặp tính trạng chuẩn Mendel\n"
            "- $P_{\\text{t/c}}$: $AA$ (hạt vàng) $\\times$ $aa$ (hạt xanh) $\\Rightarrow$ $F_1$: $100\\%\\;Aa$ (hạt vàng).\n"
            "- $F_1 \\times F_1$: $Aa \\times Aa \\Rightarrow F_2$: kiểu gen $1\\,AA : 2\\,Aa : 1\\,aa$; kiểu hình **$3$ hạt vàng : $1$ hạt xanh**."
        ),
        "engage_prompt": (
            "Vì sao khi lai giống đậu Hà Lan thuần chủng hoa tím với hoa trắng thu được toàn bộ cây $F_1$ hoa tím, "
            "nhưng đến đời $F_2$ hoa trắng lại xuất hiện trở lại với tỷ lệ xấp xỉ $25\\%$?"
        ),
        "concept_check": {
            "question": "Để xác định một cây đậu Hà Lan hạt vàng có kiểu gen đồng hợp $AA$ hay dị hợp $Aa$, Mendel đã dùng phép lai nào?",
            "options": [
                "Lai phân tích với cây mang tính trạng lặn (hạt xanh $aa$)",
                "Cho lai với một cây hạt vàng khác chưa rõ kiểu gen",
                "Cho tự thụ phấn ngẫu nhiên rồi chọn ngẫu nhiên 1 hạt",
            ],
            "correct_index": 0,
            "explanation": "Lai phân tích với cơ thể đồng hợp lặn $aa$: nếu đời con đồng tính (100% trội) là $AA$; nếu phân tính 1:1 là $Aa$.",
        },
    },
    {
        "topic_title": "Toán 9 — Hàm số y = ax² và Phương trình bậc hai",
        "author_id": 3,
        "title": "Hàm số y = ax² và Đồ thị Parabol — Toán 9",
        "duration_min": 25,
        "semester": 2,
        "curriculum_track": "CORE",
        "periods_count": 3,
        "linked_sim_type": "GRAPH_FUNCTION",
        "yccd_code": "TO9.DS3.01",
        "yccd_text": "Thiết lập bảng giá trị, vẽ đồ thị hàm số y = ax² (a ≠ 0), nhận biết tính đối xứng qua trục Oy và vận dụng giải bài toán thực tế về vòm cầu, quỹ đạo.",
        "textbook_map": {
            "KNTT": "Toán 9 KNTT (Tập 2) — Bài 18: Hàm số y = ax² (a ≠ 0)",
            "CTST": "Toán 9 CTST (Tập 2) — Chương 6, Bài 1: Hàm số và đồ thị y = ax²",
            "CD": "Toán 9 CD (Tập 2) — Chương 7, Bài 1: Hàm số y = ax² (a ≠ 0)",
        },
        "content_md": (
            "# Hàm số $y = ax^2\\;(a \\neq 0)$ và Đồ thị Parabol (Toán 9)\n\n"
            "## 1. Tính chất biến thiên và đồ thị Parabol\n"
            "Đồ thị hàm số $y = ax^2\\;(a \\neq 0)$ là một đường cong **Parabol** đi qua gốc tọa độ $O(0; 0)$ và nhận trục tung $Oy$ làm **trục đối xứng**:\n\n"
            "- Khi **$a > 0$**: đồ thị nằm phía trên trục hoành $Ox$, gốc $O(0; 0)$ là điểm thấp nhất (giá trị nhỏ nhất $y_{\\min} = 0$).\n"
            "- Khi **$a < 0$**: đồ thị nằm phía dưới trục hoành $Ox$, gốc $O(0; 0)$ là điểm cao nhất (giá trị lớn nhất $y_{\\max} = 0$).\n\n"
            "## 2. Giao điểm với đường thẳng $y = mx + n$\n"
            "Hoành độ giao điểm của $(P): y = ax^2$ và $(d): y = mx + n$ là nghiệm của phương trình bậc hai $ax^2 - mx - n = 0$."
        ),
        "engage_prompt": (
            "Cổng chào hình Parabol cao $4{,}5\\text{ m}$ và rộng chân cổng $6\\text{ m}$ có thể mô tả bằng phương trình $y = ax^2$ "
            "khi đặt gốc tọa độ ở đỉnh cổng. Làm sao tìm hệ số $a$ để kiểm tra xem xe tải cao $3\\text{ m}$, rộng $2\\text{ m}$ có đi lọt qua cổng không?"
        ),
        "concept_check": {
            "question": "Đồ thị hàm số $y = -\\frac{1}{2}x^2$ đi qua điểm nào sau đây và có đỉnh là điểm cao nhất hay thấp nhất?",
            "options": [
                "Đi qua $A(2; -2)$, gốc $O(0; 0)$ là điểm cao nhất",
                "Đi qua $A(2; 2)$, gốc $O(0; 0)$ là điểm thấp nhất",
                "Đi qua $A(2; -1)$, đồ thị nằm trên trục hoành",
            ],
            "correct_index": 0,
            "explanation": "Thay $x = 2$ cho $y = -\\frac{1}{2}(4) = -2$; vì $a = -\\frac{1}{2} < 0$ nên $O(0;0)$ là điểm cao nhất.",
        },
    },
]

# 3 Đề kiểm tra chuẩn Cấu trúc 2025 của Bộ GD&ĐT (đủ 3 Phần I: MCQ, II: TRUE_FALSE_GROUP 4 ý, III: Trả lời ngắn)
NEW_EXAMS_2025_V5_1: List[Dict[str, Any]] = [
    {
        "lesson_title": "Tốc độ phản ứng & Chất xúc tác — KHTN 8",
        "title": "Đề Kiểm tra Giữa kỳ I — KHTN 8/9 (Tốc độ phản ứng, Điện học & Quang học)",
        "time_limit_min": 45,
        "pass_score": 5.0,
        "grade_level": 8,
        "semester": 1,
        "assessment_type": "GK",
        "exam_format": "STANDARD_2025",
        "questions": [
            {
                "exam_part": 1,
                "question_type": "MCQ",
                "bloom_level": "REMEMBER",
                "difficulty": "EASY",
                "weight": 0.5,
                "content": "Trong phản ứng hóa học, chất xúc tác có vai trò nào sau đây?",
                "option_a": "Làm tăng tốc độ phản ứng và không bị tiêu hao sau phản ứng",
                "option_b": "Làm tăng khối lượng sản phẩm thu được gấp đôi",
                "option_c": "Chỉ làm nguội bình phản ứng để an toàn hơn",
                "option_d": "Ngăn không cho các chất phản ứng tiếp xúc với nhau",
                "correct_option": "A",
                "hint": "Nhớ lại định nghĩa chất xúc tác trong bài KHTN 8.",
                "explanation": "Chất xúc tác làm tăng tốc độ phản ứng bằng cách giảm năng lượng hoạt hóa và được giữ nguyên sau phản ứng.",
            },
            {
                "exam_part": 1,
                "question_type": "MCQ",
                "bloom_level": "UNDERSTAND",
                "difficulty": "EASY",
                "weight": 0.5,
                "content": "Khi nghiền nhỏ viên đá vôi $\\text{CaCO}_3$ thành bột trước khi cho vào dung dịch $\\text{HCl}$, tốc độ thoát khí $\\text{CO}_2$ tăng lên vì nguyên nhân nào?",
                "option_a": "Tăng nồng độ axit HCl",
                "option_b": "Tăng diện tích bề mặt tiếp xúc giữa chất rắn và dung dịch",
                "option_c": "Tăng áp suất khí quyển bên ngoài",
                "option_d": "Bột đá vôi đóng vai trò là chất xúc tác",
                "correct_option": "B",
                "hint": "So sánh tổng diện tích bề mặt giữa 1 viên đá lớn và nhiều hạt bột nhỏ cùng khối lượng.",
                "explanation": "Nghiền nhỏ chất rắn làm tăng mạnh diện tích tiếp xúc, tăng tần suất va chạm giữa các hạt phản ứng.",
            },
            {
                "exam_part": 1,
                "question_type": "MCQ",
                "bloom_level": "UNDERSTAND",
                "difficulty": "MEDIUM",
                "weight": 0.5,
                "content": "Đặt vật sáng $AB$ vuông góc trục chính trước thấu kính phân kỳ. Ảnh $A'B'$ thu được luôn có đặc điểm nào?",
                "option_a": "Ảnh ảo, cùng chiều và nhỏ hơn vật",
                "option_b": "Ảnh thật, ngược chiều và nhỏ hơn vật",
                "option_c": "Ảnh ảo, cùng chiều và lớn hơn vật",
                "option_d": "Ảnh thật, cùng chiều và bằng vật",
                "correct_option": "A",
                "hint": "Kiểm chứng lại trên phòng thí nghiệm Quang hình học với f < 0.",
                "explanation": "Thấu kính phân kỳ luôn tạo ảnh ảo, cùng chiều và nhỏ hơn vật cho mọi vị trí đặt vật thật.",
            },
            {
                "exam_part": 1,
                "question_type": "MCQ",
                "bloom_level": "APPLY",
                "difficulty": "MEDIUM",
                "weight": 0.5,
                "content": "Hai điện trở $R_1 = 6\\,\\Omega$ và $R_2 = 12\\,\\Omega$ mắc song song nhau. Điện trở tương đương $R_{\\text{tđ}}$ của đoạn mạch bằng:",
                "option_a": "$18\\,\\Omega$",
                "option_b": "$9\\,\\Omega$",
                "option_c": "$4\\,\\Omega$",
                "option_d": "$2\\,\\Omega$",
                "correct_option": "C",
                "hint": "Áp dụng $R_{\\text{tđ}} = \\frac{R_1 R_2}{R_1 + R_2}$.",
                "explanation": "Ta có $R_{\\text{tđ}} = \\frac{6 \\times 12}{6 + 12} = \\frac{72}{18} = 4\\,\\Omega$.",
            },
            {
                "exam_part": 2,
                "question_type": "TRUE_FALSE_GROUP",
                "bloom_level": "APPLY",
                "difficulty": "MEDIUM",
                "weight": 2.0,
                "content": (
                    "Một nhóm học sinh làm thí nghiệm cho $2\\text{ g}$ kẽm ($\\text{Zn}$) tác dụng với $50\\text{ mL}$ dung dịch "
                    "$\\text{HCl}\\;1\\text{ M}$ ở hai cốc khác nhau: Cốc 1 dùng kẽm hạt ở $25^\\circ\\text{C}$; "
                    "Cốc 2 dùng kẽm bột ở $45^\\circ\\text{C}$. Xét tính Đúng/Sai của 4 nhận định sau:"
                ),
                "hint": "Đối chiếu từng mệnh đề với 5 yếu tố ảnh hưởng tốc độ phản ứng và phương trình bảo toàn mol khí.",
                "explanation": "Cốc 2 có đồng thời diện tích tiếp xúc lớn hơn và nhiệt độ cao hơn nên tốc độ phản ứng nhanh hơn, nhưng lượng chất tham gia như nhau nên tổng thể tích khí H₂ sau phản ứng bằng nhau.",
                "sub_items": [
                    {
                        "key": "a",
                        "text": "Ở Cốc 2, tốc độ thoát bọt khí $\\text{H}_2$ ban đầu nhanh hơn so với Cốc 1.",
                        "is_true": True,
                        "explanation": "Đúng vì Cốc 2 vừa có diện tích bề mặt lớn hơn (kẽm bột), vừa có nhiệt độ cao hơn ($45^\\circ\\text{C} > 25^\\circ\\text{C}$).",
                    },
                    {
                        "key": "b",
                        "text": "Nhiệt độ tăng làm giảm động năng chuyển động của các phân tử dung dịch $\\text{HCl}$.",
                        "is_true": False,
                        "explanation": "Sai. Tăng nhiệt độ làm tăng động năng và tốc độ chuyển động của các hạt, dẫn tới nhiều va chạm hiệu quả hơn.",
                    },
                    {
                        "key": "c",
                        "text": "Khi phản ứng ở cả hai cốc kết thúc hoàn toàn, tổng thể tích khí $\\text{H}_2$ thu được (đkc) ở hai cốc là bằng nhau.",
                        "is_true": True,
                        "explanation": "Đúng vì khối lượng Zn và số mol HCl ở hai cốc hoàn toàn như nhau; nhiệt độ và kích thước hạt chỉ đổi tốc độ chứ không đổi lượng sản phẩm cuối.",
                    },
                    {
                        "key": "d",
                        "text": "Nếu thêm nước cất vào Cốc 1 để pha loãng dung dịch $\\text{HCl}$ xuống $0{,}5\\text{ M}$ thì phản ứng sẽ xảy ra nhanh hơn.",
                        "is_true": False,
                        "explanation": "Sai. Pha loãng làm giảm nồng độ HCl nên tốc độ phản ứng giảm xuống.",
                    },
                ],
            },
            {
                "exam_part": 2,
                "question_type": "TRUE_FALSE_GROUP",
                "bloom_level": "ANALYZE",
                "difficulty": "HARD",
                "weight": 2.0,
                "content": (
                    "Trong phòng thí nghiệm Quang – Điện KHTN 9, học sinh lắp mạch nối tiếp gồm $R_1 = 10\\,\\Omega$, $R_2 = 20\\,\\Omega$ "
                    "vào nguồn $U = 12\\text{ V}$, đồng thời thí nghiệm với thấu kính hội tụ tiêu cự $f = 12\\text{ cm}$. "
                    "Đánh giá Đúng/Sai cho từng nhận định dưới đây:"
                ),
                "hint": "Tính $I = U/(R_1+R_2)$ và xét công thức thấu kính $1/f = 1/d + 1/d'$.",
                "explanation": "Trong mạch nối tiếp $R_{\\text{tđ}} = 30\\,\\Omega \\Rightarrow I = 0{,}4\\text{ A}$, $U_2 = 8\\text{ V}$. Với thấu kính hội tụ $f = 12\\text{ cm}$, vật ở $d = 24\\text{ cm} = 2f$ cho ảnh thật bằng vật ở $d' = 24\\text{ cm}$.",
                "sub_items": [
                    {
                        "key": "a",
                        "text": "Cường độ dòng điện chạy qua điện trở $R_1$ bằng $0{,}4\\text{ A}$.",
                        "is_true": True,
                        "explanation": "Đúng: $R_{\\text{tđ}} = 10 + 20 = 30\\,\\Omega \\Rightarrow I = I_1 = I_2 = 12/30 = 0{,}4\\text{ A}$.",
                    },
                    {
                        "key": "b",
                        "text": "Hiệu điện thế hai đầu $R_2$ lớn gấp đôi hiệu điện thế hai đầu $R_1$ ($U_2 = 8\\text{ V}$).",
                        "is_true": True,
                        "explanation": "Đúng vì mắc nối tiếp nên $U_1 = 0{,}4 \\times 10 = 4\\text{ V}$ và $U_2 = 0{,}4 \\times 20 = 8\\text{ V}$.",
                    },
                    {
                        "key": "c",
                        "text": "Đặt vật sáng cách thấu kính hội tụ $d = 24\\text{ cm}$ thu được ảnh ảo cùng chiều lớn gấp đôi vật.",
                        "is_true": False,
                        "explanation": "Sai. Vì $d = 24\\text{ cm} = 2f > f$ nên thu được ảnh thật, ngược chiều và có chiều cao bằng vật ($k = -1$).",
                    },
                    {
                        "key": "d",
                        "text": "Khi đưa vật vào vị trí $d = 8\\text{ cm} < f$, thấu kính hội tụ đóng vai trò như kính lúp tạo ảnh ảo lớn hơn vật.",
                        "is_true": True,
                        "explanation": "Đúng. Khi $d < f$, thấu kính hội tụ tạo ảnh ảo, cùng chiều, phóng đại lớn hơn vật.",
                    },
                ],
            },
            {
                "exam_part": 3,
                "question_type": "NUMERIC",
                "bloom_level": "APPLY",
                "difficulty": "MEDIUM",
                "weight": 1.0,
                "content": "Đặt hiệu điện thế $U = 15\\text{ V}$ vào hai đầu một đoạn mạch có điện trở tương đương $R = 30\\,\\Omega$. Tính cường độ dòng điện $I$ chạy qua mạch (đơn vị Ampe).",
                "expected_answer": "0.5",
                "tolerance": 0.01,
                "unit": "A",
                "hint": "Áp dụng định luật Ôm $I = U / R$.",
                "explanation": "Cường độ dòng điện $I = \\frac{15}{30} = 0{,}5\\text{ A}$.",
            },
            {
                "exam_part": 3,
                "question_type": "NUMERIC",
                "bloom_level": "ANALYZE",
                "difficulty": "HARD",
                "weight": 1.0,
                "content": "Đặt một vật sáng trước thấu kính hội tụ có tiêu cự $f = 10\\text{ cm}$ tại vị trí cách thấu kính $d = 15\\text{ cm}$. Khoảng cách từ ảnh thật tới thấu kính $d'$ bằng bao nhiêu cm?",
                "expected_answer": "30",
                "tolerance": 0.1,
                "unit": "cm",
                "hint": "Dùng công thức thấu kính $d' = \\frac{d \\cdot f}{d - f}$.",
                "explanation": "Ta có $d' = \\frac{15 \\times 10}{15 - 10} = \\frac{150}{5} = 30\\text{ cm}$.",
            },
        ],
    },
    {
        "lesson_title": "Bài 1: Khảo sát quỹ đạo chuyển động ném xiên trong trọng trường",
        "title": "Đề Kiểm tra Giữa kỳ I — Vật lý 10 (Chuyển động ném xiên & Động lực học)",
        "time_limit_min": 45,
        "pass_score": 5.0,
        "grade_level": 10,
        "semester": 1,
        "assessment_type": "GK",
        "exam_format": "STANDARD_2025",
        "questions": [
            {
                "exam_part": 1,
                "question_type": "MCQ",
                "bloom_level": "REMEMBER",
                "difficulty": "EASY",
                "weight": 0.5,
                "content": "Trong chuyển động ném xiên (bỏ qua sức cản không khí), hình chiếu chuyển động của vật lên trục nằm ngang $Ox$ là:",
                "option_a": "Chuyển động thẳng đều với vận tốc $v_x = v_0 \\cos\\alpha$",
                "option_b": "Chuyển động rơi tự do với gia tốc $g$",
                "option_c": "Chuyển động chậm dần đều rồi dừng lại",
                "option_d": "Chuyển động tròn đều quanh điểm ném",
                "correct_option": "A",
                "hint": "Trọng lực chỉ tác dụng theo phương thẳng đứng $Oy$, không có thành phần theo $Ox$.",
                "explanation": "Vì $a_x = 0$ nên hình chiếu theo phương ngang $Ox$ là chuyển động thẳng đều $v_x = v_0\\cos\\alpha$.",
            },
            {
                "exam_part": 1,
                "question_type": "MCQ",
                "bloom_level": "UNDERSTAND",
                "difficulty": "EASY",
                "weight": 0.5,
                "content": "Tại điểm cao nhất (đỉnh quỹ đạo Parabol) của vật bị ném xiên lên cao, đại lượng nào sau đây bằng $0$?",
                "option_a": "Gia tốc trọng trường $\\vec{g}$",
                "option_b": "Thành phần vận tốc theo phương thẳng đứng $v_y$",
                "option_c": "Thành phần vận tốc theo phương ngang $v_x$",
                "option_d": "Động năng toàn phần của vật",
                "correct_option": "B",
                "hint": "Tại đỉnh quỹ đạo vật không còn bay lên nữa nhưng vẫn tiến về phía trước.",
                "explanation": "Ở đỉnh quỹ đạo $v_y = 0$, còn $v_x = v_0\\cos\\alpha \\neq 0$ và gia tốc luôn bằng $g$.",
            },
            {
                "exam_part": 1,
                "question_type": "MCQ",
                "bloom_level": "APPLY",
                "difficulty": "MEDIUM",
                "weight": 0.5,
                "content": "Một vật được ném ngang từ độ cao $h = 20\\text{ m}$ với vận tốc đầu $v_0 = 15\\text{ m/s}$, lấy $g = 10\\text{ m/s}^2$. Tầm bay xa $L$ khi vật chạm đất là:",
                "option_a": "$15\\text{ m}$",
                "option_b": "$20\\text{ m}$",
                "option_c": "$30\\text{ m}$",
                "option_d": "$45\\text{ m}$",
                "correct_option": "C",
                "hint": "Tính thời gian rơi $t = \\sqrt{2h/g}$ rồi nhân với $v_0$.",
                "explanation": "Thời gian rơi $t = \\sqrt{\\frac{2 \\times 20}{10}} = 2\\text{ s} \\Rightarrow L = v_0 t = 15 \\times 2 = 30\\text{ m}$.",
            },
            {
                "exam_part": 1,
                "question_type": "MCQ",
                "bloom_level": "UNDERSTAND",
                "difficulty": "MEDIUM",
                "weight": 0.5,
                "content": "Bỏ qua ma sát, khi một con lắc đơn chuyển động từ vị trí biên cao nhất về vị trí cân bằng thấp nhất thì năng lượng chuyển hóa theo chiều nào?",
                "option_a": "Thế năng trọng trường chuyển hóa thành động năng, cơ năng bảo toàn",
                "option_b": "Động năng chuyển hóa thành thế năng, cơ năng giảm dần",
                "option_c": "Cả động năng và thế năng đều tăng đồng thời",
                "option_d": "Cơ năng tăng gấp đôi tại vị trí cân bằng",
                "correct_option": "A",
                "hint": "Độ cao $h$ giảm dần còn tốc độ $v$ tăng dần.",
                "explanation": "Khi đi xuống vị trí cân bằng, thế năng giảm và chuyển hóa hoàn toàn sang động năng, tổng cơ năng không đổi.",
            },
            {
                "exam_part": 2,
                "question_type": "TRUE_FALSE_GROUP",
                "bloom_level": "APPLY",
                "difficulty": "MEDIUM",
                "weight": 2.0,
                "content": (
                    "Trong thí nghiệm bắn vật ném xiên từ mặt đất (bỏ qua sức cản không khí) với vận tốc đầu $v_0 = 20\\text{ m/s}$, "
                    "góc ném $\\alpha = 30^\\circ$ so với phương ngang, lấy $g = 10\\text{ m/s}^2$. Xét tính Đúng/Sai của 4 mệnh đề sau:"
                ),
                "hint": "Tính $v_{0y} = v_0\\sin 30^\\circ = 10\\text{ m/s}$, $T = 2v_{0y}/g$, $H = v_{0y}^2/(2g)$ và $L = v_0^2\\sin(2\\alpha)/g$.",
                "explanation": "Với $v_0=20\\text{ m/s}, \\alpha=30^\\circ, g=10\\text{ m/s}^2$: $T = 2\\text{ s}$, $H = 5\\text{ m}$, tầm xa bằng với góc phụ $60^\\circ$, và tăng góc lên $45^\\circ$ sẽ tăng tầm xa đạt cực đại.",
                "sub_items": [
                    {
                        "key": "a",
                        "text": "Thời gian vật chuyển động từ lúc ném cho tới khi chạm đất là $T = 2\\text{ s}$.",
                        "is_true": True,
                        "explanation": "Đúng: $T = \\frac{2 v_0 \\sin 30^\\circ}{g} = \\frac{2 \\times 20 \\times 0{,}5}{10} = 2\\text{ s}$.",
                    },
                    {
                        "key": "b",
                        "text": "Độ cao cực đại mà vật đạt được so với mặt đất là $H = 10\\text{ m}$.",
                        "is_true": False,
                        "explanation": "Sai: $H = \\frac{v_0^2 \\sin^2 30^\\circ}{2g} = \\frac{400 \\times 0{,}25}{20} = 5\\text{ m}$ (không phải $10\\text{ m}$).",
                    },
                    {
                        "key": "c",
                        "text": "Nếu giữ nguyên $v_0 = 20\\text{ m/s}$ và đổi góc ném thành $60^\\circ$ thì vật rơi trúng cùng tầm xa $L$.",
                        "is_true": True,
                        "explanation": "Đúng vì $30^\\circ + 60^\\circ = 90^\\circ$ là hai góc phụ nhau nên $\\sin(60^\\circ) = \\sin(120^\\circ)$.",
                    },
                    {
                        "key": "d",
                        "text": "Khi thay đổi góc ném lên $45^\\circ$ với cùng $v_0$, tầm ném xa đạt giá trị cực đại là $40\\text{ m}$.",
                        "is_true": True,
                        "explanation": "Đúng: $L_{\\max} = \\frac{v_0^2}{g} = \\frac{400}{10} = 40\\text{ m}$.",
                    },
                ],
            },
            {
                "exam_part": 2,
                "question_type": "TRUE_FALSE_GROUP",
                "bloom_level": "ANALYZE",
                "difficulty": "HARD",
                "weight": 2.0,
                "content": (
                    "Thả rơi tự do một quả cầu khối lượng $m = 0{,}5\\text{ kg}$ từ độ cao $h_0 = 20\\text{ m}$ so với mặt đất "
                    "(chọn gốc thế năng tại mặt đất, $g = 10\\text{ m/s}^2$, bỏ qua lực cản không khí). Xét 4 nhận định sau:"
                ),
                "hint": "Tính cơ năng $W = mgh_0$, thế năng và động năng tại các độ cao trung gian.",
                "explanation": "Cơ năng ban đầu $W = 0{,}5 \\times 10 \\times 20 = 100\\text{ J}$. Tại $h = 10\\text{ m}$ thì $W_t = W_{\\text{đ}} = 50\\text{ J}$. Tốc độ chạm đất $v = \\sqrt{2gh_0} = 20\\text{ m/s}$ độc lập với khối lượng.",
                "sub_items": [
                    {
                        "key": "a",
                        "text": "Cơ năng toàn phần của quả cầu trong suốt quá trình rơi bằng $100\\text{ J}$.",
                        "is_true": True,
                        "explanation": "Đúng: $W = mgh_0 = 0{,}5 \\times 10 \\times 20 = 100\\text{ J}$.",
                    },
                    {
                        "key": "b",
                        "text": "Khi quả cầu rơi tới độ cao $h = 10\\text{ m}$, động năng của nó bằng thế năng trọng trường.",
                        "is_true": True,
                        "explanation": "Đúng: tại $h = 10\\text{ m}$, $W_t = 50\\text{ J} \\Rightarrow W_{\\text{đ}} = 100 - 50 = 50\\text{ J}$.",
                    },
                    {
                        "key": "c",
                        "text": "Nếu thay bằng quả cầu nặng $2\\text{ kg}$ thả từ cùng độ cao $20\\text{ m}$ thì tốc độ chạm đất tăng gấp 4 lần.",
                        "is_true": False,
                        "explanation": "Sai. Tốc độ chạm đất $v = \\sqrt{2gh_0} = 20\\text{ m/s}$ không phụ thuộc khối lượng vật.",
                    },
                    {
                        "key": "d",
                        "text": "Ngay trước khi chạm đất, toàn bộ thế năng ban đầu đã chuyển hóa thành động năng và $v = 20\\text{ m/s}$.",
                        "is_true": True,
                        "explanation": "Đúng: $v = \\sqrt{2 \\times 10 \\times 20} = 20\\text{ m/s}$.",
                    },
                ],
            },
            {
                "exam_part": 3,
                "question_type": "NUMERIC",
                "bloom_level": "APPLY",
                "difficulty": "MEDIUM",
                "weight": 1.0,
                "content": "Ném xiên một vật với $v_0 = 40\\text{ m/s}$ dưới góc $\\alpha = 45^\\circ$, lấy $g = 10\\text{ m/s}^2$. Tầm ném xa cực đại $L$ bằng bao nhiêu mét?",
                "expected_answer": "160",
                "tolerance": 0.2,
                "unit": "m",
                "hint": "Áp dụng $L = \\frac{v_0^2 \\sin 90^\\circ}{g}$.",
                "explanation": "$L = \\frac{40^2 \\times 1}{10} = 160\\text{ m}$.",
            },
            {
                "exam_part": 3,
                "question_type": "NUMERIC",
                "bloom_level": "ANALYZE",
                "difficulty": "HARD",
                "weight": 1.0,
                "content": "Ném thẳng đứng một vật từ mặt đất lên cao với vận tốc đầu $v_0 = 30\\text{ m/s}$, lấy $g = 10\\text{ m/s}^2$. Bỏ qua sức cản không khí, độ cao cực đại $H$ vật đạt được là bao nhiêu mét?",
                "expected_answer": "45",
                "tolerance": 0.1,
                "unit": "m",
                "hint": "Sử dụng bảo toàn cơ năng $\\frac{1}{2}v_0^2 = g H$.",
                "explanation": "$H = \\frac{v_0^2}{2g} = \\frac{900}{20} = 45\\text{ m}$.",
            },
        ],
    },
    {
        "lesson_title": "Bài 4: Trực quan hóa đồ thị hàm số bậc hai y = ax^2 + bx + c",
        "title": "Đề Kiểm tra Cuối kỳ I — Toán & Tin học 10 (Hàm số bậc hai, Vectơ & Thuật toán)",
        "time_limit_min": 60,
        "pass_score": 5.0,
        "grade_level": 10,
        "semester": 1,
        "assessment_type": "CK",
        "exam_format": "STANDARD_2025",
        "questions": [
            {
                "exam_part": 1,
                "question_type": "MCQ",
                "bloom_level": "REMEMBER",
                "difficulty": "EASY",
                "weight": 0.5,
                "content": "Trục đối xứng của Parabol $(P): y = ax^2 + bx + c\\;(a \\neq 0)$ có phương trình là:",
                "option_a": "$x = -\\dfrac{b}{2a}$",
                "option_b": "$x = \\dfrac{b}{2a}$",
                "option_c": "$x = -\\dfrac{b}{a}$",
                "option_d": "$y = -\\dfrac{\\Delta}{4a}$",
                "correct_option": "A",
                "hint": "Trục đối xứng đi qua hoành độ đỉnh $I$ của Parabol.",
                "explanation": "Đỉnh Parabol là $I\\left(-\\frac{b}{2a}; -\\frac{\\Delta}{4a}\\right)$ nên trục đối xứng là đường thẳng $x = -\\frac{b}{2a}$.",
            },
            {
                "exam_part": 1,
                "question_type": "MCQ",
                "bloom_level": "UNDERSTAND",
                "difficulty": "EASY",
                "weight": 0.5,
                "content": "Trong mặt phẳng tọa độ $Oxy$, hai vectơ khác $\\vec{0}$ là $\\vec{u} = (a_1; a_2)$ và $\\vec{v} = (b_1; b_2)$ vuông góc với nhau khi và chỉ khi:",
                "option_a": "$a_1 b_1 + a_2 b_2 = 0$",
                "option_b": "$a_1 b_2 - a_2 b_1 = 0$",
                "option_c": "$a_1 + b_1 = a_2 + b_2$",
                "option_d": "$a_1 b_1 + a_2 b_2 = 1$",
                "correct_option": "A",
                "hint": "Hai vectơ vuông góc khi tích vô hướng $\\vec{u} \\cdot \\vec{v} = 0$.",
                "explanation": "Vì $\\cos 90^\\circ = 0$ nên $\\vec{u} \\perp \\vec{v} \\iff \\vec{u} \\cdot \\vec{v} = a_1 b_1 + a_2 b_2 = 0$.",
            },
            {
                "exam_part": 1,
                "question_type": "MCQ",
                "bloom_level": "REMEMBER",
                "difficulty": "EASY",
                "weight": 0.5,
                "content": "Độ phức tạp thời gian trường hợp xấu nhất của thuật toán Tìm kiếm nhị phân (Binary Search) trên mảng $n$ phần tử đã sắp xếp là:",
                "option_a": "$\\mathcal{O}(1)$",
                "option_b": "$\\mathcal{O}(\\log_2 n)$",
                "option_c": "$\\mathcal{O}(n)$",
                "option_d": "$\\mathcal{O}(n^2)$",
                "correct_option": "B",
                "hint": "Mỗi bước lặp loại bỏ một nửa số phần tử.",
                "explanation": "Số bước so sánh tối đa là $\\lfloor \\log_2 n \\rfloor + 1$, ứng với $\\mathcal{O}(\\log_2 n)$.",
            },
            {
                "exam_part": 1,
                "question_type": "MCQ",
                "bloom_level": "APPLY",
                "difficulty": "MEDIUM",
                "weight": 0.5,
                "content": "Cho hai vectơ $\\vec{u} = (2; -1)$ và $\\vec{v} = (3; 4)$. Tích vô hướng $\\vec{u} \\cdot \\vec{v}$ bằng:",
                "option_a": "$2$",
                "option_b": "$10$",
                "option_c": "$-2$",
                "option_d": "$5$",
                "correct_option": "A",
                "hint": "Tính $2 \\cdot 3 + (-1) \\cdot 4$.",
                "explanation": "$\\vec{u} \\cdot \\vec{v} = 2 \\times 3 + (-1) \\times 4 = 6 - 4 = 2$.",
            },
            {
                "exam_part": 2,
                "question_type": "TRUE_FALSE_GROUP",
                "bloom_level": "APPLY",
                "difficulty": "MEDIUM",
                "weight": 2.0,
                "content": (
                    "Cho hàm số bậc hai $y = x^2 - 4x + 3$ có đồ thị là Parabol $(P)$. "
                    "Hãy xác định tính Đúng/Sai cho từng khẳng định dưới đây:"
                ),
                "hint": "Xác định hệ số $a=1, b=-4, c=3$, tọa độ đỉnh $I$ và nghiệm phương trình $x^2 - 4x + 3 = 0$.",
                "explanation": "Parabol có $a = 1 > 0$ (quay lên), đỉnh $I(2; -1)$, đồng biến trên $(2; +\\infty)$ và cắt $Ox$ tại $x=1, x=3$.",
                "sub_items": [
                    {
                        "key": "a",
                        "text": "Đồ thị $(P)$ có tọa độ đỉnh là $I(2; -1)$.",
                        "is_true": True,
                        "explanation": "Đúng: $x_I = -(-4)/(2\\cdot 1) = 2$, thay vào $y_I = 4 - 8 + 3 = -1$.",
                    },
                    {
                        "key": "b",
                        "text": "Hàm số đồng biến trên khoảng $(-\\infty; 2)$ và nghịch biến trên $(2; +\\infty)$.",
                        "is_true": False,
                        "explanation": "Sai. Vì $a = 1 > 0$ nên hàm số nghịch biến trên $(-\\infty; 2)$ và đồng biến trên $(2; +\\infty)$.",
                    },
                    {
                        "key": "c",
                        "text": "Parabol $(P)$ cắt trục hoành $Ox$ tại hai điểm phân biệt $A(1; 0)$ và $B(3; 0)$.",
                        "is_true": True,
                        "explanation": "Đúng: $x^2 - 4x + 3 = (x - 1)(x - 3) = 0 \\iff x = 1$ hoặc $x = 3$.",
                    },
                    {
                        "key": "d",
                        "text": "Giá trị nhỏ nhất của hàm số trên $\\mathbb{R}$ bằng $-1$, đạt được khi $x = 2$.",
                        "is_true": True,
                        "explanation": "Đúng: $y = (x - 2)^2 - 1 \\ge -1$ với mọi $x \\in \\mathbb{R}$.",
                    },
                ],
            },
            {
                "exam_part": 2,
                "question_type": "TRUE_FALSE_GROUP",
                "bloom_level": "ANALYZE",
                "difficulty": "HARD",
                "weight": 2.0,
                "content": (
                    "Xét mảng số nguyên đã sắp tăng dần `A = [3, 7, 11, 15, 19, 23, 27, 31]` ($n = 8$, chỉ số $0..7$) "
                    "và hai thuật toán Tìm kiếm nhị phân, Selection Sort. Đánh giá Đúng/Sai của 4 phát biểu:"
                ),
                "hint": "Mô phỏng bước `mid = (left + right) // 2` và kiểm tra công thức số phép so sánh $n(n-1)/2$.",
                "explanation": "Mảng 8 phần tử đã sắp xếp dùng tìm kiếm nhị phân cần tối đa 4 lần so sánh; Selection Sort luôn thực hiện $8\\cdot 7/2 = 28$ phép so sánh và tối đa 7 phép hoán vị.",
                "sub_items": [
                    {
                        "key": "a",
                        "text": "Khi tìm khóa $K = 23$ bằng tìm kiếm nhị phân, phần tử ở bước kiểm tra đầu tiên (`mid = 3`) là $A[3] = 15$.",
                        "is_true": True,
                        "explanation": "Đúng: `(0 + 7) // 2 = 3`, phần tử tại chỉ số 3 là `15`.",
                    },
                    {
                        "key": "b",
                        "text": "Tìm kiếm nhị phân có thể chạy trực tiếp trên mảng chưa sắp xếp mà vẫn đảm bảo kết quả đúng.",
                        "is_true": False,
                        "explanation": "Sai. Điều kiện tiên quyết bắt buộc của Binary Search là dãy đã được sắp xếp đơn điệu.",
                    },
                    {
                        "key": "c",
                        "text": "Với $n = 8$, Selection Sort thực hiện đúng $28$ phép so sánh giữa các phần tử.",
                        "is_true": True,
                        "explanation": "Đúng: $S(8) = \\frac{8 \\times 7}{2} = 28$ phép so sánh.",
                    },
                    {
                        "key": "d",
                        "text": "Số phép so sánh tối đa của tìm kiếm nhị phân trên mảng $n = 8$ phần tử là $\\lfloor \\log_2 8 \\rfloor + 1 = 4$.",
                        "is_true": True,
                        "explanation": "Đúng: $\\log_2 8 = 3$, cộng 1 bằng $4$ phép so sánh tối đa.",
                    },
                ],
            },
            {
                "exam_part": 3,
                "question_type": "NUMERIC",
                "bloom_level": "APPLY",
                "difficulty": "MEDIUM",
                "weight": 1.0,
                "content": "Trong mặt phẳng $Oxy$, cho vectơ $\\vec{a} = (6; 8)$. Độ dài $|\\vec{a}|$ của vectơ bằng bao nhiêu?",
                "expected_answer": "10",
                "tolerance": 0.01,
                "unit": None,
                "hint": "Tính $\\sqrt{6^2 + 8^2}$.",
                "explanation": "$|\\vec{a}| = \\sqrt{6^2 + 8^2} = \\sqrt{100} = 10$.",
            },
            {
                "exam_part": 3,
                "question_type": "NUMERIC",
                "bloom_level": "ANALYZE",
                "difficulty": "HARD",
                "weight": 1.0,
                "content": "Cho Parabol $(P): y = -x^2 + 6x - 5$. Tung độ đỉnh $y_I$ (giá trị lớn nhất của hàm số) bằng bao nhiêu?",
                "expected_answer": "4",
                "tolerance": 0.01,
                "unit": None,
                "hint": "Tìm hoành độ đỉnh $x_I = -b/(2a) = 3$, rồi thay vào phương trình Parabol.",
                "explanation": "$x_I = -\\frac{6}{-2} = 3 \\implies y_I = -9 + 18 - 5 = 4$.",
            },
        ],
    },
]

# Điểm mẫu Thông tư 22 khởi tạo cho lớp NCT-10A1 (chỉ seed 1 lần khi lớp chưa có bản ghi manual grades)
SEED_MANUAL_GRADES_NCT10A1 = [
    ("hs_nhu", 1, "TX", 7.5, "Phiếu thực hành Lab Ném xiên (đo 3 góc phụ nhau)", "Ghi chép số liệu rõ ràng"),
    ("hs_nhu", 1, "TX", 7.0, "Thực hành KHTN 8: Khảo sát tốc độ phản ứng", "Hoàn thành đúng hạn"),
    ("hs_nhu", 1, "GK", 6.5, "Đánh giá Giữa kỳ I — Thực nghiệm STEM cơ bản", "Cần luyện thêm phần vận dụng cao"),
    ("hs_khang", 1, "TX", 9.0, "Phiếu thực hành Lab Ném xiên (đo 3 góc phụ nhau)", "Phân tích tốt sai số thực nghiệm"),
    ("hs_khang", 1, "TX", 8.5, "Báo cáo khảo sát giao thoa sóng 2 nguồn", "Trình bày công thức KaTeX chuẩn"),
    ("hs_khang", 1, "GK", 8.5, "Đánh giá Giữa kỳ I — Thực nghiệm STEM nâng cao", "Đạt mức Tốt theo Thông tư 22"),
    ("hs_khanh", 1, "TX", 7.5, "Phiếu thực hành Lab Ném xiên (đo 3 góc phụ nhau)", "Hoàn thành đủ 3 phép đo"),
    ("hs_khanh", 1, "TX", 8.0, "Bài tập đồ thị Parabol & Vectơ 2D", "Tư duy hình học tốt"),
    ("hs_khanh", 1, "GK", 7.0, "Đánh giá Giữa kỳ I — Thực nghiệm STEM cơ bản", "Đạt mức Khá, tiếp tục phát huy"),
]


def seed_v5_1_gdpt2018_content(conn: sqlite3.Connection) -> None:
    """Backfill metadata GDPT 2018 cho 20 bài cũ + nạp 6 bài THCS KHTN 8–9/Toán 9 + 3 đề 2025 + điểm TT22."""
    # Đợi đủ 20 bài học V5.0 được nạp trước để giữ nguyên ID 1..20
    lesson20 = conn.execute(
        "SELECT lesson_id FROM lessons WHERE title = ?",
        ("Bài 20: Nguyên lý Bộ điều khiển Tự động PID trong Robotics",),
    ).fetchone()
    if not lesson20:
        return

    # 1. Backfill GDPT 2018 cho 20 bài học hiện có (idempotent)
    for title, meta in LESSON_GDPT_BACKFILL.items():
        conn.execute(
            """
            UPDATE lessons
            SET semester = ?,
                curriculum_track = ?,
                periods_count = ?,
                yccd_code = COALESCE(NULLIF(yccd_code, ''), ?),
                yccd_text = COALESCE(NULLIF(yccd_text, ''), ?),
                textbook_map_json = COALESCE(NULLIF(textbook_map_json, ''), ?)
            WHERE title = ?
            """,
            (
                meta["semester"],
                meta["curriculum_track"],
                meta["periods_count"],
                meta["yccd_code"],
                meta["yccd_text"],
                json.dumps(meta["textbook_map"], ensure_ascii=False),
                title,
            ),
        )

    # 2. Seed 6 chủ đề & bài học 5E THCS (KHTN 8–9 & Toán 9) gắn đúng phòng mô phỏng sẵn có
    disc_map = {
        r["code"]: r["discipline_id"]
        for r in conn.execute("SELECT discipline_id, code FROM disciplines").fetchall()
    }
    sim_by_type = {
        r["sim_type"]: r["sim_id"]
        for r in conn.execute("SELECT sim_id, sim_type FROM simulations ORDER BY sim_id ASC").fetchall()
    }

    for subject_id, disc_code, title, grade, diff, goal, order in NEW_THCS_TOPICS_V5_1:
        exists = conn.execute(
            "SELECT topic_id FROM topics WHERE subject_id = ? AND title = ?",
            (subject_id, title),
        ).fetchone()
        if not exists:
            conn.execute(
                """
                INSERT INTO topics (subject_id, title, grade_level, difficulty, learning_goal, display_order, discipline_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (subject_id, title, grade, diff, goal, order, disc_map.get(disc_code)),
            )

    for item in NEW_THCS_LESSONS_V5_1:
        topic_row = conn.execute(
            "SELECT topic_id FROM topics WHERE title = ?", (item["topic_title"],)
        ).fetchone()
        if not topic_row:
            continue
        linked_sim_id = sim_by_type.get(item.get("linked_sim_type", ""))
        exists = conn.execute(
            "SELECT lesson_id FROM lessons WHERE title = ?", (item["title"],)
        ).fetchone()
        if not exists:
            conn.execute(
                """
                INSERT INTO lessons (
                    topic_id, author_id, title, content_md, duration_min, status,
                    engage_prompt, concept_check_json,
                    semester, curriculum_track, yccd_code, yccd_text, textbook_map_json,
                    periods_count, linked_sim_id
                )
                VALUES (?, ?, ?, ?, ?, 'PUBLISHED', ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    topic_row["topic_id"],
                    item["author_id"],
                    item["title"],
                    item["content_md"],
                    item["duration_min"],
                    item["engage_prompt"],
                    json.dumps(item["concept_check"], ensure_ascii=False),
                    item["semester"],
                    item["curriculum_track"],
                    item["yccd_code"],
                    item["yccd_text"],
                    json.dumps(item["textbook_map"], ensure_ascii=False),
                    item["periods_count"],
                    linked_sim_id,
                ),
            )
        else:
            conn.execute(
                """
                UPDATE lessons
                SET linked_sim_id = COALESCE(linked_sim_id, ?)
                WHERE lesson_id = ?
                """,
                (linked_sim_id, exists["lesson_id"]),
            )

    # 3. Backfill grade_level & semester cho các đề kiểm tra hiện có dựa trên bài học gắn kết
    conn.execute(
        """
        UPDATE quizzes
        SET grade_level = COALESCE(
                (SELECT t.grade_level FROM lessons l JOIN topics t ON t.topic_id = l.topic_id WHERE l.lesson_id = quizzes.lesson_id),
                grade_level
            ),
            semester = COALESCE(
                (SELECT l.semester FROM lessons l WHERE l.lesson_id = quizzes.lesson_id),
                semester
            )
        WHERE quiz_id <= 10
        """
    )

    # 4. Seed 3 Đề kiểm tra chuẩn Cấu trúc 2025 của Bộ GD&ĐT (đủ 3 Phần I, II, III)
    for exam in NEW_EXAMS_2025_V5_1:
        lesson_row = conn.execute(
            "SELECT lesson_id FROM lessons WHERE title = ?", (exam["lesson_title"],)
        ).fetchone()
        if not lesson_row:
            continue

        existing_quiz = conn.execute(
            "SELECT quiz_id FROM quizzes WHERE title = ?", (exam["title"],)
        ).fetchone()
        if existing_quiz:
            quiz_id = existing_quiz["quiz_id"]
        else:
            cur = conn.execute(
                """
                INSERT INTO quizzes (
                    lesson_id, title, time_limit_min, pass_score, is_active,
                    grade_level, semester, assessment_type, exam_format
                )
                VALUES (?, ?, ?, ?, 1, ?, ?, ?, ?)
                """,
                (
                    lesson_row["lesson_id"],
                    exam["title"],
                    exam["time_limit_min"],
                    exam["pass_score"],
                    exam["grade_level"],
                    exam["semester"],
                    exam["assessment_type"],
                    exam["exam_format"],
                ),
            )
            quiz_id = cur.lastrowid

        for q in exam["questions"]:
            q_exists = conn.execute(
                "SELECT 1 FROM questions WHERE quiz_id = ? AND content = ?",
                (quiz_id, q["content"]),
            ).fetchone()
            if q_exists:
                continue

            qtype = q["question_type"]
            sub_items = q.get("sub_items")
            sub_items_json = json.dumps(sub_items, ensure_ascii=False) if sub_items else None

            if qtype == "TRUE_FALSE_GROUP" and sub_items:
                opt_a = sub_items[0]["text"][:250]
                opt_b = sub_items[1]["text"][:250]
                opt_c = sub_items[2]["text"][:250]
                opt_d = sub_items[3]["text"][:250]
                correct_opt = "A"
                expected_ans = "".join("T" if it["is_true"] else "F" for it in sub_items)
            else:
                opt_a = q.get("option_a") or "-"
                opt_b = q.get("option_b") or "-"
                opt_c = q.get("option_c") or "-"
                opt_d = q.get("option_d") or "-"
                correct_opt = q.get("correct_option") or "A"
                expected_ans = q.get("expected_answer")

            conn.execute(
                """
                INSERT INTO questions (
                    quiz_id, content, option_a, option_b, option_c, option_d,
                    correct_option, difficulty, weight, explanation,
                    question_type, expected_answer, tolerance, unit, hint,
                    bloom_level, exam_part, sub_items_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    quiz_id,
                    q["content"],
                    opt_a,
                    opt_b,
                    opt_c,
                    opt_d,
                    correct_opt,
                    q["difficulty"],
                    q["weight"],
                    q["explanation"],
                    qtype,
                    expected_ans,
                    q.get("tolerance", 0.0),
                    q.get("unit"),
                    q.get("hint"),
                    q["bloom_level"],
                    q["exam_part"],
                    sub_items_json,
                ),
            )

    # 5. Seed cột điểm thường xuyên / giữa kỳ Thông tư 22 mẫu cho lớp NCT-10A1 (chỉ nạp khi lớp chưa có bản ghi)
    cls_row = conn.execute(
        "SELECT class_id, teacher_id FROM classrooms WHERE join_code = 'NCT-10A1'"
    ).fetchone()
    if cls_row:
        existing_cnt = conn.execute(
            "SELECT COUNT(*) AS c FROM classroom_manual_grades WHERE class_id = ?",
            (cls_row["class_id"],),
        ).fetchone()["c"]
        if existing_cnt == 0:
            for uname, sem, atype, score_val, title, note in SEED_MANUAL_GRADES_NCT10A1:
                u = conn.execute("SELECT user_id FROM users WHERE username = ?", (uname,)).fetchone()
                if not u:
                    continue
                conn.execute(
                    """
                    INSERT INTO classroom_manual_grades
                        (class_id, user_id, semester, assessment_type, score, title, note, graded_by)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        cls_row["class_id"],
                        u["user_id"],
                        sem,
                        atype,
                        score_val,
                        title,
                        note,
                        cls_row["teacher_id"],
                    ),
                )
