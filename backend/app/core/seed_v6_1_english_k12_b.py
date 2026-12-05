"""
Kho học liệu English Studio V6.1 — Phần 2: Tiếng Anh Phổ thông Lớp 7 đến Lớp 12 (6 bài, 18 bài tập).
Bám sát khung GDPT 2018 & chuẩn CEFR A2 -> B1+ (đến ôn thi Tốt nghiệp THPT).
"""

from __future__ import annotations

K12_LESSONS_PART_B = [
    # =========================================================================
    # LỚP 7 (A2): Thói quen sống khỏe & Thì Quá khứ đơn (Past Simple)
    # =========================================================================
    {
        "track_slug": "k12",
        "slug": "en-k12-grade-07-past-simple",
        "level_code": "GRADE_7",
        "grade_number": 7,
        "cert_code": None,
        "cefr_level": "A2",
        "order_index": 7,
        "title": "Lớp 7: Sống khỏe & Thì Quá khứ đơn (Past Simple)",
        "duration_min": 18,
        "summary": "Kể lại sự việc đã xảy ra trong quá khứ với V-ed / V2 bất quy tắc và trợ động từ didn't / Did.",
        "vocab": [
            {"word": "volunteer", "pos": "v", "ipa": "/ˌvɑːlənˈtɪr/", "meaning": "làm tình nguyện", "example_en": "We volunteered to clean the park yesterday.", "example_vi": "Hôm qua chúng mình đã tình nguyện dọn công viên."},
            {"word": "healthy", "pos": "adj", "ipa": "/ˈhelθi/", "meaning": "khỏe mạnh, lành mạnh", "example_en": "Eating vegetables keeps you healthy.", "example_vi": "Ăn rau xanh giúp bạn khỏe mạnh."},
            {"word": "yesterday", "pos": "adv", "ipa": "/ˈjestərdeɪ/", "meaning": "hôm qua", "example_en": "I went jogging yesterday morning.", "example_vi": "Sáng hôm qua mình đã đi chạy bộ."},
            {"word": "collect", "pos": "v", "ipa": "/kəˈlekt/", "meaning": "thu gom, sưu tầm", "example_en": "They collected plastic bottles last week.", "example_vi": "Tuần trước họ đã thu gom chai nhựa."},
        ],
        "grammar_md": (
            "### Thì Quá khứ đơn cho hành động đã kết thúc hẳn\n"
            "- **Khẳng định:** `S + V-ed` (có quy tắc: `played`, `collected`) hoặc **`V2`** (bất quy tắc: `go → went`, `see → saw`, `buy → bought`).\n"
            "- **Phủ định / Hỏi:** Dùng **`didn't + V0`** và **`Did + S + V0?`** (trả động từ về nguyên mẫu!).\n"
            "- **Dấu hiệu:** `yesterday`, `last week`, `two days ago`, `in 2022`."
        ),
        "formula": [
            {"label": "Chủ ngữ", "value": "I / He / They", "tone": "primary"},
            {"label": "Quá khứ", "value": "V-ed / V2  |  didn't + V0", "tone": "accent"},
            {"label": "Mốc thời gian", "value": "yesterday / last week", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Linh", "en": "What did you do last Sunday?", "vi": "Chủ nhật tuần trước bạn đã làm gì?"},
            {"speaker": "Phúc", "en": "I planted trees with my class at the park.", "vi": "Mình đã trồng cây cùng cả lớp ở công viên."},
            {"speaker": "Linh", "en": "Did you feel tired?", "vi": "Bạn có thấy mệt không?"},
            {"speaker": "Phúc", "en": "No, I didn't. It was really fun!", "vi": "Không đâu. Hoạt động đó rất vui!"},
        ],
        "common_mistakes": [
            {"wrong": "Did you went to the park yesterday?", "right": "Did you go to the park yesterday?", "reason": "Đã mượn trợ động từ `Did` thì động từ chính `went` phải trả về nguyên mẫu `go`."},
            {"wrong": "I didn't played games last night.", "right": "I didn't play games last night.", "reason": "Sau `didn't` luôn dùng động từ nguyên mẫu không `-ed`."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Chia động từ `go` trong ngoặc ở thì Quá khứ đơn: `Yesterday, I ___ to the science museum.`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["went"],
                "hint_text": "`go` là động từ bất quy tắc (V2 bắt đầu bằng chữ `w...`).",
                "why_correct": "Dấu hiệu `Yesterday` yêu cầu thì Quá khứ đơn; dạng V2 của `go` là `went`.",
                "grammar_tip": "Học thuộc 10 động từ bất quy tắc hay gặp nhất: `go-went`, `do-did`, `see-saw`, `have-had`, `eat-ate`.",
            },
            {
                "order_index": 2,
                "exercise_type": "MCQ",
                "prompt_text": "Chọn câu hỏi đúng ở thì Quá khứ đơn:",
                "audio_text": "",
                "options": [
                    "Did you watched the match last night?",
                    "Do you watch the match last night?",
                    "Did you watch the match last night?",
                    "Were you watch the match last night?",
                ],
                "expected_answers": ["Did you watch the match last night?"],
                "hint_text": "`last night` là quá khứ, và sau `Did` động từ phải để nguyên mẫu.",
                "why_correct": "Câu hỏi quá khứ với động từ thường dùng `Did + S + V0` → `Did you watch...`.",
                "grammar_tip": "Không bao giờ dùng `was/were` để hỏi với động từ thường nguyên mẫu.",
            },
            {
                "order_index": 3,
                "exercise_type": "SENTENCE_ORDER",
                "prompt_text": "Sắp xếp thành câu: 'Tuần trước chúng mình đã thu gom chai nhựa'",
                "audio_text": "",
                "options": ["week", "collected", "plastic", "We", "bottles", "last"],
                "expected_answers": ["We collected plastic bottles last week", "We collected plastic bottles last week."],
                "hint_text": "Chủ ngữ `We` + động từ `collected` + tân ngữ `plastic bottles` + thời gian `last week`.",
                "why_correct": "Trạng từ thời gian `last week` thường đặt gọn ở cuối câu sau tân ngữ.",
                "grammar_tip": "Trật tự câu kể chuẩn: S + V + O + Nơi chốn + Thời gian.",
            },
        ],
    },
    # =========================================================================
    # LỚP 8 (A2): Khoa học Công nghệ & So sánh hơn / So sánh nhất
    # =========================================================================
    {
        "track_slug": "k12",
        "slug": "en-k12-grade-08-comparatives",
        "level_code": "GRADE_8",
        "grade_number": 8,
        "cert_code": None,
        "cefr_level": "A2",
        "order_index": 8,
        "title": "Lớp 8: Khoa học Công nghệ & So sánh hơn / So sánh nhất",
        "duration_min": 20,
        "summary": "Phân biệt tính từ ngắn (-er/-est) và tính từ dài (more/the most) khi mô tả thiết bị công nghệ.",
        "vocab": [
            {"word": "convenient", "pos": "adj", "ipa": "/kənˈviːniənt/", "meaning": "tiện lợi", "example_en": "Online learning is more convenient than before.", "example_vi": "Học trực tuyến tiện lợi hơn trước đây."},
            {"word": "efficient", "pos": "adj", "ipa": "/ɪˈfɪʃnt/", "meaning": "hiệu quả, tiết kiệm năng lượng", "example_en": "Solar energy is cleaner and more efficient.", "example_vi": "Năng lượng mặt trời sạch và hiệu quả hơn."},
            {"word": "device", "pos": "n", "ipa": "/dɪˈvaɪs/", "meaning": "thiết bị", "example_en": "This tablet is the lightest device in the lab.", "example_vi": "Máy tính bảng này là thiết bị nhẹ nhất phòng Lab."},
            {"word": "fast", "pos": "adj", "ipa": "/fæst/", "meaning": "nhanh", "example_en": "Fiber internet is faster than 4G.", "example_vi": "Mạng cáp quang nhanh hơn 4G."},
        ],
        "grammar_md": (
            "### Phân biệt tính từ ngắn (1 âm tiết) và tính từ dài (≥ 2 âm tiết)\n"
            "- **Tính từ ngắn (`fast`, `small`):** So sánh hơn `adj-er + than` (`faster than`) • So sánh nhất `the + adj-est` (`the fastest`).\n"
            "- **Tính từ dài (`convenient`, `modern`):** So sánh hơn `more + adj + than` • So sánh nhất `the most + adj`.\n"
            "- **Bất quy tắc cần nhớ:** `good → better → the best` • `bad → worse → the worst`."
        ),
        "formula": [
            {"label": "Tính từ ngắn", "value": "faster than  |  the fastest", "tone": "primary"},
            {"label": "Tính từ dài", "value": "more modern than  |  the most modern", "tone": "accent"},
            {"label": "Bất quy tắc", "value": "good → better → the best", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Như", "en": "Which laptop is faster, Model A or Model B?", "vi": "Máy tính nào nhanh hơn, mẫu A hay mẫu B?"},
            {"speaker": "Hùng", "en": "Model B is faster and lighter than Model A.", "vi": "Mẫu B nhanh hơn và nhẹ hơn mẫu A."},
            {"speaker": "Như", "en": "Is it also the most expensive one?", "vi": "Nó cũng là máy đắt nhất à?"},
            {"speaker": "Hùng", "en": "Actually, it's cheaper than I thought!", "vi": "Thật ra nó rẻ hơn mình nghĩ nhiều!"},
        ],
        "common_mistakes": [
            {"wrong": "This phone is more faster than mine.", "right": "This phone is faster than mine.", "reason": "Không dùng đồng thời cả `more` lẫn đuôi `-er` (lỗi so sánh kép)."},
            {"wrong": "She is best student in class.", "right": "She is the best student in class.", "reason": "So sánh nhất luôn bắt buộc có mạo từ `the` đứng trước."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Chọn đáp án đúng: `A modern computer is ___ than an old calculator.`",
                "audio_text": "",
                "options": ["powerfuler", "more powerful", "the most powerful", "more powerfuler"],
                "expected_answers": ["more powerful"],
                "hint_text": "`powerful` có 3 âm tiết (tính từ dài) và trong câu có chữ `than` (so sánh hơn).",
                "why_correct": "So sánh hơn của tính từ dài dùng `more + adj + than` → `more powerful than`.",
                "grammar_tip": "Thấy `than` → chọn so sánh hơn (`-er` / `more`); thấy `the ... in/of` → chọn so sánh nhất (`-est` / `most`).",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Viết dạng so sánh hơn của tính từ bất quy tắc `good`: `My English is ___ than last year.`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["better"],
                "hint_text": "`good` không thêm `-er`; dạng so sánh hơn bắt đầu bằng chữ `b...`.",
                "why_correct": "`good → better` (so sánh hơn) → `the best` (so sánh nhất).",
                "grammar_tip": "Cẩn thận 2 cặp bất quy tắc phổ biến nhất trong đề kiểm tra lớp 8: `good/better/best` và `bad/worse/worst`.",
            },
            {
                "order_index": 3,
                "exercise_type": "LISTEN_PICK",
                "prompt_text": "Nghe câu nhận xét và chọn đúng ưu điểm của năng lượng mặt trời:",
                "audio_text": "Solar energy is cleaner and more efficient than coal.",
                "options": [
                    "Sạch hơn và hiệu quả hơn than đá",
                    "Đắt hơn và chậm hơn than đá",
                    "Nặng hơn và cũ hơn than đá",
                    "Nhỏ hơn và đắt nhất trong các nguồn điện",
                ],
                "expected_answers": ["Sạch hơn và hiệu quả hơn than đá"],
                "hint_text": "Chú ý hai tính từ so sánh hơn `cleaner` và `more efficient`.",
                "why_correct": "Câu đọc rõ `cleaner` (sạch hơn) và `more efficient` (hiệu quả hơn) `than coal` (so với than đá).",
                "grammar_tip": "Nghe đuôi `-er` hoặc từ `more` để nhận diện ngay phép so sánh trong câu.",
            },
        ],
    },
    # =========================================================================
    # LỚP 9 (A2+): Câu điều kiện loại 1–2 & Câu tường thuật cơ bản
    # =========================================================================
    {
        "track_slug": "k12",
        "slug": "en-k12-grade-09-conditionals",
        "level_code": "GRADE_9",
        "grade_number": 9,
        "cert_code": None,
        "cefr_level": "A2+",
        "order_index": 9,
        "title": "Lớp 9: Câu Điều kiện loại 1–2 & Lời nói Gián tiếp cơ bản",
        "duration_min": 22,
        "summary": "Phân biệt giả thiết có thật (Loại 1) vs không có thật ở hiện tại (Loại 2) chuẩn đề thi vào lớp 10.",
        "vocab": [
            {"word": "recycle", "pos": "v", "ipa": "/ˌriːˈsaɪkl/", "meaning": "tái chế", "example_en": "If we recycle more, the Earth will be cleaner.", "example_vi": "Nếu ta tái chế nhiều hơn, Trái Đất sẽ sạch hơn."},
            {"word": "environment", "pos": "n", "ipa": "/ɪnˈvaɪrənmənt/", "meaning": "môi trường", "example_en": "Protecting the environment is everyone's duty.", "example_vi": "Bảo vệ môi trường là trách nhiệm của mọi người."},
            {"word": "confident", "pos": "adj", "ipa": "/ˈkɑːnfɪdənt/", "meaning": "tự tin", "example_en": "If you practice daily, you will feel confident.", "example_vi": "Nếu bạn luyện mỗi ngày, bạn sẽ thấy tự tin."},
            {"word": "solution", "pos": "n", "ipa": "/səˈluːʃn/", "meaning": "giải pháp", "example_en": "If I were a scientist, I would design green solutions.", "example_vi": "Nếu tôi là nhà khoa học, tôi sẽ thiết kế các giải pháp xanh."},
        ],
        "grammar_md": (
            "### So sánh Câu Điều kiện Loại 1 và Loại 2\n"
            "- **Loại 1 (Có thể xảy ra ở hiện tại/tương lai):** `If + S + V (Hiện tại đơn), S + will/can + V0`.\n"
            "- **Loại 2 (Giả định trái thực tế ở hiện tại):** `If + S + V2/ed (to be dùng WERE cho mọi ngôi), S + would/could + V0`.\n"
            "- **Mẹo làm bài thi vào 10:** Nhìn vế có `will` → chọn Hiện tại đơn; nhìn vế có `would` → chọn Quá khứ đơn (`V2/were`)."
        ),
        "formula": [
            {"label": "Loại 1 (Có thật)", "value": "If + S + V(s/es), S + will + V0", "tone": "primary"},
            {"label": "Loại 2 (Giả định)", "value": "If + S + V2 / were, S + would + V0", "tone": "accent"},
        ],
        "dialogue": [
            {"speaker": "Tú", "en": "What will happen if we reduce plastic waste?", "vi": "Điều gì sẽ xảy ra nếu ta giảm rác thải nhựa?"},
            {"speaker": "Chi", "en": "If we reduce plastic waste, marine animals will be safer.", "vi": "Nếu ta giảm rác nhựa, sinh vật biển sẽ an toàn hơn."},
            {"speaker": "Tú", "en": "If you were the school principal, what would you do?", "vi": "Nếu bạn là hiệu trưởng, bạn sẽ làm gì?"},
            {"speaker": "Chi", "en": "I would build a bigger STEM lab and garden.", "vi": "Mình sẽ xây phòng thí nghiệm STEM và vườn sinh học lớn hơn."},
        ],
        "common_mistakes": [
            {"wrong": "If it will rain tomorrow, I will stay home.", "right": "If it rains tomorrow, I will stay home.", "reason": "Tuyệt đối KHÔNG dùng `will` bên trong mệnh đề `If`; mệnh đề `If` loại 1 chỉ dùng Hiện tại đơn."},
            {"wrong": "If I am you, I would study harder.", "right": "If I were you, I would study harder.", "reason": "Giả định trái thực tế ('nếu tôi là bạn') dùng loại 2 với `were`."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Chọn đáp án đúng (Điều kiện loại 1): `If she ___ hard, she will pass the entrance exam.`",
                "audio_text": "",
                "options": ["will study", "studies", "studied", "studying"],
                "expected_answers": ["studies"],
                "hint_text": "Vế sau có `will pass` → loại 1; mệnh đề `If` chia Hiện tại đơn theo chủ ngữ `she`.",
                "why_correct": "Trong mệnh đề `If` của câu điều kiện loại 1, dùng Hiện tại đơn: `she` → `studies`.",
                "grammar_tip": "Không đặt `will` ngay sau `If`!",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Điền động từ `to be` chuẩn cho câu điều kiện loại 2: `If I ___ you, I would join the coding club.`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["were"],
                "hint_text": "Trong câu điều kiện loại 2, `to be` dùng một dạng duy nhất cho tất cả các ngôi `I/He/She/They`.",
                "why_correct": "`If I were you, I would...` là mẫu câu khuyên chuẩn mực của câu điều kiện loại 2.",
                "grammar_tip": "Mọi chủ ngữ trong mệnh đề `If` loại 2 đều ưu tiên dùng `were` trong bài thi chuẩn.",
            },
            {
                "order_index": 3,
                "exercise_type": "SENTENCE_ORDER",
                "prompt_text": "Ghép câu điều kiện loại 1: 'Nếu trời mưa, chúng mình sẽ ở nhà'",
                "audio_text": "",
                "options": ["stay", "rains,", "we", "If", "home", "it", "will"],
                "expected_answers": ["If it rains, we will stay home", "If it rains, we will stay home."],
                "hint_text": "Mệnh đề điều kiện `If it rains,` đứng trước, mệnh đề kết quả `we will stay home` đứng sau.",
                "why_correct": "Đúng mẫu `If + S + V(s/es), S + will + V0` với dấu phẩy ngăn cách hai vế.",
                "grammar_tip": "Khi `If` đứng đầu câu thì có dấu phẩy `,` ở giữa; khi `If` đứng giữa câu thì bỏ dấu phẩy.",
            },
        ],
    },
    # =========================================================================
    # LỚP 10 (B1): Phát minh Khoa học & Thì Hiện tại hoàn thành (Present Perfect)
    # =========================================================================
    {
        "track_slug": "k12",
        "slug": "en-k12-grade-10-present-perfect",
        "level_code": "GRADE_10",
        "grade_number": 10,
        "cert_code": None,
        "cefr_level": "B1",
        "order_index": 10,
        "title": "Lớp 10: Phát minh Khoa học & Thì Hiện tại hoàn thành (Present Perfect)",
        "duration_min": 22,
        "summary": "Diễn tả phát minh/trải nghiệm kéo dài tới hiện tại với have/has + V3/ed, phân biệt since và for.",
        "vocab": [
            {"word": "invention", "pos": "n", "ipa": "/ɪnˈvenʃn/", "meaning": "phát minh", "example_en": "The smartphone is a life-changing invention.", "example_vi": "Điện thoại thông minh là một phát minh làm thay đổi cuộc sống."},
            {"word": "transform", "pos": "v", "ipa": "/trænsˈfɔːrm/", "meaning": "biến đổi hoàn toàn", "example_en": "The Internet has transformed how students learn.", "example_vi": "Internet đã thay đổi hoàn toàn cách học sinh học tập."},
            {"word": "valuable", "pos": "adj", "ipa": "/ˈvæljuəbl/", "meaning": "quý giá, hữu ích", "example_en": "Sensors provide valuable data for experiments.", "example_vi": "Cảm biến cung cấp dữ liệu quý giá cho thí nghiệm."},
            {"word": "since", "pos": "prep", "ipa": "/sɪns/", "meaning": "kể từ (mốc thời gian)", "example_en": "I have studied Python since 2024.", "example_vi": "Mình đã học Python kể từ năm 2024."},
        ],
        "grammar_md": (
            "### 1. Khi nào dùng Hiện tại hoàn thành (`have / has + V3/ed`)?\n"
            "- Hành động bắt đầu trong quá khứ và **vẫn tiếp diễn hoặc còn kết quả ở hiện tại**.\n"
            "- Trải nghiệm trong đời (`ever`, `never`, `already`, `yet`, `just`, `recently`).\n\n"
            "### 2. Phân biệt nhanh `SINCE` và `FOR`\n"
            "- **`since` + mốc thời gian** (`since 2023`, `since Monday`, `since I was 10`).\n"
            "- **`for` + khoảng thời gian** (`for 3 years`, `for two hours`)."
        ),
        "formula": [
            {"label": "Chủ ngữ", "value": "I/We/They → have  |  He/She/It → has", "tone": "primary"},
            {"label": "Phân từ 2", "value": "V3 / V-ed (built, changed)", "tone": "accent"},
            {"label": "Thời gian", "value": "since + mốc  |  for + khoảng", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Khang", "en": "Have you ever built a small robot?", "vi": "Bạn đã từng lắp ráp một chú rô-bốt nhỏ chưa?"},
            {"speaker": "Trâm", "en": "Yes, I have! Our team has worked on a 2-DOF arm for three months.", "vi": "Rồi chứ! Nhóm mình đã làm cánh tay 2 bậc tự do được ba tháng nay."},
            {"speaker": "Khang", "en": "Amazing! Has it worked smoothly yet?", "vi": "Tuyệt quá! Nó đã chạy ổn định chưa?"},
            {"speaker": "Trâm", "en": "Yes, we have just finished testing the sensors.", "vi": "Rồi, tụi mình vừa hoàn tất kiểm thử cảm biến xong."},
        ],
        "common_mistakes": [
            {"wrong": "I have learned English since 5 years.", "right": "I have learned English for 5 years.", "reason": "`5 years` là một **khoảng thời gian**, bắt buộc dùng `for` (không dùng `since`)."},
            {"wrong": "She has finish her project.", "right": "She has finished her project.", "reason": "Sau `have/has` luôn phải dùng quá khứ phân từ `V3/V-ed`, không dùng nguyên mẫu."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Chọn đáp án đúng: `Artificial intelligence ___ education rapidly since 2022.`",
                "audio_text": "",
                "options": ["changed", "has changed", "have changed", "is changing"],
                "expected_answers": ["has changed"],
                "hint_text": "Thấy `since 2022` → Hiện tại hoàn thành; chủ ngữ `Artificial intelligence` là danh từ không đếm được (số ít).",
                "why_correct": "`since + mốc thời gian` đi với Hiện tại hoàn thành, và chủ ngữ số ít đi với `has + V3/ed` → `has changed`.",
                "grammar_tip": "`since + năm` → dùng `have/has + V3/ed`; còn `in + năm` (không có `since`) → dùng Quá khứ đơn `V2/ed`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Điền `since` hoặc `for`: `We have lived in Can Tho ___ ten years.`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["for"],
                "hint_text": "`ten years` (10 năm) là một khoảng thời gian hay một mốc điểm trên lịch?",
                "why_correct": "`ten years` là khoảng thời gian kéo dài nên phải dùng `for`.",
                "grammar_tip": "Mẹo nhớ: đếm được bao lâu (`3 days`, `10 years`) → `for`; chỉ ra từ lúc nào (`2020`, `last May`) → `since`.",
            },
            {
                "order_index": 3,
                "exercise_type": "LISTEN_PICK",
                "prompt_text": "Nghe và xác định nhóm của Trâm đã làm cánh tay rô-bốt trong bao lâu:",
                "audio_text": "Our team has worked on a robotics arm for three months.",
                "options": ["3 tuần", "3 tháng", "3 năm", "Từ năm 2023"],
                "expected_answers": ["3 tháng"],
                "hint_text": "Nghe cụm đi sau chữ `for`.",
                "why_correct": "Âm thanh đọc rõ `for three months` (trong 3 tháng).",
                "grammar_tip": "Chú ý phân biệt nhanh `weeks` (tuần), `months` (tháng) và `years` (năm) khi nghe.",
            },
        ],
    },
    # =========================================================================
    # LỚP 11 (B1): Thành phố Tương lai — Modal Verbs & Mệnh đề Quan hệ
    # =========================================================================
    {
        "track_slug": "k12",
        "slug": "en-k12-grade-11-modals-relatives",
        "level_code": "GRADE_11",
        "grade_number": 11,
        "cert_code": None,
        "cefr_level": "B1",
        "order_index": 11,
        "title": "Lớp 11: Thành phố Thông minh — Động từ Khuyết thiếu & Mệnh đề Quan hệ",
        "duration_min": 22,
        "summary": "Phân biệt must / have to / mustn't và nối câu học thuật bằng đại từ quan hệ who, which, that, where.",
        "vocab": [
            {"word": "sustainable", "pos": "adj", "ipa": "/səˈsteɪnəbl/", "meaning": "bền vững", "example_en": "Smart cities aim for sustainable transport.", "example_vi": "Các đô thị thông minh hướng tới giao thông bền vững."},
            {"word": "infrastructure", "pos": "n", "ipa": "/ˈɪnfrəstrʌktʃər/", "meaning": "cơ sở hạ tầng", "example_en": "Green infrastructure reduces urban heat.", "example_vi": "Hạ tầng xanh giúp giảm nhiệt độ đô thị."},
            {"word": "pedestrian", "pos": "n", "ipa": "/pəˈdestriən/", "meaning": "người đi bộ", "example_en": "The zone which is reserved for pedestrians is very quiet.", "example_vi": "Khu vực dành riêng cho người đi bộ rất yên tĩnh."},
            {"word": "mustn't", "pos": "modal", "ipa": "/ˈmʌsnt/", "meaning": "không được phép (cấm)", "example_en": "Drivers mustn't enter pedestrian zones.", "example_vi": "Tài xế không được phép đi vào phố đi bộ."},
        ],
        "grammar_md": (
            "### 1. Phân biệt `mustn't` (Cấm) vs `don't have to` (Không cần thiết)\n"
            "- **`mustn't`** = bị cấm tuyệt đối (vd: `You mustn't touch live wires.`).\n"
            "- **`don't have to`** = không bắt buộc, làm hay không đều được.\n\n"
            "### 2. Đại từ quan hệ nối 2 câu thành 1 câu học thuật\n"
            "- **`who`** thay cho người • **`which`** thay cho vật • **`where`** thay cho nơi chốn • **`that`** thay cho cả người/vật trong mệnh đề xác định (không đứng sau dấu phẩy `,`)."
        ),
        "formula": [
            {"label": "Danh từ trước", "value": "The engineer / The sensor", "tone": "primary"},
            {"label": "Đại từ quan hệ", "value": "who (người)  |  which (vật)", "tone": "accent"},
            {"label": "Mệnh đề bổ nghĩa", "value": "designed this solar roof", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Khánh", "en": "The city which uses smart sensors saves 30% electricity.", "vi": "Thành phố dùng cảm biến thông minh tiết kiệm được 30% điện năng."},
            {"speaker": "Yến", "en": "And citizens don't have to wait long for electric buses.", "vi": "Và người dân không phải chờ xe buýt điện quá lâu."},
            {"speaker": "Khánh", "en": "That's the kind of sustainable future we should build.", "vi": "Đó chính là tương lai bền vững chúng ta nên xây dựng."},
        ],
        "common_mistakes": [
            {"wrong": "The scientist which invented this won a prize.", "right": "The scientist who invented this won a prize.", "reason": "`scientist` là người nên phải dùng `who` (hoặc `that`), không dùng `which`."},
            {"wrong": "Can Tho, that is in the Mekong Delta, is growing fast.", "right": "Can Tho, which is in the Mekong Delta, is growing fast.", "reason": "Không dùng `that` ngay sau dấu phẩy trong mệnh đề quan hệ không xác định."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Chọn đại từ quan hệ đúng: `The engineer ___ designed the smart traffic light is my uncle.`",
                "audio_text": "",
                "options": ["which", "who", "where", "whose"],
                "expected_answers": ["who"],
                "hint_text": "`The engineer` (kỹ sư) là danh từ chỉ người và làm chủ ngữ cho động từ `designed`.",
                "why_correct": "`who` thay thế cho danh từ chỉ người làm chủ ngữ của mệnh đề quan hệ.",
                "grammar_tip": "Kiểm tra từ đứng ngay trước chỗ trống: Người + V → `who`; Vật + V → `which`; Danh từ sở hữu + N → `whose`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Điền đại từ quan hệ đứng sau dấu phẩy (chỉ vật): `Solar power, ___ is renewable, helps cut emissions.`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["which"],
                "hint_text": "Nhớ quy tắc cấm dùng `that` sau dấu phẩy `,`.",
                "why_correct": "`Solar power` là sự vật và có dấu phẩy phía trước, nên chỉ được dùng `which`.",
                "grammar_tip": "Thấy dấu phẩy `,` trước chỗ trống → loại ngay `that`!",
            },
            {
                "order_index": 3,
                "exercise_type": "MCQ",
                "prompt_text": "Chọn câu mang nghĩa **'Không bắt buộc phải mặc đồng phục vào Chủ nhật'**:",
                "audio_text": "",
                "options": [
                    "You mustn't wear a uniform on Sunday.",
                    "You don't have to wear a uniform on Sunday.",
                    "You must wear a uniform on Sunday.",
                    "You cannot wearing a uniform on Sunday.",
                ],
                "expected_answers": ["You don't have to wear a uniform on Sunday."],
                "hint_text": "`mustn't` là 'bị cấm', còn 'không bắt buộc' dùng `don't have to`.",
                "why_correct": "`don't have to + V0` diễn tả sự không cần thiết/không bắt buộc, khác hẳn `mustn't` (cấm).",
                "grammar_tip": "Cặp bẫy kinh điển ở đề thi THPT: `mustn't` (Cấm) ≠ `don't have to` (Không cần).",
            },
        ],
    },
    # =========================================================================
    # LỚP 12 (B1+): AI & Hướng nghiệp — Câu Bị động Nâng cao & Đọc hiểu THPT
    # =========================================================================
    {
        "track_slug": "k12",
        "slug": "en-k12-grade-12-passive-ai-career",
        "level_code": "GRADE_12",
        "grade_number": 12,
        "cert_code": None,
        "cefr_level": "B1+",
        "order_index": 12,
        "title": "Lớp 12: Trí tuệ nhân tạo & Hướng nghiệp — Câu Bị động & Chiến thuật THPT",
        "duration_min": 25,
        "summary": "Thành thạo công thức câu bị động qua các thì (be + V3/ed) và kỹ thuật đọc tìm ý chính đề thi Tốt nghiệp THPT.",
        "vocab": [
            {"word": "automate", "pos": "v", "ipa": "/ˈɔːtəmeɪt/", "meaning": "tự động hóa", "example_en": "Repetitive tasks are automated by software.", "example_vi": "Các tác vụ lặp lại được tự động hóa bởi phần mềm."},
            {"word": "adaptable", "pos": "adj", "ipa": "/əˈdæptəbl/", "meaning": "dễ thích nghi", "example_en": "Future graduates must stay adaptable.", "example_vi": "Sinh viên tương lai cần giữ khả năng thích nghi tốt."},
            {"word": "analyze", "pos": "v", "ipa": "/ˈænəlaɪz/", "meaning": "phân tích", "example_en": "Medical images can be analyzed accurately by AI.", "example_vi": "Ảnh y khoa có thể được AI phân tích chính xác."},
            {"word": "lifelong learning", "pos": "n", "ipa": "/ˈlaɪflɔːŋ ˈlɜːrnɪŋ/", "meaning": "học tập suốt đời", "example_en": "Lifelong learning is essential in the digital era.", "example_vi": "Học tập suốt đời là thiết yếu trong kỷ nguyên số."},
        ],
        "grammar_md": (
            "### 1. Xương sống của mọi Câu Bị động (Passive Voice): `BE + V3/ed`\n"
            "- Hiện tại đơn: `am / is / are + V3/ed` (`Data is stored securely.`)\n"
            "- Quá khứ đơn: `was / were + V3/ed` (`The app was launched in 2025.`)\n"
            "- Động từ khuyết thiếu: `can / should / must + be + V3/ed` (`Tasks can be automated.`)\n\n"
            "### 2. Mẹo nhận diện Câu Bị động trong đề thi THPT\n"
            "Nhìn **chủ ngữ là vật** (không tự thực hiện hành động được) hoặc thấy **`by + tác nhân`** phía sau → chia bị động!"
        ),
        "formula": [
            {"label": "Đối tượng chịu tác động", "value": "Medical data / The model", "tone": "primary"},
            {"label": "Động từ be chia theo thì", "value": "is / was / can be", "tone": "accent"},
            {"label": "Quá khứ phân từ", "value": "analyzed / trained (V3/ed)", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Phóng viên", "en": "How is AI used in modern hospitals today?", "vi": "AI hiện nay được ứng dụng ra sao ở các bệnh viện hiện đại?"},
            {"speaker": "Chuyên gia", "en": "Thousands of X-ray scans are analyzed in seconds to assist doctors.", "vi": "Hàng nghìn ảnh X-quang được phân tích trong vài giây để hỗ trợ bác sĩ."},
            {"speaker": "Phóng viên", "en": "Will doctors be replaced completely?", "vi": "Liệu bác sĩ có bị thay thế hoàn toàn không?"},
            {"speaker": "Chuyên gia", "en": "No. Empathy and final decisions must still be made by humans.", "vi": "Không. Sự thấu cảm và quyết định cuối cùng vẫn phải do con người thực hiện."},
        ],
        "common_mistakes": [
            {"wrong": "The report must submit before Friday.", "right": "The report must be submitted before Friday.", "reason": "`The report` (bản báo cáo) không thể tự nộp; phải dùng bị động `must be + V3/ed`."},
            {"wrong": "The new lab was build in 2024.", "right": "The new lab was built in 2024.", "reason": "Quá khứ phân từ V3 của `build` là `built`, không giữ nguyên `build`."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Chọn dạng bị động chuẩn đề THPT: `This robotics project ___ by Grade 12 students last semester.`",
                "audio_text": "",
                "options": ["designed", "was designed", "is designed", "has designed"],
                "expected_answers": ["was designed"],
                "hint_text": "Chủ ngữ là vật (`project`), có `by Grade 12 students` và mốc quá khứ `last semester`.",
                "why_correct": "Bị động thì Quá khứ đơn với chủ ngữ số ít dùng `was + V3/ed` → `was designed`.",
                "grammar_tip": "Kiểm tra nhanh 2 bước: (1) Chủ ngữ làm hay bị làm? (2) Thì nào? → Ghép đúng dạng `be + V3/ed`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Điền 2 từ còn thiếu để hoàn thành câu bị động với `can`: `Complex problems can ___ ___ faster with AI.` (dùng động từ `solve`)",
                "audio_text": "",
                "options": [],
                "expected_answers": ["be solved"],
                "hint_text": "Bị động của động từ khuyết thiếu là `modal + be + V3/ed`.",
                "why_correct": "Sau `can`, động từ `be` giữ nguyên mẫu và `solve` thêm `-d` thành phân từ `solved` → `be solved`.",
                "grammar_tip": "`can/will/must/should + be + V3/ed` xuất hiện cực dày trong đề Tốt nghiệp THPT.",
            },
            {
                "order_index": 3,
                "exercise_type": "LISTEN_PICK",
                "prompt_text": "Nghe câu trả lời của chuyên gia và chọn ý đúng nhất:",
                "audio_text": "AI assists doctors by analyzing scans quickly, but final decisions must be made by humans.",
                "options": [
                    "AI hỗ trợ phân tích ảnh nhanh, nhưng quyết định cuối cùng vẫn do con người đưa ra",
                    "AI sẽ thay thế hoàn toàn bác sĩ trong mọi bệnh viện",
                    "Bệnh viện không được phép dùng AI phân tích ảnh X-quang",
                    "Con người không cần học thêm kỹ năng mới trong kỷ nguyên AI",
                ],
                "expected_answers": ["AI hỗ trợ phân tích ảnh nhanh, nhưng quyết định cuối cùng vẫn do con người đưa ra"],
                "hint_text": "Chú ý vế sau từ nối `but`: `final decisions must be made by humans`.",
                "why_correct": "Câu nêu hai vế rõ ràng: `assists doctors` (hỗ trợ bác sĩ) và `final decisions must be made by humans` (quyết định cuối do con người thực hiện).",
                "grammar_tip": "Trong bài nghe/đọc hiểu, thông tin chốt quan trọng thường nằm ngay sau `but / however`.",
            },
        ],
    },
]
