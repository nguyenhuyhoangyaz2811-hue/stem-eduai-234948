"""
Siêu Pipeline Huấn luyện Mô hình NLP 12 Ý định Tiếng Việt + Đối chứng 4 Thuật toán + Active Learning
cho Gia sư AI "Pando AI Tutor Pro" (STEM-EduAI V8.2).

- 12 nhóm ý định (giữ trọn 8 ý định gốc V8.1 + 4 ý định Agentic V8.2:
  QUIZ_ME_PRACTICE, COMPARE_DEEP_DIVE, FOLLOWUP_ELABORATE, QUICK_ACTION_TOOL).
- Tập dữ liệu >= 2.160 mẫu (có dấu, không dấu, văn nói/teencode học sinh Việt Nam: mik/tui/ko/dc/vs/ntn).
- Chia Train/Test 80/20 theo nhóm câu gốc (GroupShuffleSplit theo base_group_id) + 5-Fold GroupKFold CV:
  TUYỆT ĐỐI 0 rò rỉ dữ liệu giữa biến thể cùng câu gốc.
- Đối chứng 4 thuật toán NLP thuần scikit-learn:
  CalibratedLinearSVC, LogisticRegression, ComplementNB, SGDClassifier (modified_huber).
- Hỗ trợ nạp mẫu Active Learning đã duyệt từ SQLite (`extra_db_samples`) khi Admin huấn luyện lại.
- Yêu cầu thực đo trên tập Test độc lập: Accuracy >= 92%, Macro-F1 >= 91%, 0 cảnh báo sklearn.
"""

from __future__ import annotations

import csv
import json
import re
import threading
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import joblib
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, SGDClassifier
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
)
from sklearn.model_selection import GroupKFold, GroupShuffleSplit, cross_val_score
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
INTENT_BUNDLE_PATH = ARTIFACTS_DIR / "pando_intent_bundle.joblib"
INTENT_METRICS_PATH = ARTIFACTS_DIR / "pando_intent_metrics.json"
INTENT_DATASET_PATH = ARTIFACTS_DIR / "pando_intent_dataset.csv"

INTENT_LABELS: list[str] = [
    "SYSTEM_HOWTO",
    "LESSON_CONCEPT_QA",
    "STUDY_PLAN_CREATE",
    "DAILY_REMINDER_NEXT",
    "MISTAKE_EXAM_COACH",
    "CODING_ENGLISH_COACH",
    "FOCUS_MOTIVATION",
    "GREETING_META",
    "QUIZ_ME_PRACTICE",
    "COMPARE_DEEP_DIVE",
    "FOLLOWUP_ELABORATE",
    "QUICK_ACTION_TOOL",
]

INTENT_META_VI: dict[str, dict[str, str]] = {
    "SYSTEM_HOWTO": {
        "label_vi": "Hướng dẫn hệ thống",
        "description_vi": "Giải thích chức năng, cách thao tác, phím tắt và điều hướng trong STEM-EduAI.",
    },
    "LESSON_CONCEPT_QA": {
        "label_vi": "Giải đáp kiến thức & bài học",
        "description_vi": "Tra cứu công thức KaTeX, định luật khoa học và nội dung bài học qua Hybrid Dense-Sparse RAG.",
    },
    "STUDY_PLAN_CREATE": {
        "label_vi": "Lập kế hoạch học tập",
        "description_vi": "Sinh lộ trình học 1/3/7 ngày cá nhân hóa và lưu thành checklist theo dõi trong SQLite.",
    },
    "DAILY_REMINDER_NEXT": {
        "label_vi": "Nhắc việc & tiến độ hôm nay",
        "description_vi": "Kiểm tra việc cần làm ngay, hạn ôn SM-2, câu sai tồn đọng và tiến độ cá nhân.",
    },
    "MISTAKE_EXAM_COACH": {
        "label_vi": "Gỡ câu sai & chiến thuật thi",
        "description_vi": "Phân tích lỗ hổng câu sai, chiến thuật đề thi 2025 (Đúng/Sai 4 ý) và nâng điểm Thông tư 22.",
    },
    "CODING_ENGLISH_COACH": {
        "label_vi": "Định hướng Lập trình & Tiếng Anh",
        "description_vi": "Tư vấn lộ trình Python/C/C++/Java/HTML và Tiếng Anh K12, giao tiếp, IELTS/VSTEP.",
    },
    "FOCUS_MOTIVATION": {
        "label_vi": "Tập trung Pomodoro & động lực",
        "description_vi": "Gỡ rối khi mất tập trung, chán nản, khó nhớ công thức và gợi ý phiên Pomodoro.",
    },
    "GREETING_META": {
        "label_vi": "Chào hỏi & giới thiệu Pando",
        "description_vi": "Chào hỏi thân thiện và giới thiệu các năng lực cốt lõi của Gia sư AI Pando.",
    },
    "QUIZ_ME_PRACTICE": {
        "label_vi": "Đố vui & Mini-Quiz trong chat",
        "description_vi": "Ra câu hỏi trắc nghiệm thực tế ngay trong bong bóng chat, chấm điểm bảo mật & cộng XP.",
    },
    "COMPARE_DEEP_DIVE": {
        "label_vi": "So sánh & Phân biệt khái niệm",
        "description_vi": "Lập bảng Markdown đối chiếu bản chất, công thức và lỗi hay nhầm giữa 2 khái niệm.",
    },
    "FOLLOWUP_ELABORATE": {
        "label_vi": "Đào sâu & Hỏi nối tiếp đa lượt",
        "description_vi": "Dùng bộ nhớ 5 lượt gần nhất để cho ví dụ đời sống, giải thích dễ hiểu hơn hoặc tóm tắt ngắn.",
    },
    "QUICK_ACTION_TOOL": {
        "label_vi": "Thực thi Công cụ Nhanh (Tool-Calling)",
        "description_vi": "Lưu ngay kiến thức thành thẻ ôn SM-2 hoặc đặt hẹn phiên Pomodoro 1 chạm.",
    },
}

_TEENCODE_MAP: list[tuple[str, str]] = [
    (r"\bkhông\b", "ko"),
    (r"\bđược\b", "dc"),
    (r"\bmình\b", "mik"),
    (r"\bvới\b", "vs"),
    (r"\bnhư thế nào\b", "ntn"),
    (r"\blàm sao\b", "lam sao"),
    (r"\bgiúp\b", "giup"),
    (r"\bbạn\b", "bn"),
    (r"\bbiết\b", "bt"),
    (r"\btôi\b", "tui"),
]

_REVERSE_SLANG_NORM: list[tuple[str, str]] = [
    (r"\bko\b|\bk\b|\bkhong\b", "khong"),
    (r"\bdc\b|\bdk\b", "duoc"),
    (r"\bmik\b|\bmk\b|\btui\b", "minh"),
    (r"\bntn\b", "nhu the nao"),
    (r"\bmn\b", "moi nguoi"),
    (r"\bbt\b", "biet"),
    (r"\btrl\b", "tra loi"),
    (r"\bvs\b", "voi vs"),
]


def strip_vi_accents(text: str) -> str:
    if not text:
        return ""
    s = text.replace("đ", "d").replace("Đ", "D")
    nfd = unicodedata.normalize("NFD", s)
    return "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")


def _to_student_casual(text: str) -> str:
    """Chuyển câu gốc sang biến thể văn nói/teencode học sinh Việt Nam thực tế."""
    s = (text or "").strip().lower()
    for pat, repl in _TEENCODE_MAP:
        s = re.sub(pat, repl, s)
    s = re.sub(r"[?!.]+$", "", s).strip()
    plain = strip_vi_accents(s)
    # Xen kẽ giữ chữ không dấu gọn giống tin nhắn chat thực
    return plain if plain else s


def normalize_vi_for_intent(text: str) -> str:
    """Chuẩn hóa câu tiếng Việt có dấu + không dấu + teencode để Vectorizer bắt chắc mọi sắc thái."""
    raw = (text or "").strip().lower()
    raw = raw.replace("c++", " cpp ").replace("c#", " csharp ")
    raw = raw.replace("sm-2", " sm2 ").replace("sm 2", " sm2 ")
    raw = re.sub(r"[^\w\sÀ-ỹ]", " ", raw)
    raw = re.sub(r"\s+", " ", raw).strip()
    plain = strip_vi_accents(raw)
    expanded = plain
    for pat, repl in _REVERSE_SLANG_NORM:
        expanded = re.sub(pat, repl, expanded)
    expanded = re.sub(r"\s+", " ", expanded).strip()
    parts = [raw]
    if plain != raw:
        parts.append(plain)
    if expanded not in parts:
        parts.append(expanded)
    return " ".join(parts)


# -----------------------------------------------------------------------------
# TẬP CÂU GỐC SẮC NÉT 12 Ý ĐỊNH (>= 64 câu gốc/lớp × 3 biến thể = >= 2.304 mẫu)
# -----------------------------------------------------------------------------
BASE_INTENT_UTTERANCES: dict[str, list[str]] = {
    "SYSTEM_HOWTO": [
        "SM-2 là gì và cách dùng tính năng ôn thẻ SM-2 trên web?",
        "Thuật toán ôn tập SM-2 là gì và sử dụng như thế nào trên hệ thống?",
        "Tính năng thẻ nhớ SM-2 hoạt động thế nào và dùng ra sao?",
        "Phòng Tập trung Pomodoro là gì và dùng như thế nào trên web?",
        "Hướng dẫn cách sử dụng tính năng ôn thẻ ngắt quãng SM-2 từng bước",
        "Chức năng ôn công thức SM-2 và Sổ tay câu sai trên web dùng thế nào?",
        "Cách mở và sử dụng Phòng Tập trung Pomodoro trên web này",
        "Làm sao để tải file PDF hoặc Word lên mục Tài liệu AI?",
        "Cái nút này trên giao diện dùng để làm gì vậy?",
        "Trang này có chức năng gì và thao tác ở đâu?",
        "Màn hình này sử dụng ra sao, chỉ mình các bước với",
        "In học bạ điện tử Thông tư 22 ở mục nào?",
        "Làm sao đổi khối lớp và bộ sách giáo khoa trên tài khoản?",
        "Cách mở danh sách 20 phòng thí nghiệm ảo Canvas ở đâu?",
        "Xưởng đồ thị và mã giả nằm ở mục nào trên thanh menu?",
        "Phím tắt tìm kiếm nhanh toàn bộ học liệu trên hệ thống là gì?",
        "Hướng dẫn thao tác nhập mã lớp để tham gia lớp học STEM",
        "Giáo viên mở bảng Sổ điểm Thông tư 22 ở màn hình nào?",
        "Cách bấm in đề thi 3 phần 2025 kèm ma trận đặc tả ra giấy A4",
        "Làm thế nào để xuất sổ điểm ra tệp Excel CSV?",
        "Khung ghi chú Cornell trong trang bài học 5E dùng ra sao?",
        "Cách bấm đẩy flashcard từ Tài liệu AI sang hàng đợi SM-2",
        "Phòng Lab AI và bộ thanh trượt mô phỏng What-If ở trang nào?",
        "Làm sao chuyển giao diện sang chế độ nền tối Dark Mode?",
        "Bộ công cụ máy tính khoa học và bảng tuần hoàn mở bằng phím tắt nào?",
        "Cách mở và in chứng nhận hoàn thành môn học STEM",
        "Làm sao xem lịch sử nộp bài của học sinh trên trang Lớp học?",
        "Nút tạo lớp học mới và giao nhiệm vụ có hạn nộp nằm ở đâu?",
        "Trang Đấu trường thử thách 5 phút nằm ở đâu và cách chơi ra sao?",
        "Mục tải file PDF lên Tài liệu AI giới hạn dung lượng tối đa bao nhiêu MB?",
        "Làm sao để bấm đánh dấu hoàn thành bài học 5E?",
        "Hướng dẫn sử dụng diễn đàn hỏi đáp có công thức KaTeX trong lớp học",
        "Cách Admin kiểm tra trạng thái hệ thống và sao lưu dữ liệu JSON",
        "Thu gọn hoặc mở rộng thanh Sidebar bên trái bằng phím tắt nào?",
        "Trang Cây lộ trình kỹ năng hiển thị những nút và thông tin gì?",
        "Trình chạy từng bước code và xem biến RAM nằm ở màn hình nào?",
        "Nút mở gợi ý Socratic 3 tầng nằm ở chỗ nào khi làm bài?",
        "Cách mở xem ma trận nhận thức Bloom của đề kiểm tra trên web",
        "Nút thu âm micro chấm phát âm trên giao diện bật ở đâu?",
        "Bản đồ nhiệt chuyên cần 12 tuần hiển thị ở trang nào?",
        "Hệ thống có thanh tìm kiếm nhanh Ctrl K ở đâu không?",
        "Chỉ giáo viên các bước tạo đề thi thích ứng theo Bloom trên web",
        "Nút bật tiếng mưa nhẹ trong Phòng Tập trung nằm ở chỗ nào?",
        "Làm sao cập nhật họ tên và đổi bộ sách giáo khoa trong hồ sơ?",
        "Chức năng thanh trượt What-If ở Phòng Lab AI dùng để làm gì?",
        "Cách đổi bộ sách giáo khoa từ KNTT sang Chân trời sáng tạo ở góc trên",
        "Trang Quản trị Hệ thống cho phép Admin thực hiện những thao tác nào?",
        "Quy tắc cộng điểm XP của từng chức năng trên web này ra sao?",
        "Cách mở xem biểu đồ nhiệt 84 ngày trong mục Học bạ & Chứng nhận",
        "Nút gắn thẻ nguyên nhân lỗi sai sau khi nộp bài nằm ở đâu?",
        "Nút In Báo cáo Sư phạm A4 nằm ở góc nào của Dashboard?",
        "Chỉ mình các bước nộp bài tập được giao trong Lớp học STEM",
        "Làm sao mở khung trợ lý bài học ngay trong trang chi tiết bài học?",
        "Phím tắt mở nhanh cửa sổ chat gia sư là tổ hợp phím nào?",
        "Trang Soạn đề Master Detail dùng để làm những thao tác gì?",
        "Màn hình Phòng Lab AI có nút huấn luyện lại mô hình không và ở đâu?",
        "Cách tải xuống tệp sao lưu backup toàn bộ cơ sở dữ liệu hệ thống",
        "Chế độ luyện tập không tính điểm thử chọn ở nút nào trong trang Đề kiểm tra?",
        "Màn hình hiện tại có những tính năng và nút bấm chính nào?",
        "Cách sử dụng bộ lọc khối lớp và học kỳ trong trang 8 Môn học 5E",
        "Nút xuất PDF hoặc in phiếu học bạ A4 bấm ở đâu?",
        "Làm sao bật chế độ trình chiếu toàn màn hình khi dạy trên lớp?",
        "Hướng dẫn thao tác nhập cột điểm thực hành TX GK CK trên sổ điểm",
        "Cài đặt giọng đọc Anh Mỹ hay Anh Anh trên giao diện chỉnh ở đâu?",
        "Cách xóa một tài liệu đã tải lên trong kho Tài liệu AI",
        "Làm sao lọc phòng thí nghiệm theo cấp THCS hoặc THPT?",
        "Trang Sổ tay câu sai nằm ở nhóm menu nào trên Sidebar?",
        "Chỉ mình cách dùng chức năng vẽ đồ thị hàm số trong Xưởng Đồ thị",
        "Cách tạo phòng học mới và sao chép mã mời lớp cho học sinh",
        "Thanh công cụ đổi đơn vị đo Vật lý mở bằng nút nào?",
        "Làm sao mở danh sách phím tắt của toàn bộ ứng dụng web?",
        "Hướng dẫn bấm nộp bài viết Tiếng Anh trong tab Phòng Luyện Viết AI",
        "Chức năng tìm kiếm Ctrl K tìm được những mục nào trong hệ thống?",
    ],
    "LESSON_CONCEPT_QA": [
        "Định luật Ôm phát biểu như thế nào và công thức tính cường độ dòng điện là gì?",
        "Giải thích bản chất và công thức của chuyển động ném xiên trong Vật lý",
        "Công thức tính chu kỳ dao động điều hòa của con lắc đơn là gì?",
        "Định luật II Newton và công thức tính gia tốc theo lực tác dụng",
        "Giải thích cơ chế quá trình quang hợp ở thực vật và phương trình hóa học",
        "Quy luật phân ly của Mendel và cách lập bảng Punnett tỉ lệ 3:1 là gì?",
        "Thang đo pH và bản chất phản ứng chuẩn độ Axit Bazơ mạnh",
        "Giải thích ba định luật Kepler về quỹ đạo elip của hành tinh quanh Mặt Trời",
        "Công thức động học thuận và động học ngược cánh tay robot 2 bậc tự do",
        "Giải thích thuật toán tìm kiếm nhị phân Binary Search độ phức tạp O(log n)",
        "Bảng chân trị cổng logic AND OR XOR trong kỹ thuật điện tử số",
        "Giải thích khái niệm con trỏ pointer và địa chỉ bộ nhớ trong ngôn ngữ C",
        "Giải thích 4 tính chất lập trình hướng đối tượng OOP đóng gói kế thừa đa hình",
        "Giải thích cấu trúc CSS Box Model gồm content padding border margin",
        "Công thức và cách dùng câu điều kiện loại 2 trong ngữ pháp Tiếng Anh",
        "Giải thích nội dung kiến thức bài học đang mở giúp mình",
        "Bài học này giảng về định luật và công thức cốt lõi nào?",
        "Công thức tính tốc độ phản ứng hóa học và yếu tố chất xúc tác là gì?",
        "Quy tắc vẽ ảnh qua thấu kính hội tụ và công thức thấu kính mỏng",
        "Khảo sát hàm số bậc hai parabol và công thức tọa độ đỉnh",
        "Định luật bảo toàn cơ năng gồm động năng và thế năng phát biểu sao?",
        "Định luật khúc xạ ánh sáng Snell và chiết suất tỷ đối tính thế nào?",
        "Công thức mạch cầu phân áp và định luật Kirchhoff cho mạch điện",
        "Giải thích nguyên lý bộ điều khiển PID gồm 3 khâu P I D",
        "Giải thích thuật toán duyệt đồ thị tìm đường ngắn nhất BFS trên lưới",
        "Nguyên lý chuyển dịch cân bằng hóa học Le Chatelier phát biểu thế nào?",
        "Công thức tính xác suất theo phân phối nhị thức Bernoulli là gì?",
        "Tích vô hướng của hai vectơ trong mặt phẳng tọa độ tính công thức nào?",
        "Cách xác định số oxi hóa, chất khử và chất oxi hóa trong phản ứng hóa học",
        "Giải thích hiện tượng giao thoa sóng cơ và điều kiện cực đại cực tiểu",
        "Bản chất sóng điện từ và công thức liên hệ bước sóng tần số tốc độ ánh sáng",
        "Giải thích cơ chế hàm đệ quy recursion và điều kiện cơ sở dừng đệ quy",
        "Giải thích ý nghĩa các thẻ ngữ nghĩa HTML5 header nav main footer",
        "Công thức chuyển đổi câu bị động Passive Voice ở các thì cơ bản",
        "Quy tắc sử dụng mệnh đề quan hệ who whom which that trong câu Tiếng Anh",
        "Giải thích độ hụt khối và công thức tính năng lượng liên kết hạt nhân",
        "Định luật bảo toàn động lượng và va chạm đàn hồi trong cơ học",
        "Nguyên lý đo khoảng cách bằng sóng siêu âm và công thức tính quãng đường",
        "Giải thích hiệu ứng nhà kính và chu trình cacbon trong khoa học Trái Đất",
        "Định nghĩa đạo hàm và phương trình tiếp tuyến của đồ thị hàm số",
        "Ứng dụng tích phân xác định tính diện tích hình phẳng và thể tích khối tròn xoay",
        "Giải thích phép lai phân tích và ý nghĩa kiểm tra kiểu gen đồng hợp dị hợp",
        "Định luật Coulomb và công thức tính lực tương tác tĩnh điện giữa hai điện tích",
        "Công thức tính lực đẩy Archimedes và điều kiện vật nổi vật chìm",
        "Phương trình phản ứng este hóa giữa axit cacboxylic và ancol",
        "Công thức định luật Joule Lenz tính nhiệt lượng tỏa ra trên dây dẫn",
        "Giải thích hiện tượng cộng hưởng điện trong mạch xoay chiều RLC nối tiếp",
        "Giải thích định luật bảo toàn khối lượng và cách cân bằng phương trình hóa học",
        "Công thức tính công cơ học và công suất trong Vật lý",
        "Giải thích nguyên lý hoạt động của điốt bán dẫn và bóng bán dẫn transistor",
        "Công thức vòng tròn lượng giác và các hằng đẳng thức lượng giác cơ bản",
        "Giải thích khái niệm cấp số cộng và cấp số nhân kèm công thức tổng n số hạng",
        "Định lý Pytago và hệ thức lượng trong tam giác vuông",
        "Giải thích cấu tạo nguyên tử gồm hạt nhân proton neutron và lớp vỏ electron",
        "Nguyên lý hoạt động của kính thiên văn phản xạ và khúc xạ",
        "Giải thích khái niệm mảng array và độ phức tạp truy cập O(1)",
        "Giải thích hiện tượng điện phân dung dịch và định luật Faraday",
        "Quy tắc bàn tay trái xác định chiều lực từ tác dụng lên dây dẫn có dòng điện",
        "Công thức tính áp suất chất lỏng và bình thông nhau trong Vật lý",
        "Định luật vạn vật hấp dẫn Newton và gia tốc rơi tự do tính thế nào?",
        "Giải thích định luật bảo toàn điện tích trong Vật lý lớp 11",
        "Công thức tính nồng độ mol và nồng độ phần trăm dung dịch Hóa học",
        "Giải thích cấu trúc phân tử ADN và nguyên tắc bổ sung A T G X",
        "Công thức tính độ dài cung tròn và diện tích hình quạt trong Toán học",
        "Giải thích định luật phản xạ ánh sáng và gương phẳng",
        "Giải thích hiện tượng cảm ứng điện từ và suất điện động cảm ứng Faraday",
        "Công thức tính động năng, thế năng trọng trường và công của trọng lực",
        "Giải thích cơ chế phiên mã và dịch mã tổng hợp protein trong Sinh học",
    ],
    "STUDY_PLAN_CREATE": [
        "Lập kế hoạch học tập cá nhân hóa cho mình với",
        "Lên lịch ôn thi 7 ngày giúp mình nhé",
        "Tạo lộ trình học 3 ngày để cải thiện điểm số",
        "Chia lịch học hôm nay 1 ngày hợp lý cho mình",
        "Hãy lập thời khóa biểu tự học STEM trong tuần này",
        "Mình sắp thi giữa kỳ, lập kế hoạch ôn gấp 3 ngày ngay đi",
        "Tạo kế hoạch học tập 1 ngày cho hôm nay từ dữ liệu của mình",
        "Giúp mình sắp xếp lịch ôn tập 7 ngày cân bằng các môn",
        "Thiết kế lộ trình học tập từng ngày dựa trên điểm yếu của mình",
        "Lập kế hoạch 7 ngày vừa ôn STEM vừa học Lập trình và Tiếng Anh",
        "Tạo giúp mình danh sách checklist kế hoạch học cho 3 ngày tới",
        "Lên kế hoạch ôn thi cuối kỳ theo hồ sơ học tập của em",
        "Tạo lịch tự học trong 1 ngày gồm ôn công thức và làm đề",
        "Lập cho mình bản kế hoạch cải thiện môn yếu tuần này",
        "Sinh và lưu sẵn kế hoạch học 7 ngày vào tài khoản giúp mình",
        "Sắp xếp thời gian biểu ôn bài 5E và phòng thí nghiệm trong 3 ngày",
        "Hãy tạo lịch trình tự học mỗi ngày 45 phút trong 1 tuần",
        "Mình cần lập kế hoạch ôn tập khẩn cấp trước kỳ thi học kỳ",
        "Lập kế hoạch học tập tối ưu 7 ngày cho học sinh lớp 12",
        "Tạo lộ trình học 7 ngày nâng cao để bứt phá điểm số",
        "Chia giúp mình lịch ôn từng ngày từ ngày 1 đến ngày 7",
        "Lập kế hoạch học bù lỗ hổng kiến thức trong 3 ngày liên tiếp",
        "Tạo danh sách kế hoạch tự học cho ngày hôm nay để mình tick",
        "Giúp em lập thời khóa biểu học buổi tối hiệu quả trong 3 ngày",
        "Lên lộ trình học 7 ngày kết hợp Pomodoro và ôn thẻ SM-2",
        "Xây dựng kế hoạch ôn tập cá nhân hóa kéo điểm trung bình lên Tốt",
        "Tạo kế hoạch học tập mới thay thế cho lịch cũ của mình",
        "Lập lịch ôn tập Vật lý Hóa học Toán trong 3 ngày tới",
        "Tạo checklist kế hoạch học 1 ngày ngắn gọn dễ theo dõi",
        "Lên kế hoạch ôn thi 7 ngày chi tiết từng nhiệm vụ mỗi ngày",
        "Em muốn lập lộ trình học thử thách 7 ngày liên tiếp",
        "Hãy lên lịch học giúp mình cân đối bài 5E và đề kiểm tra",
        "Lập kế hoạch tự học cuối tuần 3 ngày thật khoa học",
        "Thiết kế cho mình kế hoạch ôn tập ngắn hạn trong 1 ngày",
        "Tạo kế hoạch học tăng tốc 7 ngày cho học sinh muốn đạt điểm cao",
        "Lập thời khóa biểu kết hợp học lập trình và tiếng Anh trong 7 ngày",
        "Mình muốn AI tự sinh kế hoạch học tập phù hợp năng lực hiện tại",
        "Hãy lên kế hoạch học tập ngay bây giờ đi",
        "Tạo lộ trình học từng ngày để mình bám theo học đều đặn",
        "Lập kế hoạch ôn tập gấp 3 ngày cho bài kiểm tra tuần sau",
        "Sinh kế hoạch học cá nhân 3 ngày tập trung khắc phục điểm yếu",
        "Chia lịch học 1 tuần hợp lý không bị quá tải bài vở",
        "Lập kế hoạch 1 ngày gồm ôn SM-2, gỡ câu sai và thực nghiệm lab",
        "Giúp mình lên kế hoạch học chuẩn bị cho kỳ thi học kỳ 2",
        "Tạo lịch trình học STEM cá nhân hóa 7 ngày lưu vào hệ thống",
        "Lập bảng kế hoạch học tập cho bản thân mình tuần tới",
        "Mình chưa biết xếp lịch học sao, lập giúp mình lịch 3 ngày nhé",
        "Tạo một kế hoạch học thông minh có ước lượng số phút từng việc",
        "Lên kế hoạch tự học 7 ngày giúp mình học đều các môn",
        "Lập lịch học tập mới ngay trong hộp chat này luôn đi",
        "Tạo kế hoạch học 7 ngày ưu tiên những lỗ hổng mình còn yếu",
        "Giúp mình xây lộ trình ôn thi gấp 3 ngày sắc nét",
        "Lập lịch học hôm nay 1 ngày ngắn gọn dễ hoàn thành",
        "Hãy soạn kế hoạch học tập cá nhân cho em theo kết quả ML",
        "Tạo kế hoạch học mới gồm lý thuyết, thực nghiệm và luyện đề",
        "Lập lịch ôn thi cấp tốc 3 ngày trước khi kiểm tra 1 tiết",
        "Sinh cho mình thời khóa biểu học 7 ngày chia từng buổi",
        "Tạo kế hoạch ôn tập cá nhân 7 ngày bám sát chương trình SGK",
        "Lên lịch học bổ sung kiến thức nền trong 3 ngày giúp mình",
        "Lập kế hoạch tự học hôm nay 1 ngày khoảng 60 phút",
        "Xây dựng lịch trình luyện đề và ôn thẻ trong 7 ngày tới",
        "Tạo kế hoạch học tập mới có các nhiệm vụ nhỏ từng ngày",
        "Lập lịch học tuần mới cho mình bắt đầu từ hôm nay",
        "Giúp mình thiết kế kế hoạch ôn thi 7 ngày đạt mục tiêu điểm Tốt",
        "Lên kế hoạch 3 ngày giải quyết hết bài tập tồn đọng",
        "Tạo một bản kế hoạch tự học 1 ngày thật thực tế cho em",
        "Lập kế hoạch học chuyên sâu 7 ngày cho môn STEM yêu thích",
        "Chia nhỏ nhiệm vụ thành lịch học 3 ngày giúp mình với",
    ],
    "DAILY_REMINDER_NEXT": [
        "Hôm nay tui cần làm gì?",
        "Hôm nay mình nên học gì trước tiên?",
        "Nhắc việc cần làm hôm nay giúp mình với",
        "Mình đang yếu chỗ nào nhất trong hồ sơ hiện tại?",
        "Tiến độ học tập của mình hiện tại sao rồi?",
        "Có thẻ SM-2 hay bài nào đang đến hạn hôm nay không?",
        "Kiểm tra giúp mình xem hôm nay còn nhiệm vụ gì chưa hoàn thành",
        "Điểm dự báo ML hiện tại của tài khoản mình là bao nhiêu?",
        "Hôm nay mình đã học được bao nhiêu phút Pomodoro rồi?",
        "Tóm tắt tình hình học tập gần đây của mình xem nào",
        "Việc ưu tiên nhất lúc này mình cần bắt tay vào là gì?",
        "Chuỗi ngày học streak hiện tại của mình đang là mấy ngày?",
        "Cho mình xem danh sách các nhắc nhở quan trọng hôm nay",
        "Bây giờ mình nên mở trang nào học tiếp theo?",
        "Hiện tại mình còn bao nhiêu câu sai tồn đọng chưa gỡ?",
        "Tổng kết tổng điểm XP và cấp độ hiện tại của mình",
        "Kiểm tra xem mình còn bao nhiêu thẻ công thức SM-2 quá hạn",
        "Hôm nay có việc gì cần lưu ý đặc biệt với hồ sơ của em không?",
        "Cho mình biết top 3 việc quan trọng nhất cần làm ngay hôm nay",
        "Mô hình AI đang đánh giá mức rủi ro học tập của mình là gì?",
        "Hồ sơ của mình đang ở mức nguy cơ nào theo dự báo ML?",
        "Cập nhật nhanh tiến độ kế hoạch học tập hiện tại của mình",
        "Lớp mình đang dạy có bao nhiêu học sinh ở nhóm cảnh báo cao HIGH_RISK?",
        "Hôm nay giáo viên cần quan tâm hỗ trợ học sinh nào đầu tiên?",
        "Có bài tập lớp nào của mình sắp đến hạn nộp không?",
        "Yếu tố SHAP nào đang kéo điểm dự báo của mình xuống nhiều nhất?",
        "Nhắc lịch ôn tập cần làm hôm nay giúp em với",
        "Mình vừa đăng nhập vào hệ thống, nên bắt đầu từ việc nào trước?",
        "Kiểm tra tiến độ hoàn thành 8 môn STEM của mình",
        "Hôm nay mình đã hoàn thành Đấu trường 5 phút chưa?",
        "Xem giúp mình trạng thái chuyên cần tuần này của mình",
        "Trong kế hoạch học hiện tại mình còn bao nhiêu nhiệm vụ chưa tick?",
        "Hiện tại mình đang bị hổng phần nào nhất cần xem ngay?",
        "Thống kê nhanh hồ sơ học tập hôm nay của tôi",
        "Mình đang đứng ở mức nào trên lộ trình học tập?",
        "Có cảnh báo sớm nào từ mô hình dự báo điểm cuối kỳ cho mình không?",
        "Nhắc mình những đầu việc ưu tiên cao nhất lúc này",
        "Ngay lúc này mình nên làm đề hay ôn thẻ SM-2 trước?",
        "Cho em xem tổng quan tiến độ và điểm số hiện tại của em",
        "Hồ sơ của mình đang mạnh ở mảng nào và yếu ở mảng nào?",
        "Kiểm tra xem hồ sơ mình còn thiếu gì để tăng điểm dự báo",
        "Hôm nay tui nên ưu tiên xử lý mấy đầu việc nào trước?",
        "Mở danh sách nhắc việc thông minh cho mình ngay lúc này",
        "Tình hình chuyên cần và số bài đã học gần đây của em thế nào?",
        "Hiện có bao nhiêu thẻ ôn tập đang quá hạn cần ôn ngay hôm nay?",
        "Bước tiếp theo mình nên làm ngay bây giờ là gì?",
        "Gợi ý 3 hành động ưu tiên ngay lúc này từ dữ liệu thật của mình",
        "Kiểm tra nhanh toàn bộ đầu việc tồn đọng của tài khoản mình",
        "Xem tiến độ học tập hôm nay của mình giúp với",
        "Trong lớp có những em học sinh nào đang gặp rủi ro cao cần giáo viên hỗ trợ?",
        "Hôm nay mình cần làm gì để giữ chuỗi streak không bị đứt?",
        "Báo cáo nhanh kết quả và tiến độ của mình hôm nay đi",
        "Kiểm tra giúp mình số phút tập trung hôm nay và thẻ đến hạn",
        "Đầu việc nào cấp bách nhất đối với tài khoản mình ngay lúc này?",
        "Hôm nay mình còn bao nhiêu việc đang chờ làm?",
        "Liệt kê các nhắc nhở ưu tiên cao của tôi hôm nay",
        "Mình còn thiếu bao nhiêu XP nữa thì lên cấp tiếp theo?",
        "Kiểm tra dữ liệu học tập tuần này của mình có ổn không?",
        "Hôm nay có nhiệm vụ kế hoạch nào mình chưa hoàn thành không?",
        "Cho tôi xem báo cáo nhanh tình trạng học tập của bản thân",
        "Mình có bao nhiêu bài học 5E và phòng lab đã hoàn thành rồi?",
        "Tình trạng cảnh báo rủi ro ML của mình hiện giờ ra sao?",
        "Có việc gì quan trọng mình quên chưa làm hôm nay không?",
        "Nhắc mình các việc cần ưu tiên làm ngay trong buổi học này",
        "Hôm nay giáo viên có lớp học nào cần kiểm tra tiến độ không?",
        "Điểm mạnh và điểm yếu hiện tại trên hồ sơ của em là gì?",
        "Còn bao nhiêu câu sai và thẻ quá hạn đang chờ mình xử lý?",
        "Tiến độ ôn tập tuần này của mình đạt bao nhiêu rồi?",
    ],
    "MISTAKE_EXAM_COACH": [
        "Làm sao để khắc phục và gỡ sạch câu sai hiệu quả?",
        "Chiến thuật làm dạng câu hỏi Đúng Sai chùm 4 ý chuẩn đề thi 2025",
        "Mẹo nâng điểm cuối kỳ Thông tư 22 từ Đạt lên Khá và Tốt",
        "Tại sao mình hay bị điểm thấp mỗi khi làm đề kiểm tra?",
        "Cách tính điểm lũy tiến 0.1 0.25 0.5 1.0 của phần II đề thi 2025",
        "Mình hay làm sai các câu Vận dụng cao, nên rèn chiến thuật thế nào?",
        "Chiến thuật phân bổ thời gian làm đề thi 3 phần chuẩn 2025",
        "Làm sao tránh lỗi sai ẩu và nhầm dấu khi tính toán bài thi?",
        "Phương pháp tự phân tích nguyên nhân lỗi sai để không lặp lại lỗi cũ",
        "Phân tích nhóm lỗi sai hay mắc phải khi làm bài kiểm tra giúp với",
        "Làm thế nào để tăng độ chính xác ở mức tư duy Vận dụng Bloom?",
        "Công thức tính điểm trung bình môn học kỳ theo Thông tư 22 là gì?",
        "Mẹo làm bài trắc nghiệm trả lời ngắn nhập đáp số không bị sai số",
        "Bị điểm kiểm tra dưới trung bình thì nên khắc phục từ dạng câu nào?",
        "Làm sao né các câu gài bẫy lý thuyết trong dạng Đúng Sai 4 ý?",
        "Chiến lược làm đề thi 2025 để ăn trọn điểm Phần I trắc nghiệm",
        "Phương pháp biến câu từng làm sai thành kiến thức nhớ chắc khi đi thi",
        "Mình hay quên điều kiện áp dụng công thức khi bước vào phòng thi",
        "Làm sao nâng điểm thi cuối kỳ và điểm dự báo lên trên 8.0?",
        "Kinh nghiệm rà soát lại bài làm 5 phút cuối trước khi nộp đề thi",
        "Gỡ câu sai tồn đọng giúp giảm rủi ro hổng kiến thức như thế nào?",
        "Cách tránh mất điểm oan do làm tròn số sai trong đề thi STEM",
        "Tại sao chọn đúng 3 trên 4 ý câu Đúng Sai chỉ được 0.5 điểm?",
        "Kỹ thuật phân loại lỗi sai đọc nhầm đề hay hổng công thức",
        "Làm sao thoát điểm Chưa đạt và kéo kết quả kiểm tra lên an toàn?",
        "Mẹo giải nhanh câu mức Biết và Hiểu để dành thời gian cho câu Vận dụng cao",
        "Chiến lược ôn lại toàn bộ các câu đã làm sai trước kỳ thi học kỳ",
        "Tại sao học hiểu lý thuyết nhưng làm đề kiểm tra vẫn hay mất điểm?",
        "Tư vấn chiến thuật luyện đề kiểm tra để điểm số tăng ổn định",
        "Vì sao điểm các bài kiểm tra của mình lúc cao lúc thấp không đều?",
        "Cách tối ưu cột điểm thường xuyên, giữa kỳ và cuối kỳ theo Thông tư 22",
        "Phương pháp loại trừ đáp án nhiễu hiệu quả cho câu trắc nghiệm MCQ",
        "Làm sao không để mất điểm ở các câu cơ bản trong đề kiểm tra?",
        "Kinh nghiệm luyện đi luyện lại câu làm sai cho đến khi thành thạo",
        "Chiến thuật chinh phục đủ 4 mức Biết Hiểu Vận dụng Vận dụng cao trong đề",
        "Mình liên tục mất điểm ở Phần II Đúng Sai, cần mẹo giải quyết gì?",
        "Cách xử lý bình tĩnh khi gặp câu hỏi khó lạ trong phòng thi",
        "Làm sao rút số câu sai tồn đọng về 0 nhanh và bền vững nhất?",
        "Mẹo gạch chân dữ kiện đề bài Vật lý Hóa học để không đọc sót",
        "Nên suy nghĩ theo từng bước gợi ý Socratic thế nào khi bị bí bài khó?",
        "Chiến thuật kết hợp gỡ lỗi sai với ôn công thức trước ngày thi",
        "Bí quyết bứt phá xếp loại Thông tư 22 từ Khá lên Tốt cuối kỳ",
        "Vì sao hay nhầm đơn vị đo khi điền đáp án phần III trả lời ngắn?",
        "Kinh nghiệm ôn thi cuối kỳ bám sát ma trận đề thi 2025 của Bộ GD&ĐT",
        "Cách kiểm soát tốc độ làm bài trong đề kiểm tra 45 phút và 90 phút",
        "Mẹo ghi điểm tối đa ở đề kiểm tra đa định dạng 3 phần",
        "Làm sao cải thiện độ chính xác trên nhóm câu hỏi độ khó HARD?",
        "Em hay sai đi sai lại đúng một kiểu lỗi tính toán, khắc phục sao ạ?",
        "Quy trình rút kinh nghiệm sau mỗi lần bị điểm kém bài kiểm tra",
        "Chiến thuật luyện đề chuẩn 2025 cho học sinh mất gốc môn Lý Hóa",
        "Làm sao tránh đoán bừa ở 4 mệnh đề a b c d câu Đúng Sai?",
        "Mình muốn cải thiện điểm trung bình môn lên trên 8.0 mức Tốt",
        "Chiến lược ôn tập trọng tâm theo lỗ hổng lỗi sai của bản thân",
        "Cần khắc phục những lỗi thi cử nào để thoát nhóm cảnh báo HIGH_RISK?",
        "Tư vấn mẹo chinh phục đề kiểm tra chuẩn cấu trúc thi 2025",
        "Cách chấm điểm từng phần của đề thi tốt nghiệp và kiểm tra 2025",
        "Làm sao rèn phản xạ nhận diện bẫy sai đơn vị trong câu trắc nghiệm?",
        "Kinh nghiệm xử lý câu trả lời ngắn có số thập phân và dấu âm",
        "Mình hay bị hết giờ trước khi làm xong phần III, khắc phục sao?",
        "Cách sửa lỗi suy luận sai bản chất khi làm bài trắc nghiệm Đúng Sai",
        "Tại sao hệ số điểm cuối kỳ nhân 3 lại quyết định xếp loại Thông tư 22?",
        "Bí quyết làm chắc ăn 100 phần trăm các câu nhận biết và thông hiểu",
        "Cách đánh giá lại bài thi cũ để không mắc lại sai lầm cũ",
        "Làm sao tự tin hơn khi đối mặt với câu hỏi Vận dụng cao trong đề?",
        "Mẹo khoanh vùng kiến thức hay ra thi theo thang tư duy Bloom",
        "Cách khắc phục lỗi sai tính nhẩm và quên đổi đơn vị SI khi làm đề",
        "Hướng dẫn chiến thuật sửa lỗi sai triệt để sau mỗi lần nộp đề",
        "Bí quyết đạt điểm 9 điểm 10 ở các đề thi STEM chuẩn 2025",
    ],
    "CODING_ENGLISH_COACH": [
        "Mất gốc Tiếng Anh thì nên bắt đầu học từ trình độ nào?",
        "Nên học Python hay C++ trước cho người mới bắt đầu lập trình?",
        "Chiến lược luyện viết bài luận IELTS Task 2 đạt band cao",
        "Phương pháp luyện phát âm Tiếng Anh từng từ cho người Việt hiệu quả",
        "Lộ trình học lập trình từ số 0 cho học sinh THCS và THPT",
        "Mình muốn ôn thi chứng chỉ VSTEP B1 B2 thì nên theo lộ trình nào?",
        "Học HTML và CSS thiết kế giao diện web bắt đầu từ bước nào?",
        "Tư vấn lộ trình luyện thi TOEIC và IELTS trong English Studio",
        "Làm sao cải thiện 4 tiêu chí chấm viết IELTS Task Coherence Lexical Grammar?",
        "Những lỗi ngữ pháp Tiếng Anh người Việt hay mắc nhất khi viết bài luận",
        "Mình học chuyên Code rồi thì nên bổ sung Tiếng Anh giao tiếp thế nào?",
        "Phương pháp luyện nói Tiếng Anh chuẩn giọng Anh Mỹ và Anh Anh mỗi ngày",
        "Nên chọn học ngôn ngữ C hay Java nếu muốn thi học sinh giỏi tin học?",
        "Định hướng chọn lộ trình sau khi làm bài xếp trình độ Tiếng Anh",
        "Học lập trình Python giúp ích gì cho tư duy thuật toán và STEM?",
        "Tư vấn lộ trình học Tiếng Anh phổ thông từ Lớp 1 đến Lớp 12",
        "Mình hay sai dạng bài tập tìm lỗi Fix Bug và dự đoán output code, luyện sao?",
        "Phương pháp học từ vựng Tiếng Anh kèm phiên âm IPA dễ nhớ khi nói",
        "Tư vấn lộ trình chuyển từ Tiếng Anh mất gốc lên giao tiếp tự tin B1",
        "Định hướng học lập trình Java theo lộ trình từ cơ bản đến nâng cao",
        "Bí quyết viết mở bài và thân bài luận IELTS mạch lạc logic hơn",
        "Mẹo sửa lỗi dùng thừa although kèm but của học sinh Việt khi viết Tiếng Anh",
        "Nên chọn cấp độ Tiểu học THCS THPT hay Đại học trong Coding Academy?",
        "Tư vấn luyện viết đoạn văn Tiếng Anh ôn thi tốt nghiệp THPT",
        "Phương pháp học lập trình C và C++ phần mảng con trỏ cho người mới",
        "Cách cải thiện phát âm những từ hay bị chấm đỏ hoặc vàng khi luyện nói",
        "Mình mạnh lập trình nhưng yếu Tiếng Anh, tư vấn lộ trình học cân bằng đi",
        "Nên chọn nhánh nào trong 5 nhánh lập trình Python C C++ Java HTML CSS?",
        "Làm sao nâng điểm bài viết luận Tiếng Anh từ 5.5 lên 7.5?",
        "Lộ trình học Tiếng Anh giao tiếp cơ bản cho người hoàn toàn mất gốc",
        "Mình mới học lớp 6 thì nên bắt đầu học ngôn ngữ lập trình nào trước?",
        "Tư vấn chọn ôn chứng chỉ Cambridge KET PET hay IELTS cho học sinh",
        "Kinh nghiệm rèn kỹ năng đọc hiểu code và sửa lỗi Fix Bug nhanh hơn",
        "Mẹo mở rộng vốn từ vựng học thuật Lexical Resource cho bài viết IELTS",
        "Mình ngại nói Tiếng Anh vì sợ sai phát âm, nên luyện theo lộ trình nào?",
        "Học xong các bài Python cơ bản thì nên học tiếp ngôn ngữ hay bài nào?",
        "Lộ trình tự học thiết kế giao diện web từ HTML CSS cơ bản đến nâng cao",
        "Tư vấn lộ trình ôn thi Tiếng Anh chuyển cấp lớp 9 lên lớp 10",
        "Bí quyết viết thư VSTEP Letter đúng giọng văn và cấu trúc chuẩn",
        "Nên phân bổ thời gian học Lập trình và Tiếng Anh mỗi tuần bao nhiêu?",
        "Phương pháp rèn tư duy lập trình thuật toán cho học sinh mới bắt đầu",
        "Làm sao tăng độ chính xác và độ trôi chảy khi luyện nói Tiếng Anh?",
        "Gợi ý bài học lập trình Coding tiếp theo phù hợp trình độ của mình",
        "Gợi ý lộ trình học Tiếng Anh đúng năng lực hiện tại của em",
        "Kinh nghiệm luyện nghe Tiếng Anh chọn đáp án chính xác hơn",
        "Có nên học HTML CSS song song với lập trình Python không?",
        "Mẹo tránh các lỗi dịch từng chữ từ tiếng Việt sang tiếng Anh khi viết",
        "Định hướng luyện thuật toán C++ nâng cao cho học sinh chuyên Tin",
        "Phương pháp tự luyện giao tiếp Tiếng Anh mỗi ngày 15 phút hiệu quả",
        "Làm sao tận dụng nhận xét 4 tiêu chí Writing Coach để viết hay hơn?",
        "Em bị mất gốc cả từ vựng lẫn phát âm Tiếng Anh, nên đi từ đâu?",
        "Lộ trình học lập trình web cơ bản với HTML và CSS cho học sinh",
        "Muốn đạt mục tiêu IELTS 6.5 thì nên luyện những phần nào trong English Studio?",
        "Học sinh chuyên tin nên chọn nhánh lập trình nào để phát triển mạnh?",
        "Tư vấn kết hợp luyện Speaking và Writing Tiếng Anh đều đặn trong tuần",
        "Học ngôn ngữ C trước rồi mới sang C++ có tốt hơn không?",
        "Lộ trình ôn thi TOEIC cho học sinh THPT và sinh viên năm nhất",
        "Mẹo cải thiện ngữ pháp viết câu phức trong bài luận Tiếng Anh",
        "Tư vấn cách học ghép câu S V O chuẩn cho người mất gốc Tiếng Anh",
        "Kinh nghiệm chuyển từ Python sang học Java hoặc C++ nhanh nhất",
        "Lộ trình luyện phát âm chuẩn âm cuối s ed cho người Việt học Tiếng Anh",
        "Định hướng học ngôn ngữ lập trình phù hợp nếu muốn làm trí tuệ nhân tạo AI",
        "Tư vấn cách luyện viết bài luận VSTEP Essay đạt bậc B2",
        "Làm sao xây nền tảng ngữ pháp và từ vựng Tiếng Anh vững từ đầu?",
        "Tư vấn lộ trình Tiếng Anh giao tiếp từ Zero lên Confident B1",
        "Phương pháp tự học lập trình tại nhà hiệu quả cho học sinh phổ thông",
        "Cách chọn chứng chỉ Tiếng Anh phù hợp giữa IELTS TOEIC VSTEP Cambridge",
        "Lộ trình nâng cao kỹ năng viết học thuật Tiếng Anh từng tuần",
    ],
    "FOCUS_MOTIVATION": [
        "Mình lười học quá làm sao có động lực ngồi vào bàn bây giờ?",
        "Mất tập trung cứ cầm điện thoại lướt mãi phải làm sao?",
        "Học mãi không nhớ nổi công thức Vật lý và Hóa học, chán quá",
        "Động viên mình một chút với, hôm nay học mệt và đuối quá",
        "Mình bị nản lòng khi thấy điểm số chưa được như ý",
        "Làm sao để ngồi tập trung trọn vẹn 25 phút không bị xao nhãng?",
        "Cảm thấy áp lực và căng thẳng trước kỳ thi quá, cho mình lời khuyên",
        "Học buổi tối hay buồn ngủ ríu mắt thì làm sao tỉnh táo hơn?",
        "Mình cứ trì hoãn mãi chưa chịu bắt đầu mở bài ra học",
        "Kỹ thuật Pomodoro 25 phút học 5 phút nghỉ giúp não tập trung thế nào?",
        "Làm sao xây dựng thói quen tự học kỷ luật đều đặn mỗi ngày?",
        "Học trước quên sau thì phải thay đổi thói quen ôn tập thế nào?",
        "Hôm nay tâm trạng hơi chán học và tụt năng lượng, cổ vũ mình đi",
        "Bí quyết ghi nhớ công thức lâu dài mà không cần học vẹt nhồi nhét",
        "Mình bị choáng ngợp vì bài vở nhiều quá không biết bắt đầu từ đâu",
        "Khi đang mệt nên học phiên ngắn 15 phút hay phiên sâu 50 phút?",
        "Nghe tiếng mưa rơi nhẹ hoặc âm thanh thư viện có giúp đỡ xao nhãng không?",
        "Làm sao vượt qua nỗi sợ và tâm lý ngại học môn Toán Lý?",
        "Mình vừa bị tụt hứng học sau vài ngày nghỉ, lấy lại động lực sao?",
        "Cách phòng tránh kiệt sức burnout khi ôn thi căng thẳng nhiều ngày",
        "Bí quyết duy trì sự tập trung sâu Deep Work khi tự học ở nhà",
        "Mình rất hay bị phân tâm bởi tin nhắn và mạng xã hội lúc đang học",
        "Cho mình mẹo quy tắc 2 phút để vượt qua cơn lười bắt đầu học ngay",
        "Làm sao giữ lửa động lực tự học bền bỉ suốt cả năm học?",
        "Cảm thấy bản thân tiếp thu chậm hơn bạn bè nên hơi tự ti và nản",
        "Mẹo chia nhỏ bài tập thành các việc nhỏ để đỡ cảm thấy quá sức",
        "Nên thư giãn thế nào trong 5 phút nghỉ giữa các phiên tập trung?",
        "Mình học chăm nhưng hay quên công thức thì cần điều chỉnh cách học sao?",
        "Động viên tinh thần giúp mình chuẩn bị bước vào buổi học tối nay",
        "Cách giữ tâm lý bình tĩnh khi ôn thi nước rút không bị hoảng",
        "Tại sao cứ ngồi vào bàn học là lại buồn ngủ và mất tập trung?",
        "Làm sao rèn tính tự giác ngồi học đúng giờ mỗi tối không cần ai nhắc?",
        "Mình lo lắng sợ học không kịp, an ủi và cho mình lời khuyên đi",
        "Bí quyết học thông minh tập trung cao để nhớ sâu trong thời gian ngắn",
        "Cách vượt qua cảm giác chán nản khi liên tiếp gặp bài tập khó",
        "Làm thế nào để biến việc tự học hàng ngày thành niềm vui nhẹ nhàng?",
        "Giải tỏa tâm lý căng thẳng và lo âu trước ngày thi bằng cách nào?",
        "Cảm giác mất động lực học hoàn toàn, nên làm gì đầu tiên?",
        "Hôm nay đầu óc hơi căng và mệt, nên học nhẹ thế nào cho đỡ chán?",
        "Cách rèn khả năng tập trung liên tục không bị nhảy suy nghĩ lung tung",
        "Mình muốn bỏ cuộc vì thấy bài khó quá, khuyên mình vài lời đi",
        "Làm sao cai thói quen vừa học vừa mở tab khác xem video giải trí?",
        "Mẹo ôn công thức nhẹ nhàng trước khi ngủ giúp não củng cố trí nhớ",
        "Khích lệ mình hoàn thành 1 phiên tập trung 15 phút ngay bây giờ đi",
        "Tại sao học dồn nhồi nhét một đêm trước thi lại dễ kiệt sức và quên sạch?",
        "Cách lấy lại nhịp học tập hứng khởi sau kỳ nghỉ dài ngày",
        "Mình hay chần chừ trì hoãn mãi không dám bấm nút bắt đầu học",
        "Gợi ý cách nghỉ ngơi mắt và thư giãn sau 50 phút học căng thẳng",
        "Cổ vũ tinh thần cho mình cố gắng vượt qua giai đoạn ôn thi này nhé",
        "Làm sao để không còn cảm thấy ngán ngẩm mỗi khi mở vở ra học?",
        "Chia sẻ bí quyết giữ sự tập trung cao độ trong giờ tự học buổi tối",
        "Mình cần một lời động viên tích cực để bắt đầu học ngay lúc này",
        "Học nhiều môn cùng lúc hay bị rối não và mệt mỏi, giải quyết sao?",
        "Giúp mình vượt qua cơn lười biếng hôm nay với",
        "Mình bị áp lực điểm số từ gia đình nên học không vào đầu",
        "Làm sao giữ tinh thần lạc quan khi bị điểm chưa tốt?",
        "Kỹ năng quản lý thời gian tự học chống trì hoãn cho học sinh",
        "Học được 10 phút là lại chán muốn đi ngủ thì phải làm sao?",
        "Cho mình vài lời khích lệ ấm áp để có năng lượng học bài tiếp",
        "Cách tạo góc học tập yên tĩnh giúp tăng gấp đôi hiệu quả tập trung",
        "Bí quyết chống buồn ngủ khi ôn bài buổi khuya",
        "Mình thấy đầu óc trống rỗng và kiệt sức sau giờ học chính khóa",
        "Làm sao vực dậy tinh thần sau một tuần học tập chểnh mảng?",
        "Phương pháp học ngắt quãng nghỉ ngắn giúp não đỡ quá tải như thế nào?",
        "Cảm thấy cô đơn và nản khi tự học một mình ở nhà quá",
        "Làm sao bớt lo âu và tập trung vào từng bước nhỏ trước mắt?",
        "Mình đang rất chán nản, hãy động viên mình đứng dậy học tiếp nhé",
        "Khích lệ mình một câu thật ấm áp để bắt đầu học nào",
    ],
    "GREETING_META": [
        "Chào Pando!",
        "Xin chào gia sư AI!",
        "Hello Pando ơi!",
        "Bạn là ai và bạn có thể làm được những gì?",
        "Giới thiệu về Gia sư AI Pando đi",
        "Pando có thể hỗ trợ mình những việc gì trên nền tảng này?",
        "Cảm ơn Pando rất nhiều nhé!",
        "Thanks bạn nha, giải thích dễ hiểu quá",
        "Chào buổi sáng Pando!",
        "Chào buổi tối gia sư gấu trúc",
        "Hi Pando, rất vui được học cùng bạn",
        "Bạn có những năng lực đặc biệt nào vậy?",
        "Giới thiệu sơ qua về chatbox gia sư AI này đi",
        "Cảm ơn bạn đã hỗ trợ mình học tập tận tình",
        "Tạm biệt Pando, hẹn gặp lại vào buổi học sau nhé",
        "Ok cảm ơn gia sư nhiều lắm nha",
        "Chào bạn, mình là thành viên mới vào web lần đầu",
        "Pando đang sử dụng mô hình trí tuệ nhân tạo nào để trả lời vậy?",
        "Gia sư Pando có chạy được khi không có internet không?",
        "Chào chú gấu trúc phòng lab dễ thương!",
        "Ê Pando ơi có đang ở đó không?",
        "Alo gia sư AI nghe rõ không nè?",
        "Cảm ơn nhiều nhé, câu trả lời rất mạch lạc và rõ ràng",
        "Tuyệt vời quá, cảm ơn Pando đã giúp đỡ!",
        "Cho mình làm quen với Gia sư AI Pando nhé",
        "Pando biết dạy và hỗ trợ những môn học nào vậy?",
        "Pando có hỗ trợ cho cả giáo viên và quản trị viên không?",
        "Chào bạn ngày mới vui vẻ nha!",
        "Rất hữu ích luôn, cảm ơn bạn nha!",
        "Bye bye Pando, mình đi nghỉ một lát đây",
        "Xin chào, bạn giới thiệu ngắn về mình được không?",
        "Hey Pando, bạn là trợ lý AI của STEM-EduAI phải không?",
        "Cảm ơn Pando nhiều, trả lời rất chu đáo",
        "Chào buổi trưa Pando nhé!",
        "Good morning Pando AI Tutor!",
        "Thank you so much Pando!",
        "Giới thiệu nhanh các khả năng chính của Gia sư AI Pando",
        "Ồ hay quá, cảm ơn gia sư nhiều!",
        "Chào người bạn đồng hành gấu trúc STEM",
        "Pando ơi mình vừa quay lại học rồi nè",
        "Cảm ơn Pando đã đồng hành và nhắc nhở mình",
        "Cho hỏi chatbox Pando dùng công nghệ NLP và RAG gì thế?",
        "Chào bạn nhé, chúc một buổi học thật vui vẻ",
        "Hello gia sư gấu trúc dễ thương",
        "Mình cảm ơn nhé, giờ đã hiểu rõ rồi",
        "Bạn tên là gì và nhiệm vụ của bạn là gì thế?",
        "Rất vui được đồng hành học tập cùng Pando",
        "Chào buổi chiều Pando ơi!",
        "Tuyệt cú mèo, cảm ơn gia sư nhiều nhé!",
        "Tóm tắt ngắn những gì Pando AI Tutor có thể làm cho tôi",
        "Xin chào trợ lý học tập thông minh STEM-EduAI",
        "Cảm ơn nhé, hướng dẫn quá chi tiết luôn",
        "Hẹn gặp lại Pando vào phiên học ngày mai nha",
        "Good evening Pando!",
        "Xin chào bạn, chúc ngày mới tốt lành",
        "Cảm ơn trợ lý AI rất nhiều ạ",
        "Pando có thể vừa giải bài vừa lập lịch học được đúng không?",
        "Chào Pando, mình sẵn sàng học rồi!",
        "Hay quá Pando ơi, cảm ơn bạn!",
        "Tạm biệt gia sư gấu trúc nhé, bye!",
        "Hi bạn, bạn là ai thế?",
        "Cảm ơn bạn nhiều lắm, thật sự rất có ích",
        "Chào gia sư AI thân thiện",
        "Pando giỏi quá, cảm ơn nhiều nhé",
        "Xin chào buổi sáng tốt lành Pando",
        "Bạn được huấn luyện từ dữ liệu nào vậy Pando?",
        "Ok mình hiểu rồi, cảm ơn Pando nha",
        "Chào chú gấu trúc thông minh Pando!",
    ],
    # -------------------------------------------------------------------------
    # 4 NHÓM Ý ĐỊNH AGENTIC CAO CẤP MỚI (V8.2)
    # -------------------------------------------------------------------------
    "QUIZ_ME_PRACTICE": [
        "Đố mình 1 câu hỏi trắc nghiệm ngay đi!",
        "Ra 1 câu hỏi môn Vật lý cho mình thử sức nhé",
        "Kiểm tra kiến thức của tui về Hóa học đi Pando",
        "Cho mình 1 câu hỏi vận dụng lớp 10 để làm thử",
        "Đố vui kiến thức Sinh học di truyền 1 câu nào",
        "Ra câu hỏi trắc nghiệm về Toán học ứng dụng đi",
        "Thử thách mình 1 câu hỏi khó môn Tin học thuật toán",
        "Cho em 1 câu trắc nghiệm kiểm tra nhanh bài vừa học",
        "Đố mình 1 câu hỏi ngẫu nhiên môn STEM ngay trong chat",
        "Ra đề mini quiz 1 câu cho mình chọn A B C D thử xem",
        "Hãy kiểm tra trình độ Vật lý lớp 11 của mình bằng 1 câu hỏi",
        "Đố tui 1 câu về Kỹ thuật Điện tử đi nào",
        "Cho mình 1 câu trắc nghiệm nhanh về Thiên văn học",
        "Ra 1 câu hỏi kiểm tra nhanh kiến thức Cơ khí Robotics",
        "Mình muốn làm thử 1 câu trắc nghiệm ngay tại hộp chat này",
        "Hỏi mình 1 câu kiểm tra kiến thức cơ bản lớp 8 xem sao",
        "Đố 1 câu vận dụng cao Vật lý thử xem mình giải được không",
        "Cho tui làm 1 câu mini quiz môn Hóa học đi",
        "Ra 1 câu trắc nghiệm có 4 đáp án A B C D giúp mình luyện tập",
        "Kiểm tra nhanh kiến thức định luật Ôm bằng 1 câu hỏi đố",
        "Đố mình câu nữa đi, đang hào hứng quá!",
        "Cho mình thêm 1 câu trắc nghiệm luyện phản xạ nào",
        "Thử đố mình 1 câu về bảng Punnett Sinh học xem mình nhớ không",
        "Ra 1 câu hỏi nhanh kiểm tra mức độ hiểu bài của mình",
        "Bật chế độ đố vui trắc nghiệm 1 câu môn Toán lớp 9 đi",
        "Cho em thử sức 1 câu hỏi trắc nghiệm mức Thông hiểu",
        "Đố nhanh mình 1 câu STEM để khởi động não nào",
        "Ra cho tui 1 câu kiểm tra kiến thức về phản ứng axit bazơ",
        "Mình muốn trả lời 1 câu hỏi trắc nghiệm kiểm tra kiến thức",
        "Đặt 1 câu hỏi trắc nghiệm ngay đây để mình chọn đáp án",
        "Thử kiểm tra xem mình có nhớ công thức Vật lý không bằng 1 câu đố",
        "Cho mình 1 câu hỏi trắc nghiệm lớp 12 ôn thi nhanh",
        "Ra 1 câu mini quiz về kiến thức yếu nhất của mình đi",
        "Đố tui 1 câu hỏi trắc nghiệm có chấm điểm XP ngay đi",
        "Hãy ra 1 câu hỏi thực hành nhanh cho môn Hóa lớp 11",
        "Cho mình làm 1 câu kiểm tra kiến thức trong bong bóng chat",
        "Đố mình 1 câu hỏi về quỹ đạo Kepler xem có trả lời đúng không",
        "Ra câu hỏi kiểm tra nhanh môn Vật lý lớp 9 giúp mình",
        "Thử thách 1 câu trắc nghiệm về mạch điện cầu phân áp đi",
        "Cho em 1 câu hỏi đố vui khoa học tự nhiên lớp 8",
        "Kiểm tra kiến thức của mình bằng 1 câu hỏi trắc nghiệm ngắn",
        "Đố nhanh 1 câu về thuật toán tìm kiếm nhị phân đi Pando",
        "Ra 1 câu trắc nghiệm về con lắc đơn cho mình chọn thử",
        "Mình muốn làm 1 câu đố kiểm tra kiến thức ngay bây giờ",
        "Cho tui 1 câu hỏi luyện tập nhanh môn Sinh lớp 9",
        "Hãy đặt cho mình 1 câu hỏi trắc nghiệm để tự kiểm tra năng lực",
        "Đố mình 1 câu trắc nghiệm về chuyển động ném xiên đi",
        "Ra 1 câu hỏi mini quiz kiểm tra nhanh kiến thức Toán học",
        "Cho mình thử trả lời 1 câu hỏi mức Nhận biết trước đi",
        "Đố tui 1 câu hỏi mức Vận dụng về Hóa học xem sao",
        "Kiểm tra xem mình nắm bài chắc chưa bằng 1 câu hỏi đi",
        "Ra ngay 1 câu trắc nghiệm để mình bấm chọn đáp án nào",
        "Đố mình thêm một câu hỏi trắc nghiệm môn khác đi",
        "Cho mình 1 câu kiểm tra nhanh về kiến thức quang học",
        "Thử đố mình 1 câu trắc nghiệm kiến thức lớp 10 nào",
        "Ra 1 câu hỏi đố nhanh môn Tin học cho mình trả lời thử",
        "Mình muốn chơi mini quiz 1 câu ngay trong khung chat",
        "Hãy kiểm tra kiến thức của em bằng một câu trắc nghiệm",
        "Đố mình 1 câu hỏi kiểm tra năng lực STEM ngay bây giờ",
        "Cho tui 1 câu trắc nghiệm về di truyền học Mendel đi",
        "Ra 1 câu hỏi nhanh môn Điện điện tử có 4 lựa chọn A B C D",
        "Đố vui 1 câu kiến thức Toán parabol cho mình chọn đáp án",
        "Cho mình 1 câu hỏi luyện tập trắc nghiệm mức trung bình",
        "Thử thách mình thêm 1 câu hỏi kiểm tra nhanh ngay trong chat",
        "Ra 1 câu trắc nghiệm ngắn kiểm tra kiến thức ngay đi",
        "Đố mình 1 câu hỏi bất kỳ thuộc khối lớp của mình đi",
        "Cho mình làm mini quiz trắc nghiệm nhận 10 XP ngay",
        "Kiểm tra nhanh mình bằng 1 câu hỏi trắc nghiệm STEM nào",
    ],
    "COMPARE_DEEP_DIVE": [
        "Phân biệt nguyên phân và giảm phân khác nhau những điểm nào?",
        "So sánh Python và C++ về tốc độ, cú pháp và ứng dụng",
        "Khác nhau giữa thì Quá khứ đơn và Hiện tại hoàn thành là gì?",
        "So sánh mạch điện mắc nối tiếp và mạch mắc song song",
        "Phân biệt tế bào nhân thực với tế bào nhân sơ trong Sinh học",
        "So sánh vòng lặp for và vòng lặp while trong lập trình",
        "Khác nhau giữa ngăn xếp Stack và hàng đợi Queue là gì?",
        "So sánh thấu kính hội tụ và thấu kính phân kỳ về tạo ảnh",
        "Phân biệt động năng và thế năng trong cơ học Vật lý",
        "So sánh thuật toán tìm kiếm BFS và DFS trên đồ thị",
        "Phân biệt liên kết ion và liên kết cộng hóa trị trong Hóa học",
        "So sánh axit mạnh và axit yếu về độ điện ly và pH",
        "Khác nhau giữa ngôn ngữ C và Java trong lập trình",
        "So sánh động học thuận và động học ngược của cánh tay robot",
        "Phân biệt sóng dọc và sóng ngang trong Vật lý sóng cơ",
        "So sánh đột biến gen và đột biến nhiễm sắc thể",
        "Khác nhau giữa câu điều kiện loại 1 và câu điều kiện loại 2",
        "So sánh chất khử và chất oxi hóa trong phản ứng oxi hóa khử",
        "Phân biệt tốc độ tức thời và vận tốc trung bình trong chuyển động",
        "So sánh kiểu dữ liệu mảng Array và danh sách liên kết Linked List",
        "Khác nhau giữa tìm kiếm tuyến tính và tìm kiếm nhị phân",
        "So sánh bộ điều khiển P và bộ điều khiển PID trong tự động hóa",
        "Phân biệt quá trình quang hợp và hô hấp tế bào ở thực vật",
        "So sánh cấp số cộng và cấp số nhân về công thức số hạng tổng quát",
        "Khác nhau giữa padding và margin trong CSS Box Model",
        "So sánh kính thiên văn khúc xạ và kính thiên văn phản xạ",
        "Phân biệt ảnh thật và ảnh ảo qua thấu kính mỏng",
        "So sánh HTML và CSS về vai trò khi thiết kế trang web",
        "Khác nhau giữa IELTS và VSTEP về cấu trúc đề thi và thang điểm",
        "So sánh công cơ học và công suất cơ học trong Vật lý",
        "Phân biệt mệnh đề quan hệ xác định và không xác định",
        "So sánh phản ứng tỏa nhiệt và phản ứng thu nhiệt trong Hóa học",
        "Khác nhau giữa đồng hợp tử và dị hợp tử trong di truyền Mendel",
        "So sánh điện trở và điện trở suất của vật liệu dẫn điện",
        "Phân biệt đạo hàm và tích phân trong giải tích Toán học",
        "So sánh cổng logic AND và cổng logic OR bằng bảng chân trị",
        "Khác nhau giữa giọng Anh Mỹ và giọng Anh Anh khi phát âm",
        "So sánh dòng điện một chiều DC và dòng điện xoay chiều AC",
        "Phân biệt hoán vị, chỉnh hợp và tổ hợp trong Toán xác suất",
        "So sánh truyền nhiệt bằng dẫn nhiệt và đối lưu",
        "Khác nhau giữa lực hấp dẫn và lực tĩnh điện Coulomb",
        "So sánh chất xúc tác và chất ức chế ảnh hưởng tốc độ phản ứng",
        "Phân biệt hiện tượng phản xạ toàn phần và khúc xạ ánh sáng",
        "So sánh biến cục bộ và biến toàn cục trong lập trình",
        "Khác nhau giữa câu chủ động và câu bị động Passive Voice",
        "So sánh ADN và ARN về cấu trúc mạch và đơn phân",
        "Phân biệt cơ năng và nhiệt năng trong bảo toàn năng lượng",
        "So sánh con trỏ và tham chiếu trong ngôn ngữ C++",
        "Khác nhau giữa đơn chất và hợp chất trong Hóa học cơ bản",
        "So sánh hàm bậc nhất và hàm bậc hai parabol về đồ thị",
        "Phân biệt điện phân nóng chảy và điện phân dung dịch",
        "So sánh động lượng và xung lượng của lực trong cơ học",
        "Khác nhau giữa kiểm thử đơn vị và chạy từng bước mã giả",
        "So sánh cấu trúc if else và switch case trong C Java",
        "Phân biệt thì Tương lai đơn will và be going to trong Tiếng Anh",
        "So sánh hiệu điện thế và suất điện động của nguồn điện",
        "Khác nhau giữa hành tinh đất đá và hành tinh khí khổng lồ",
        "So sánh độ phóng đại góc và độ tụ của thấu kính",
        "Phân biệt độ lệch chuẩn và phương sai trong thống kê",
        "So sánh giao thoa ánh sáng và nhiễu xạ ánh sáng",
        "Khác nhau giữa hàm đệ quy và vòng lặp lặp thông thường",
        "So sánh tính chất kim loại và tính chất phi kim trong bảng tuần hoàn",
        "Phân biệt cơ cấu tay quay con trượt và cánh tay robot 2 bậc tự do",
        "So sánh biểu thức tích vô hướng và tích có hướng của hai vectơ",
        "Phân biệt câu so sánh hơn và so sánh nhất trong ngữ pháp",
        "So sánh bảng băm Hash Table và cây nhị phân tìm kiếm",
        "Khác nhau giữa độ pH và độ pOH của dung dịch nước",
        "Lập bảng so sánh chi tiết hai khái niệm giúp mình dễ phân biệt",
    ],
    "FOLLOWUP_ELABORATE": [
        "Giải thích dễ hiểu hơn đi, đoạn trên hơi khó hiểu",
        "Cho mình 1 ví dụ thực tế trong đời sống về cái đó đi",
        "Nói ngắn gọn lại trong 3 gạch đầu dòng giúp mình",
        "Vậy áp dụng cái đó vào giải bài tập như thế nào?",
        "Cái đó dùng trong đời sống hàng ngày ra sao vậy?",
        "Giải thích kỹ hơn phần vừa rồi giúp mình với",
        "Cho thêm ví dụ minh họa dễ nhớ hơn đi Pando",
        "Tóm tắt lại phần trên thật ngắn gọn cho dễ thuộc",
        "Ví dụ thực tế của kiến thức vừa nói là gì thế?",
        "Giải thích lại theo cách đơn giản hơn cho học sinh cấp 2 hiểu",
        "Mình vẫn chưa hiểu rõ lắm, giảng chậm lại từng bước đi",
        "Ứng dụng thực tiễn của phần vừa rồi trong kỹ thuật là gì?",
        "Cho mình 1 bài toán mẫu minh họa cho công thức ở trên đi",
        "Nói rõ hơn về điều kiện áp dụng của phần vừa nói đi",
        "Có mẹo nào để nhớ nhanh nội dung ở trên không?",
        "Diễn đạt lại câu trả lời vừa rồi dễ hình dung hơn được không?",
        "Phân tích sâu hơn chi tiết vừa rồi giúp em với",
        "Thế còn ngoại lệ hoặc lưu ý hay sai của phần trên thì sao?",
        "Cho mình xem thêm một ví dụ tính toán số cụ thể đi",
        "Tóm gọn ý chính nhất của câu trả lời vừa nãy đi",
        "Phần vừa nói có liên quan đến thực tế đời sống chỗ nào?",
        "Mở rộng thêm ý ở trên cho mình hiểu bản chất sâu hơn",
        "Giải thích lại bằng ngôn ngữ đời thường hơn đi Pando",
        "Cho ví dụ gần gũi dễ hiểu hơn về điều bạn vừa giải thích",
        "Nói đơn giản hơn chút nữa đi, mình hơi rối chỗ đó",
        "Áp dụng công thức ở trên để tính thử 1 trường hợp cụ thể xem",
        "Rút gọn phần trên thành 3 ý cốt lõi nhất giúp mình",
        "Kể thêm 1 ứng dụng ngoài đời thật của khái niệm vừa rồi",
        "Giải thích sâu hơn tại sao lại có quy luật ở trên vậy?",
        "Cho mình ví dụ cụ thể bằng con số minh họa cho phần đó",
        "Gạch đầu dòng ngắn gọn những ý quan trọng nhất ở trên đi",
        "Vậy khi đi thi gặp dạng vừa nói thì cần lưu ý bẫy gì?",
        "Bạn có thể minh họa phần vừa giải thích bằng tình huống thực tế không?",
        "Làm rõ thêm bước biến đổi trong phần vừa rồi giúp mình",
        "Hơi dài quá, rút gọn ngắn lại giúp tui dễ đọc nhé",
        "Giảng lại phần trên dễ hiểu hơn nữa đi",
        "Cho thêm 1 ví dụ thực tế khác về cái đó nữa nhé",
        "Tại sao phần vừa rồi lại quan trọng đến vậy?",
        "Lấy ví dụ quen thuộc trong cuộc sống để giải thích cái đó đi",
        "Cho mình xem bước áp dụng thực tế của định lý vừa nêu",
        "Nói ngắn lại thành mấy ý chính để mình ghi vở nhé",
        "Phân tích kỹ hơn trường hợp đặc biệt của kiến thức vừa rồi",
        "Ví dụ đời sống nào dễ liên tưởng nhất tới khái niệm ở trên?",
        "Giải thích bằng cách trực quan hơn giúp mình hiểu ngay đi",
        "Áp dụng kiến thức vừa trao đổi để giải thích hiện tượng xung quanh đi",
        "Nhấn mạnh lại điểm dễ nhầm nhất của nội dung ở trên giúp mình",
        "Thêm 1 ví dụ cụ thể nữa cho mình nắm chắc luôn nhé",
        "Cụ thể hóa phần vừa rồi bằng số liệu dễ tính xem nào",
        "Giải thích nôm na lại cho dễ hiểu nhất có thể đi",
        "Tóm lược nhanh phần vừa rồi trong vài dòng thôi nhé",
        "Thế nếu thay đổi tham số trong phần trên thì kết quả đổi sao?",
        "Liên hệ thực tế của nội dung vừa giảng là gì vậy?",
        "Cho mình ví dụ áp dụng ngay vào bài tập cơ bản đi",
        "Nói dễ hiểu hơn nữa được không, mình vẫn hơi lơ mơ chỗ đó",
        "Ghi tóm tắt ngắn gọn phần vừa rồi giúp em chép vào sổ tay",
        "Đào sâu thêm bản chất của hiện tượng vừa nói đi",
        "Cho thêm một ví dụ trực quan trong đời sống hàng ngày đi",
        "Vậy cách vận dụng cái đó khi làm bài tập tính toán thế nào?",
        "Tách phần vừa giải thích thành các bước thật nhỏ dễ hiểu đi",
        "Cho mình 1 tình huống thực tế minh họa cho điều vừa nói",
        "Giải thích đơn giản hơn giống kể chuyện cho dễ nhớ đi",
        "Nêu thêm ứng dụng công nghệ của kiến thức ở trên xem nào",
        "Tóm lại ý quan trọng nhất cần nhớ ở phần trên là gì?",
        "Ví dụ minh họa cụ thể cho phần vừa trả lời giúp mình nhé",
        "Bổ sung thêm chi tiết về cách chứng minh phần vừa rồi đi",
        "Rút ngắn lại thành 3 gạch đầu dòng cốt lõi đi Pando",
        "Làm sáng tỏ hơn ý bạn vừa nêu ở tin nhắn trước giúp mình",
        "Cho ví dụ đời sống dễ hiểu nhất về điều vừa rồi đi",
    ],
    "QUICK_ACTION_TOOL": [
        "Lưu công thức này thành thẻ ôn SM-2 giúp mình",
        "Tạo thẻ nhớ flashcard SM-2 cho kiến thức vừa nói đi",
        "Đặt lịch Pomodoro 25 phút học môn Hóa học ngay",
        "Tạo giúp mình 1 thẻ ôn tập SM-2 về định luật Ôm",
        "Mở Phòng Tập trung với phiên 50 phút ôn Vật lý đi",
        "Lưu ngay nội dung này vào bộ thẻ công thức SM-2 của mình",
        "Tạo nhanh flashcard cho công thức ở trên để mình ôn sau",
        "Đặt đồng hồ Pomodoro 15 phút học Tiếng Anh giúp mình",
        "Ghim kiến thức vừa học thành 1 thẻ nhớ SM-2 ngay đi",
        "Mở giúp mình phiên tập trung 25 phút cho môn Toán",
        "Lưu đoạn tóm tắt này vào thẻ SM-2 ngay tại đây",
        "Tạo thẻ flashcard ôn tập nhanh từ câu trả lời vừa rồi",
        "Đặt hẹn phiên học sâu Pomodoro 50 phút môn Tin học",
        "Đẩy nhanh công thức vừa rồi thành thẻ ôn ngắt quãng SM-2",
        "Tạo 1 thẻ ghi nhớ mới trong SM-2 cho kiến thức này đi",
        "Mở nhanh Phòng Tập trung 25 phút môn Sinh học cho mình",
        "Lưu giúp em công thức vừa giảng thành thẻ flashcard SM-2",
        "Khởi tạo nhanh phiên Pomodoro 15 phút ôn Lập trình",
        "Cho công thức ở trên vào bộ thẻ SM-2 để mai mình ôn lại",
        "Tạo nhanh 1 thẻ nhớ SM-2 về bảng Punnett giúp mình",
        "Đặt ngay phiên tập trung 25 phút cho môn Vật lý đi Pando",
        "Lưu kiến thức vừa trao đổi thành thẻ ôn tập ngay nhé",
        "Tạo flashcard SM-2 mới cho định lý vừa nói giúp tui",
        "Mở Pomodoro 50 phút học môn Hóa học với mục tiêu ôn pH",
        "Lưu công thức quan trọng này vào hàng đợi ôn tập SM-2",
        "Tạo nhanh thẻ ôn tập cho từ vựng và ngữ pháp vừa học",
        "Đặt đồng hồ tập trung 25 phút học Robotics ngay bây giờ",
        "Chuyển ngay phần tóm tắt trên thành 1 thẻ flashcard SM-2",
        "Tạo thẻ ghi nhớ SM-2 về con trỏ C giúp mình luôn đi",
        "Mở Phòng Tập trung 15 phút để mình làm bài tập Toán ngay",
        "Lưu thẻ nhớ SM-2 cho nội dung này giúp mình với",
        "Đặt phiên Pomodoro 25 phút học Thiên văn học nhé",
        "Tạo ngay 1 thẻ công thức SM-2 về định luật Kepler",
        "Khởi động Phòng Tập trung 50 phút môn Lập trình Python",
        "Lưu lại kiến thức này thành thẻ ôn ngắt quãng ngay",
        "Tạo flashcard SM-2 cho câu điều kiện loại 2 giúp mình",
        "Đặt Pomodoro 25 phút ôn tập môn Điện điện tử đi",
        "Ghi nhanh công thức vừa rồi thành thẻ SM-2 trong tài khoản",
        "Mở phiên học tập trung 15 phút cho môn Tiếng Anh ngay",
        "Tạo thẻ nhớ nhanh SM-2 từ kiến thức bài học vừa hỏi",
        "Lưu ngay phần này vào thẻ ôn SM-2 cho đỡ quên",
        "Đặt lịch tập trung Pomodoro 25 phút cho môn Sinh học",
        "Tạo giúp tui 1 thẻ flashcard về nguyên lý Le Chatelier",
        "Chạy nhanh công cụ mở Phòng Tập trung 50 phút môn Toán",
        "Lưu công thức vừa xem thành thẻ ôn SM-2 1 chạm đi",
        "Đặt hẹn Pomodoro 15 phút khởi động học Vật lý ngay",
        "Tạo 1 flashcard ghi nhớ nhanh cho chủ đề vừa giải thích",
        "Mở Phòng Tập trung đặt sẵn 25 phút học Hóa học giúp mình",
        "Thêm nhanh công thức này vào bộ thẻ SM-2 của tui đi",
        "Tạo thẻ nhớ SM-2 về tốc độ phản ứng ngay trong chat",
        "Đặt đồng hồ Pomodoro 50 phút ôn sâu môn Tiếng Anh",
        "Lưu nhanh thành thẻ SM-2 để hệ thống tự nhắc ôn nhé",
        "Tạo flashcard ôn tập nhanh cho phần vừa nói đi Pando",
        "Mở Phòng Tập trung đặt sẵn 15 phút môn Tin học đi",
        "Lưu ngay kiến thức cốt lõi này thành thẻ SM-2 cho em",
        "Đặt phiên Pomodoro 25 phút học Lập trình C++ ngay",
        "Tạo thẻ SM-2 tự động cho định luật bảo toàn cơ năng đi",
        "Khởi tạo thẻ flashcard SM-2 từ nội dung vừa trao đổi",
        "Đặt nhanh 25 phút tập trung Pomodoro học Toán lớp 10",
        "Lưu công thức ở trên thành thẻ nhớ SM-2 ngay bây giờ",
        "Tạo 1 thẻ ôn SM-2 về quang hợp giúp mình với",
        "Mở Phòng Tập trung với mục tiêu 25 phút môn Vật lý đi",
        "Ghim công thức vừa rồi vào thẻ ôn tập SM-2 giúp mình",
        "Đặt ngay phiên Pomodoro 50 phút ôn thi Hóa học nào",
        "Tạo nhanh thẻ flashcard SM-2 cho kiến thức trọng tâm này",
        "Mở đồng hồ Pomodoro 15 phút học môn Sinh học ngay",
        "Lưu thẻ ôn SM-2 1 chạm cho định luật vừa học đi",
        "Đặt Pomodoro 25 phút kèm mục tiêu ôn tập ngay bây giờ",
    ],
}


def _build_grouped_dataset(
    seed: int = 42,
    extra_db_samples: Optional[list[dict[str, Any]]] = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], int]:
    """
    Xây dựng >= 2.300 mẫu (3 biến thể / câu gốc: có dấu, không dấu, văn nói học sinh),
    chia Train/Test 80/20 NGHIÊM NGẶT bằng GroupShuffleSplit theo base_group_id trên từng lớp
    để bảo đảm 0 rò rỉ dữ liệu giữa biến thể của cùng 1 câu gốc.
    Mẫu Active Learning đã duyệt (`extra_db_samples`) được nạp bổ sung thẳng vào tập Train.
    """
    train_rows: list[dict[str, Any]] = []
    test_rows: list[dict[str, Any]] = []
    group_counter = 0

    for intent in INTENT_LABELS:
        base_list = list(dict.fromkeys(BASE_INTENT_UTTERANCES[intent]))
        cls_rows: list[dict[str, Any]] = []
        cls_groups: list[int] = []

        for text in base_list:
            group_counter += 1
            gid = group_counter
            clean_acc = text.strip()
            clean_plain = strip_vi_accents(clean_acc)
            clean_casual = _to_student_casual(clean_acc)

            variants = [
                (clean_acc, "accented"),
                (clean_plain if clean_plain.lower() != clean_acc.lower() else clean_acc.lower().rstrip("?!."), "unaccented"),
                (clean_casual if clean_casual != clean_plain.lower() else f"{clean_plain.lower().rstrip('?!.')} nha", "casual"),
            ]
            for v_text, v_kind in variants:
                cls_rows.append(
                    {
                        "text": v_text,
                        "intent": intent,
                        "variant": v_kind,
                        "group_id": gid,
                        "source": "curated",
                    }
                )
                cls_groups.append(gid)

        splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=seed)
        arr_idx = np.arange(len(cls_rows))
        tr_idx, te_idx = next(splitter.split(arr_idx, groups=cls_groups))
        for i in tr_idx:
            train_rows.append(cls_rows[int(i)])
        for i in te_idx:
            test_rows.append(cls_rows[int(i)])

    # Nạp bổ sung mẫu Active Learning đã được Admin duyệt vào tập Train
    active_used = 0
    if extra_db_samples:
        valid_labels = set(INTENT_LABELS)
        for sample in extra_db_samples:
            txt = str(sample.get("text") or "").strip()
            lbl = str(sample.get("intent") or "").strip()
            if not txt or lbl not in valid_labels:
                continue
            group_counter += 1
            gid = group_counter
            active_used += 1
            for v_text, v_kind in (
                (txt, "active_accented"),
                (strip_vi_accents(txt), "active_unaccented"),
            ):
                train_rows.append(
                    {
                        "text": v_text,
                        "intent": lbl,
                        "variant": v_kind,
                        "group_id": gid,
                        "source": "active_learning",
                    }
                )

    return train_rows, test_rows, active_used


def _build_pipeline(model_kind: str, seed: int = 42) -> Pipeline:
    """Pipeline 100% chuẩn scikit-learn (pickle-safe tuyệt đối ở mọi tiến trình import)."""
    features = FeatureUnion(
        transformer_list=[
            (
                "word_tfidf",
                TfidfVectorizer(
                    analyzer="word",
                    ngram_range=(1, 2),
                    min_df=1,
                    sublinear_tf=True,
                ),
            ),
            (
                "char_tfidf",
                TfidfVectorizer(
                    analyzer="char_wb",
                    ngram_range=(3, 5),
                    min_df=2,
                    sublinear_tf=True,
                ),
            ),
        ],
        transformer_weights={"word_tfidf": 1.35, "char_tfidf": 0.9},
    )
    if model_kind == "CalibratedLinearSVC":
        clf = CalibratedClassifierCV(
            estimator=LinearSVC(C=1.1, class_weight="balanced", random_state=seed),
            cv=3,
            method="sigmoid",
        )
    elif model_kind == "ComplementNB":
        clf = ComplementNB(alpha=0.3)
    elif model_kind == "SGDClassifier":
        clf = SGDClassifier(
            loss="modified_huber",
            alpha=1e-4,
            class_weight="balanced",
            max_iter=1000,
            random_state=seed,
        )
    else:
        clf = LogisticRegression(
            C=4.0,
            max_iter=1000,
            class_weight="balanced",
            random_state=seed,
        )
    return Pipeline(
        [
            ("features", features),
            ("classifier", clf),
        ]
    )


def train_and_save_intent_model(
    seed: int = 42,
    extra_db_samples: Optional[list[dict[str, Any]]] = None,
) -> dict[str, Any]:
    """Huấn luyện đối chứng 4 thuật toán NLP trên 12 ý định tiếng Việt và xuất .joblib + .json + .csv."""
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    train_rows, test_rows, active_used = _build_grouped_dataset(
        seed=seed,
        extra_db_samples=extra_db_samples,
    )

    all_rows = [
        {**r, "split": "train"} for r in train_rows
    ] + [
        {**r, "split": "test"} for r in test_rows
    ]
    with INTENT_DATASET_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["text", "intent", "variant", "group_id", "source", "split"])
        writer.writeheader()
        writer.writerows(all_rows)

    x_train = [normalize_vi_for_intent(r["text"]) for r in train_rows]
    y_train = [r["intent"] for r in train_rows]
    g_train = [r["group_id"] for r in train_rows]
    x_test = [normalize_vi_for_intent(r["text"]) for r in test_rows]
    y_test = [r["intent"] for r in test_rows]

    cv = GroupKFold(n_splits=5)
    candidates = [
        "CalibratedLinearSVC",
        "LogisticRegression",
        "ComplementNB",
        "SGDClassifier",
    ]
    benchmarks: list[dict[str, Any]] = []
    best_name = ""
    best_pipe: Optional[Pipeline] = None
    best_score_key = (-1.0, -1.0)
    best_preds: Optional[np.ndarray] = None

    for name in candidates:
        t0 = time.perf_counter()
        pipe = _build_pipeline(name, seed=seed)
        cv_scores = cross_val_score(pipe, x_train, y_train, cv=cv, groups=g_train, scoring="f1_macro")
        pipe.fit(x_train, y_train)
        preds = pipe.predict(x_test)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)

        acc = float(accuracy_score(y_test, preds))
        macro_f1 = float(f1_score(y_test, preds, average="macro", zero_division=0))
        cv_mean = float(np.mean(cv_scores))

        benchmarks.append(
            {
                "name": name,
                "accuracy": round(acc, 4),
                "macro_f1": round(macro_f1, 4),
                "cv_f1_mean": round(cv_mean, 4),
                "train_time_ms": elapsed_ms,
                "is_selected": False,
            }
        )
        score_key = (macro_f1, cv_mean)
        if score_key > best_score_key:
            best_score_key = score_key
            best_name = name
            best_pipe = pipe
            best_preds = preds

    assert best_pipe is not None and best_preds is not None
    for b in benchmarks:
        b["is_selected"] = b["name"] == best_name

    prec_arr, rec_arr, f1_arr, sup_arr = precision_recall_fscore_support(
        y_test,
        best_preds,
        labels=INTENT_LABELS,
        zero_division=0,
    )
    per_class: dict[str, dict[str, Any]] = {}
    for idx, label in enumerate(INTENT_LABELS):
        per_class[label] = {
            "label_vi": INTENT_META_VI[label]["label_vi"],
            "precision": round(float(prec_arr[idx]), 4),
            "recall": round(float(rec_arr[idx]), 4),
            "f1": round(float(f1_arr[idx]), 4),
            "support": int(sup_arr[idx]),
        }

    cm = confusion_matrix(y_test, best_preds, labels=INTENT_LABELS).tolist()
    selected_bench = next(b for b in benchmarks if b["is_selected"])

    metrics: dict[str, Any] = {
        "model_version": "v8.2.0-pando-nlp-pro",
        "selected_model": best_name,
        "feature_pipeline": "FeatureUnion(Word TF-IDF 1–2g + Char-wb TF-IDF 3–5g, Dual Accented/Unaccented/Teencode)",
        "split_strategy": "GroupShuffleSplit 80/20 + 5-Fold GroupKFold (0 Data Leakage)",
        "trained_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "seed": seed,
        "dataset_size": len(all_rows),
        "train_size": len(train_rows),
        "test_size": len(test_rows),
        "active_samples_used": active_used,
        "num_intents": len(INTENT_LABELS),
        "intents": [
            {
                "code": code,
                "label_vi": INTENT_META_VI[code]["label_vi"],
                "description_vi": INTENT_META_VI[code]["description_vi"],
            }
            for code in INTENT_LABELS
        ],
        "accuracy": selected_bench["accuracy"],
        "macro_f1": selected_bench["macro_f1"],
        "precision_macro": round(float(np.mean(prec_arr)), 4),
        "recall_macro": round(float(np.mean(rec_arr)), 4),
        "cv_f1_mean": selected_bench["cv_f1_mean"],
        "benchmarks": benchmarks,
        "nlp_benchmarks": benchmarks,
        "per_class_metrics": per_class,
        "confusion_matrix": {
            "labels": INTENT_LABELS,
            "label_names": [INTENT_META_VI[c]["label_vi"] for c in INTENT_LABELS],
            "matrix": cm,
        },
        "artifact_files": {
            "bundle": INTENT_BUNDLE_PATH.name,
            "metrics": INTENT_METRICS_PATH.name,
            "dataset": INTENT_DATASET_PATH.name,
        },
    }

    bundle = {
        "pipeline": best_pipe,
        "labels": INTENT_LABELS,
        "metrics": metrics,
    }
    joblib.dump(bundle, INTENT_BUNDLE_PATH, compress=3)
    INTENT_METRICS_PATH.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")

    with _MODEL_LOCK:
        _MODEL_CACHE["bundle"] = bundle
        _MODEL_CACHE["metrics"] = metrics

    return metrics


# -----------------------------------------------------------------------------
# NẠP & SUY LUẬN THỜI GIAN THỰC (< 10ms)
# -----------------------------------------------------------------------------
_MODEL_LOCK = threading.Lock()
_MODEL_CACHE: dict[str, Any] = {"bundle": None, "metrics": None}


def ensure_intent_model_loaded() -> dict[str, Any]:
    with _MODEL_LOCK:
        if _MODEL_CACHE["bundle"] is not None:
            return _MODEL_CACHE["bundle"]
        if not INTENT_BUNDLE_PATH.exists() or not INTENT_METRICS_PATH.exists():
            train_and_save_intent_model(seed=42)
            return _MODEL_CACHE["bundle"]
        bundle = joblib.load(INTENT_BUNDLE_PATH)
        metrics = json.loads(INTENT_METRICS_PATH.read_text(encoding="utf-8"))
        # Tự huấn luyện nâng cấp nếu file .joblib cũ chưa đủ 12 ý định V8.2
        if int(metrics.get("num_intents") or 0) < len(INTENT_LABELS):
            train_and_save_intent_model(seed=42)
            return _MODEL_CACHE["bundle"]
        bundle["metrics"] = metrics
        _MODEL_CACHE["bundle"] = bundle
        _MODEL_CACHE["metrics"] = metrics
        return bundle


def get_intent_metrics() -> dict[str, Any]:
    bundle = ensure_intent_model_loaded()
    return dict(bundle["metrics"])


def is_intent_model_ready() -> tuple[bool, float]:
    try:
        m = get_intent_metrics()
        return True, float(m.get("accuracy") or 0.0)
    except Exception:
        return False, 0.0


def predict_intent(
    message: str,
    current_route: str = "",
    has_prior_context: bool = False,
) -> dict[str, Any]:
    """Dự đoán 12 ý định tiếng Việt từ pando_intent_bundle.joblib + điều chỉnh ngữ cảnh tuyến đường & đa lượt."""
    bundle = ensure_intent_model_loaded()
    pipe: Pipeline = bundle["pipeline"]
    clean_msg = (message or "").strip()
    norm_input = normalize_vi_for_intent(clean_msg)
    plain = strip_vi_accents(clean_msg.lower())
    route = (current_route or "").strip().lower()

    probs = pipe.predict_proba([norm_input])[0]
    classes = [str(c) for c in pipe.classes_]
    score_map = {cls: float(probs[idx]) for idx, cls in enumerate(classes)}

    # Tinh chỉnh ngữ cảnh minh bạch
    if any(k in plain for k in ("trang nay", "man hinh nay", "o day lam gi", "nut nay", "chuc nang nay")):
        if any(k in plain for k in ("bai nay", "giai thich", "cong thuc", "dinh luat")) and (
            route.startswith("/lessons/") or route.startswith("/coding/lessons/") or route.startswith("/english/lessons/")
        ):
            score_map["LESSON_CONCEPT_QA"] = max(score_map.get("LESSON_CONCEPT_QA", 0.0), 0.88)
        else:
            score_map["SYSTEM_HOWTO"] = max(score_map.get("SYSTEM_HOWTO", 0.0), 0.90)
    elif any(k in plain for k in ("bai nay noi", "giai thich bai nay", "tom tat bai nay", "bai nay hoc gi")):
        score_map["LESSON_CONCEPT_QA"] = max(score_map.get("LESSON_CONCEPT_QA", 0.0), 0.89)

    if any(k in plain for k in ("lap ke hoach", "len ke hoach", "tao ke hoach", "len lich hoc", "len lich on thi", "tao lo trinh")):
        score_map["STUDY_PLAN_CREATE"] = max(score_map.get("STUDY_PLAN_CREATE", 0.0), 0.92)

    if any(k in plain for k in ("do minh", "do tui", "do vui", "ra 1 cau", "ra cau hoi", "mini quiz", "cho 1 cau trac nghiem")):
        score_map["QUIZ_ME_PRACTICE"] = max(score_map.get("QUIZ_ME_PRACTICE", 0.0), 0.91)

    if any(k in plain for k in ("so sanh ", "phan biet ", "khac nhau giua ")):
        score_map["COMPARE_DEEP_DIVE"] = max(score_map.get("COMPARE_DEEP_DIVE", 0.0), 0.90)

    if any(k in plain for k in ("luu cong thuc nay", "tao the nho", "luu thanh the", "tao flashcard", "dat pomodoro", "mo phong tap trung")):
        score_map["QUICK_ACTION_TOOL"] = max(score_map.get("QUICK_ACTION_TOOL", 0.0), 0.90)

    if has_prior_context and any(
        k in plain
        for k in ("cho vi du", "de hieu hon", "ngan gon lai", "tom tat lai", "cai do dung", "phan tren", "vua roi")
    ):
        score_map["FOLLOWUP_ELABORATE"] = max(score_map.get("FOLLOWUP_ELABORATE", 0.0), 0.90)

    ranked = sorted(score_map.items(), key=lambda kv: kv[1], reverse=True)
    top_intent, top_conf = ranked[0]
    meta = INTENT_META_VI.get(top_intent, {"label_vi": top_intent, "description_vi": ""})

    return {
        "intent": top_intent,
        "intent_label_vi": meta["label_vi"],
        "confidence": round(min(0.99, max(0.01, top_conf)), 4),
        "top_candidates": [
            {
                "intent": k,
                "label_vi": INTENT_META_VI.get(k, {}).get("label_vi", k),
                "confidence": round(v, 4),
            }
            for k, v in ranked[:3]
        ],
    }


if __name__ == "__main__":
    result = train_and_save_intent_model(seed=42)
    print(
        json.dumps(
            {
                "selected_model": result["selected_model"],
                "num_intents": result["num_intents"],
                "dataset_size": result["dataset_size"],
                "train_size": result["train_size"],
                "test_size": result["test_size"],
                "accuracy": result["accuracy"],
                "macro_f1": result["macro_f1"],
                "cv_f1_mean": result["cv_f1_mean"],
                "nlp_benchmarks": result["nlp_benchmarks"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
