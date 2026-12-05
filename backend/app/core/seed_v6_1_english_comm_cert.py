"""
Kho học liệu English Studio V6.1 — Phần 3:
- Lộ trình 2: Từ Mất gốc đến Giao tiếp Ổn áp (4 cấp ZERO -> BASIC -> CONVERSATIONAL -> CONFIDENT)
- Lộ trình 3: Luyện thi Chứng chỉ & Bằng cấp (4 chứng chỉ: IELTS, TOEIC, VSTEP, CAMBRIDGE)
Tổng: 8 bài học chuyên sâu, 24 bài tập thực hành.
"""

from __future__ import annotations

COMM_AND_CERT_LESSONS = [
    # =========================================================================
    # GIAO TIẾP CẤP 0 (ZERO — Pre-A1): IPA & Ghép câu S + V + O
    # =========================================================================
    {
        "track_slug": "communication",
        "slug": "en-comm-00-zero-ipa-svo",
        "level_code": "ZERO",
        "grade_number": None,
        "cert_code": None,
        "cefr_level": "Pre-A1",
        "order_index": 1,
        "title": "Cấp 0 (Mất gốc): Phiên âm IPA cốt lõi & Công thức ghép câu S–V–O",
        "duration_min": 20,
        "summary": "Lấy lại gốc từ con số 0: phân biệt nguyên âm ngắn/dài IPA, bật âm cuối và lắp ghép mọi câu đúng khung S + V + O.",
        "vocab": [
            {"word": "ship / sheep", "pos": "n", "ipa": "/ʃɪp/ – /ʃiːp/", "meaning": "con tàu (/ɪ/ ngắn) – con cừu (/iː/ dài)", "example_en": "I see a big ship.", "example_vi": "Tôi nhìn thấy một con tàu lớn."},
            {"word": "student", "pos": "n", "ipa": "/ˈstuːdnt/", "meaning": "học sinh, sinh viên", "example_en": "I am a student.", "example_vi": "Tôi là một học sinh."},
            {"word": "understand", "pos": "v", "ipa": "/ˌʌndərˈstænd/", "meaning": "hiểu", "example_en": "I understand this rule now.", "example_vi": "Bây giờ tôi đã hiểu quy tắc này."},
            {"word": "speak", "pos": "v", "ipa": "/spiːk/", "meaning": "nói (ngôn ngữ)", "example_en": "We speak English every day.", "example_vi": "Chúng tôi nói Tiếng Anh mỗi ngày."},
        ],
        "grammar_md": (
            "### 1. Hai quy tắc phát âm IPA giúp hết 'đọc kiểu Tiếng Việt'\n"
            "- **Dấu hai chấm `:` trong IPA là âm dài:** `/iː/` trong `sheep` kéo dài hơi hơn `/ɪ/` trong `ship`.\n"
            "- **Âm cuối (Ending Sounds):** Tiếng Anh phân biệt nghĩa nhờ âm cuối (`/t/, /d/, /s/, /k/`): `rice` (/s/) ≠ `right` (/t/) ≠ `ride` (/d/).\n\n"
            "### 2. Công thức xương sống của 90% câu Tiếng Anh: `S + V + O`\n"
            "- **Chủ ngữ (`S`):** Ai làm? (`I, You, We, They, He, She`).\n"
            "- **Động từ (`V`):** Làm gì (`like, study, drink`) HOẶC là gì (`am, is, are`). **Mỗi câu đơn chỉ dùng 1 động từ chính!**\n"
            "- **Tân ngữ / Bổ ngữ (`O`):** Đối tượng chịu tác động (`English, coffee, happy`)."
        ),
        "formula": [
            {"label": "1. Chủ ngữ (S)", "value": "I / You / He / She", "tone": "primary"},
            {"label": "2. Động từ (V)", "value": "study / am / is", "tone": "accent"},
            {"label": "3. Tân ngữ (O)", "value": "English / a student", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Giáo viên", "en": "Don't be afraid! Start with short, clear sentences.", "vi": "Đừng ngại! Hãy bắt đầu bằng những câu ngắn và rõ ràng."},
            {"speaker": "Học viên", "en": "I am a beginner. I study English every morning.", "vi": "Em là người mới bắt đầu. Em học Tiếng Anh mỗi sáng."},
            {"speaker": "Giáo viên", "en": "Great! Notice how you don't put 'am' before 'study'.", "vi": "Tuyệt lắm! Chú ý cách em không đặt 'am' trước 'study'."},
        ],
        "common_mistakes": [
            {"wrong": "I am study English.", "right": "I study English.", "reason": "Lỗi kinh điển số 1 của người mất gốc: không dùng `am/is/are` trước động từ thường nguyên mẫu (`study`, `go`, `like`)."},
            {"wrong": "She very kind.", "right": "She is very kind.", "reason": "`kind` là tính từ, không phải động từ; câu thiếu động từ nên phải thêm `is`."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Chọn câu **đúng cấu trúc S + V + O** (tránh lỗi dùng thừa `am` trước động từ thường):",
                "audio_text": "",
                "options": [
                    "I am work in Can Tho.",
                    "I work in Can Tho.",
                    "I working in Can Tho.",
                    "I is work in Can Tho.",
                ],
                "expected_answers": ["I work in Can Tho."],
                "hint_text": "`work` đã là động từ chính rồi, không cần chèn `am` phía trước.",
                "why_correct": "`I` (S) + `work` (V) + `in Can Tho` (trạng ngữ nơi chốn) là câu Hiện tại đơn chuẩn xác.",
                "grammar_tip": "Chỉ dùng `am/is/are` khi sau nó là: Danh từ (`a student`), Tính từ (`happy`), Nơi chốn (`at home`), hoặc `V-ing` (đang làm).",
            },
            {
                "order_index": 2,
                "exercise_type": "SENTENCE_ORDER",
                "prompt_text": "Ghép các mảnh từ sau theo đúng trật tự `S + V + O`: 'Tôi uống cà phê mỗi sáng'",
                "audio_text": "",
                "options": ["morning", "drink", "I", "every", "coffee"],
                "expected_answers": ["I drink coffee every morning", "I drink coffee every morning."],
                "hint_text": "S (`I`) → V (`drink`) → O (`coffee`) → Thời gian (`every morning`).",
                "why_correct": "Giữ chắc trục `I drink coffee` rồi gắn cụm thời gian `every morning` ở cuối câu.",
                "grammar_tip": "Khi bí khi nói, cứ ráp đúng 3 mảnh: Ai (`I`) – Làm gì (`drink`) – Cái gì (`coffee`).",
            },
            {
                "order_index": 3,
                "exercise_type": "LISTEN_PICK",
                "prompt_text": "Luyện nghe phân biệt âm cuối: chọn đúng từ câu mẫu đang nói tới:",
                "audio_text": "Please turn right at the corner.",
                "options": ["turn right (rẽ phải)", "eat rice (ăn cơm)", "ride a bike (đạp xe)", "write a note (viết ghi chú)"],
                "expected_answers": ["turn right (rẽ phải)"],
                "hint_text": "Nghe cụm động từ `turn ...` kèm âm bật `/t/` ở cuối.",
                "why_correct": "Âm thanh đọc rõ `Please turn right` (Vui lòng rẽ phải) kết thúc bằng âm `/t/`.",
                "grammar_tip": "Bật rõ âm cuối `/t/` trong `right` giúp người nghe không nhầm thành `rice` (/s/).",
            },
        ],
    },
    # =========================================================================
    # GIAO TIẾP CẤP 1 (BASIC — A1): Sinh tồn đời sống
    # =========================================================================
    {
        "track_slug": "communication",
        "slug": "en-comm-01-basic-daily-life",
        "level_code": "BASIC",
        "grade_number": None,
        "cert_code": None,
        "cefr_level": "A1",
        "order_index": 2,
        "title": "Cấp 1 (Sơ cấp): Giao tiếp Đời sống — Gọi món, Hỏi giá & Hỏi đường",
        "duration_min": 20,
        "summary": "Nắm bộ mẫu câu lịch sự I'd like..., How much is...?, Excuse me, how can I get to...? dùng ngay ngoài đời thực.",
        "vocab": [
            {"word": "I'd like", "pos": "phr", "ipa": "/aɪd laɪk/", "meaning": "tôi muốn gọi / tôi muốn (lịch sự)", "example_en": "I'd like an iced milk coffee, please.", "example_vi": "Cho tôi một ly cà phê sữa đá nhé."},
            {"word": "receipt", "pos": "n", "ipa": "/rɪˈsiːt/", "meaning": "hóa đơn (chữ p câm!)", "example_en": "Could I have the receipt, please?", "example_vi": "Cho tôi xin hóa đơn được không?"},
            {"word": "straight", "pos": "adv", "ipa": "/streɪt/", "meaning": "thẳng", "example_en": "Go straight for two hundred meters.", "example_vi": "Đi thẳng khoảng 200 mét."},
            {"word": "how much", "pos": "phr", "ipa": "/haʊ mʌtʃ/", "meaning": "giá bao nhiêu", "example_en": "How much is this T-shirt?", "example_vi": "Chiếc áo thun này giá bao nhiêu?"},
        ],
        "grammar_md": (
            "### 3 Mẫu câu giao tiếp lịch sự dùng hằng ngày\n"
            "1. **Gọi món / Mua hàng:** Dùng **`I'd like + [món]`** hoặc **`Can I have..., please?`** (lịch sự hơn hẳn `I want...`).\n"
            "2. **Hỏi giá tiền:** **`How much is this + [1 vật]?`** / **`How much are these + [nhiều vật]?`**.\n"
            "3. **Hỏi đường:** Mở đầu bằng **`Excuse me, where is the nearest...?`**."
        ),
        "formula": [
            {"label": "Mở lời lịch sự", "value": "Excuse me / Could I", "tone": "primary"},
            {"label": "Yêu cầu cốt lõi", "value": "I'd like a coffee / How much is this", "tone": "accent"},
            {"label": "Chốt lịch sự", "value": "please? / Thank you!", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Khách", "en": "Hi! I'd like one iced tea with less sugar, please.", "vi": "Chào bạn! Cho mình một trà đá ít đường nhé."},
            {"speaker": "Nhân viên", "en": "Sure! Would you like anything else?", "vi": "Vâng! Bạn có muốn gọi thêm gì không?"},
            {"speaker": "Khách", "en": "No, thanks. How much is it?", "vi": "Không, cảm ơn. Tổng hết bao nhiêu vậy?"},
            {"speaker": "Nhân viên", "en": "It is twenty-five thousand dong.", "vi": "Hai mươi lăm nghìn đồng ạ."},
        ],
        "common_mistakes": [
            {"wrong": "Give me a coffee.", "right": "I'd like a coffee, please.", "reason": "`Give me...` nghe rất cộc lốc như ra lệnh; người bản xứ luôn dùng `I'd like...` hoặc `Can I have..., please?`."},
            {"wrong": "How much are this book?", "right": "How much is this book?", "reason": "`this book` là 1 quyển (số ít) nên dùng `is`, không dùng `are`."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Cách gọi một ly nước cam **lịch sự và tự nhiên nhất** tại quán cà phê là:",
                "audio_text": "",
                "options": [
                    "Give me orange juice.",
                    "I'd like an orange juice, please.",
                    "Orange juice for me now.",
                    "I am want orange juice.",
                ],
                "expected_answers": ["I'd like an orange juice, please."],
                "hint_text": "Dùng cấu trúc rút gọn lịch sự `I'd like...` kết hợp `please`.",
                "why_correct": "`I'd like` (`I would like`) + danh từ + `please` là chuẩn mực lịch sự quốc tế khi gọi đồ ăn/thức uống.",
                "grammar_tip": "Thêm `please` ở cuối câu lập tức khiến câu Tiếng Anh thân thiện hơn rất nhiều.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Điền 2 từ để hỏi giá tiền: `___ ___ is this backpack? — It is 300,000 dong.`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["How much"],
                "hint_text": "Cụm từ hỏi giá cả hoặc lượng không đếm được: `How ...`.",
                "why_correct": "`How much is + danh từ số ít?` là mẫu chuẩn hỏi giá một món đồ.",
                "grammar_tip": "Đừng nhầm `How many` (hỏi số lượng đếm được: bao nhiêu cái) với `How much` (hỏi giá tiền).",
            },
            {
                "order_index": 3,
                "exercise_type": "LISTEN_PICK",
                "prompt_text": "Nghe chỉ đường và chọn đúng hướng đi tới hiệu sách:",
                "audio_text": "Go straight for two blocks, then turn left. The bookstore is next to the bank.",
                "options": [
                    "Đi thẳng 2 dãy nhà rồi rẽ trái, cạnh ngân hàng",
                    "Rẽ phải ngay lập tức, đối diện bưu điện",
                    "Đi thẳng 5 dãy nhà rồi quay đầu lại",
                    "Đi bộ 10 phút sang bên kia cầu",
                ],
                "expected_answers": ["Đi thẳng 2 dãy nhà rồi rẽ trái, cạnh ngân hàng"],
                "hint_text": "Bắt 3 từ khóa: `go straight`, `turn left`, `next to the bank`.",
                "why_correct": "Câu chỉ đường nêu chính xác: đi thẳng 2 dãy (`two blocks`), rẽ trái (`turn left`), cạnh ngân hàng (`next to the bank`).",
                "grammar_tip": "Học theo cụm 3 chỉ dẫn sống còn: `go straight` (đi thẳng), `turn left/right` (rẽ trái/phải), `next to` (bên cạnh).",
            },
        ],
    },
    # =========================================================================
    # GIAO TIẾP CẤP 2 (CONVERSATIONAL — A2): Giao tiếp Ổn áp Lớp học & Công sở
    # =========================================================================
    {
        "track_slug": "communication",
        "slug": "en-comm-02-conversational-work-study",
        "level_code": "CONVERSATIONAL",
        "grade_number": None,
        "cert_code": None,
        "cefr_level": "A2",
        "order_index": 3,
        "title": "Cấp 2 (Giao tiếp Ổn áp): Hẹn lịch, Trình bày vấn đề & Hỏi lại lịch sự",
        "duration_min": 22,
        "summary": "Xử lý trôi chảy tình huống học nhóm/công sở: đặt lịch hẹn, nhờ nhắc lại khi chưa nghe rõ và đưa đề xuất.",
        "vocab": [
            {"word": "reschedule", "pos": "v", "ipa": "/ˌriːˈskedʒuːl/", "meaning": "đổi lịch hẹn", "example_en": "Could we reschedule our meeting to Thursday?", "example_vi": "Chúng ta đổi lịch họp sang Thứ Năm được không?"},
            {"word": "clarify", "pos": "v", "ipa": "/ˈklærəfaɪ/", "meaning": "làm rõ lại ý", "example_en": "Could you clarify the deadline, please?", "example_vi": "Bạn có thể làm rõ lại hạn nộp giúp mình không?"},
            {"word": "available", "pos": "adj", "ipa": "/əˈveɪləbl/", "meaning": "rảnh, có mặt được", "example_en": "Are you available at 3 PM tomorrow?", "example_vi": "Ngày mai lúc 3 giờ chiều bạn có rảnh không?"},
            {"word": "apologize", "pos": "v", "ipa": "/əˈpɑːlədʒaɪz/", "meaning": "xin lỗi trang trọng", "example_en": "I apologize for the delay.", "example_vi": "Tôi xin lỗi vì sự chậm trễ này."},
        ],
        "grammar_md": (
            "### 1. Bộ câu nhờ vả & đề xuất đạt chuẩn giao tiếp tự nhiên\n"
            "- **Nhờ giúp lịch sự:** `Could you + V0...?` / `Would you mind + V-ing...?`.\n"
            "- **Khi nghe chưa kịp (đừng chỉ nói 'What?'):** Dùng **`Sorry, could you say that again more slowly?`**.\n"
            "- **Đưa gợi ý hợp tác:** `How about + V-ing?` / `Why don't we + V0?`."
        ),
        "formula": [
            {"label": "Đề nghị lịch sự", "value": "Could you / Would you mind", "tone": "primary"},
            {"label": "Động từ tương ứng", "value": "Could you + V0  |  Would you mind + V-ing", "tone": "accent"},
            {"label": "Nội dung", "value": "sending me the slides?", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Nam", "en": "Hi Sarah, are you available at 2 PM to review our STEM slides?", "vi": "Chào Sarah, lúc 2 giờ chiều bạn có rảnh xem lại slide STEM không?"},
            {"speaker": "Sarah", "en": "I'm sorry, I have a lab class then. How about meeting at 4 PM instead?", "vi": "Xin lỗi nhé, lúc đó mình có tiết thực hành. Hay là gặp lúc 4 giờ chiều nhé?"},
            {"speaker": "Nam", "en": "4 PM works for me! Would you mind sharing the draft file first?", "vi": "4 giờ chiều mình rảnh! Bạn có phiền gửi trước tệp nháp không?"},
            {"speaker": "Sarah", "en": "Not at all! I'll send it right away.", "vi": "Không phiền chút nào! Mình gửi ngay đây."},
        ],
        "common_mistakes": [
            {"wrong": "Would you mind to open the window?", "right": "Would you mind opening the window?", "reason": "Sau `Would you mind` luôn dùng **`V-ing`**, không dùng `to V`."},
            {"wrong": "How about meet at 4 PM?", "right": "How about meeting at 4 PM?", "reason": "`about` là giới từ nên động từ đứng sau bắt buộc thêm `-ing`."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Chọn đáp án đúng ngữ pháp cho lời nhờ vả lịch sự: `Would you mind ___ me the link?`",
                "audio_text": "",
                "options": ["send", "to send", "sending", "sent"],
                "expected_answers": ["sending"],
                "hint_text": "Ghi nhớ cấu trúc cố định `Would you mind + ...`.",
                "why_correct": "Động từ `mind` luôn đi kèm `V-ing` → `Would you mind sending...`.",
                "grammar_tip": "Nếu đồng ý giúp khi người khác hỏi `Would you mind...?`, hãy trả lời `Not at all!` (Không phiền chút nào!).",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Điền dạng đúng của động từ `check` sau `How about`: `How about ___ the code together?`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["checking"],
                "hint_text": "Sau mọi giới từ (`about`, `in`, `for`, `of`), động từ thêm đuôi gì?",
                "why_correct": "`How about + V-ing` dùng để đề xuất ý tưởng nhẹ nhàng → `checking`.",
                "grammar_tip": "So sánh 2 mẫu gợi ý: `How about + V-ing?` nhưng `Why don't we + V0?`.",
            },
            {
                "order_index": 3,
                "exercise_type": "SENTENCE_ORDER",
                "prompt_text": "Sắp xếp thành câu đổi lịch họp lịch sự:",
                "audio_text": "",
                "options": ["to", "meeting", "reschedule", "Could", "our", "Friday?", "we"],
                "expected_answers": ["Could we reschedule our meeting to Friday?", "Could we reschedule our meeting to Friday"],
                "hint_text": "Câu hỏi lịch sự bắt đầu bằng `Could we + V0...`.",
                "why_correct": "`Could we` + `reschedule` + `our meeting` + `to Friday?` chuẩn ngữ pháp giao tiếp chuyên nghiệp.",
                "grammar_tip": "`reschedule [event] to [new time]` = dời lịch sang khung giờ mới.",
            },
        ],
    },
    # =========================================================================
    # GIAO TIẾP CẤP 3 (CONFIDENT — B1): Trình bày Quan điểm & Phỏng vấn STEM
    # =========================================================================
    {
        "track_slug": "communication",
        "slug": "en-comm-03-confident-opinion-stem",
        "level_code": "CONFIDENT",
        "grade_number": None,
        "cert_code": None,
        "cefr_level": "B1",
        "order_index": 4,
        "title": "Cấp 3 (Tự tin & Học thuật): Trình bày Quan điểm, Phỏng vấn & Thuật ngữ STEM",
        "duration_min": 25,
        "summary": "Nói có cấu trúc P-R-E (Point – Reason – Example) khi thuyết trình, phỏng vấn và thảo luận công nghệ.",
        "vocab": [
            {"word": "from my perspective", "pos": "phr", "ipa": "/frʌm maɪ pərˈspektɪv/", "meaning": "theo góc nhìn của tôi", "example_en": "From my perspective, coding builds logical thinking.", "example_vi": "Theo góc nhìn của tôi, lập trình rèn tư duy logic."},
            {"word": "furthermore", "pos": "adv", "ipa": "/ˌfɜːrðərˈmɔːr/", "meaning": "hơn nữa, thêm vào đó", "example_en": "Furthermore, virtual labs reduce equipment costs.", "example_vi": "Hơn nữa, phòng Lab ảo giúp giảm chi phí thiết bị."},
            {"word": "drawback", "pos": "n", "ipa": "/ˈdrɔːbæk/", "meaning": "hạn chế, nhược điểm", "example_en": "One drawback is relying too much on AI tools.", "example_vi": "Một hạn chế là phụ thuộc quá mức vào công cụ AI."},
            {"word": "collaborate", "pos": "v", "ipa": "/kəˈlæbəreɪt/", "meaning": "hợp tác, phối hợp", "example_en": "Engineers collaborate across different time zones.", "example_vi": "Các kỹ sư hợp tác xuyên nhiều múi giờ khác nhau."},
        ],
        "grammar_md": (
            "### Khung trả lời tự tin 3 bước `P – R – E` (không bao giờ bị 'bí từ')\n"
            "1. **Point (Nêu quan điểm):** `From my perspective, ...` / `I strongly believe that...`\n"
            "2. **Reason (Giải thích lý do):** `The main reason is that...` / `This is largely because...`\n"
            "3. **Example (Ví dụ thực tế):** `For instance, in our school project...`.\n\n"
            "### Từ nối tương phản chuẩn học thuật: `Although` vs `Despite`\n"
            "- **`Although + Mệnh đề (S + V)`** (`Although AI is powerful, ...`).\n"
            "- **`Despite + Danh từ / V-ing`** (`Despite its high speed, ...`)."
        ),
        "formula": [
            {"label": "Point", "value": "From my perspective, ...", "tone": "primary"},
            {"label": "Reason", "value": "primarily because ...", "tone": "accent"},
            {"label": "Example", "value": "For instance, ...", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Người phỏng vấn", "en": "Why did you choose to build a STEM learning platform?", "vi": "Vì sao bạn chọn xây dựng nền tảng học tập STEM?"},
            {"speaker": "Ứng viên", "en": "From my perspective, students remember concepts much better through interactive experiments.", "vi": "Theo góc nhìn của tôi, học sinh nhớ khái niệm lâu hơn nhiều khi tự làm thí nghiệm tương tác."},
            {"speaker": "Ứng viên", "en": "For instance, simulating projectile motion helps them see how launch angle changes range immediately.", "vi": "Chẳng hạn, mô phỏng ném xiên giúp các bạn thấy ngay góc bắn làm đổi tầm xa như thế nào."},
        ],
        "common_mistakes": [
            {"wrong": "Despite it was difficult, we finished the project.", "right": "Although it was difficult, we finished the project.", "reason": "Sau `Despite` chỉ đi với cụm danh từ/V-ing (`Despite the difficulty`), còn trước mệnh đề `S + V` phải dùng `Although`."},
            {"wrong": "In my opinion, I think coding is useful.", "right": "In my opinion, coding is useful.", "reason": "Lặp nghĩa: đã dùng `In my opinion` thì bỏ `I think`."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Chọn từ nối đúng ngữ pháp: `___ the tight deadline, our team delivered a reliable prototype.`",
                "audio_text": "",
                "options": ["Although", "Despite", "Because", "However"],
                "expected_answers": ["Despite"],
                "hint_text": "`the tight deadline` là một **cụm danh từ** (không có động từ chia thì) mang ý nhượng bộ.",
                "why_correct": "`Despite + Cụm danh từ` diễn tả sự tương phản ('Mặc dù hạn nộp gấp...').",
                "grammar_tip": "Kiểm tra sau chỗ trống có động từ chia thì hay không: Có `S + V` → `Although`; Chỉ có Cụm danh từ/V-ing → `Despite / In spite of`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Điền từ nối mang nghĩa 'Ví dụ là' (2 từ): `___ ___, virtual labs let students test circuits safely.`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["For example", "For instance"],
                "hint_text": "Hai cụm thông dụng nhất gồm 2 từ bắt đầu bằng `For ...`.",
                "why_correct": "`For example` hoặc `For instance` là từ nối mở đầu bước Example trong khung trả lời P-R-E.",
                "grammar_tip": "Luôn đặt dấu phẩy `,` ngay sau `For example,` / `For instance,` khi đứng đầu câu.",
            },
            {
                "order_index": 3,
                "exercise_type": "LISTEN_PICK",
                "prompt_text": "Nghe phần trả lời phỏng vấn và chọn đúng nhược điểm được người nói đề cập:",
                "audio_text": "Although AI tools speed up research, one major drawback is that learners might stop thinking critically.",
                "options": [
                    "Người học có nguy cơ ngừng tư duy phản biện nếu ỷ lại vào AI",
                    "Công cụ AI chạy quá chậm khi tìm kiếm tài liệu",
                    "AI không hỗ trợ được các môn khoa học tự nhiên",
                    "Chi phí mua sách giấy ngày càng tăng cao",
                ],
                "expected_answers": ["Người học có nguy cơ ngừng tư duy phản biện nếu ỷ lại vào AI"],
                "hint_text": "Chú ý cụm `one major drawback is...` (một nhược điểm lớn là...).",
                "why_correct": "Người nói nêu rõ `learners might stop thinking critically` (người học có thể ngừng tư duy phản biện).",
                "grammar_tip": "Trong bài nói B1–B2, nghe chữ `drawback / limitation` để định vị ngay ý nêu mặt trái.",
            },
        ],
    },
    # =========================================================================
    # CHỨNG CHỈ 1: IELTS (B2 — Reading Paraphrasing & Writing Task 2)
    # =========================================================================
    {
        "track_slug": "certificate",
        "slug": "en-cert-ielts-paraphrase-writing",
        "level_code": "IELTS_60",
        "grade_number": None,
        "cert_code": "IELTS",
        "cefr_level": "B2",
        "order_index": 1,
        "title": "IELTS (Target 5.5–6.5+): Chiến thuật Paraphrasing Reading & Khung Writing Task 2",
        "duration_min": 25,
        "summary": "Nhận diện đồng nghĩa (Paraphrasing) giải quyết True/False/Not Given và viết Mở bài–Thân bài chuẩn band 6.5.",
        "vocab": [
            {"word": "substantial", "pos": "adj", "ipa": "/səbˈstænʃl/", "meaning": "đáng kể (= significant)", "example_en": "Renewable power saw a substantial rise in 2025.", "example_vi": "Điện tái tạo chứng kiến mức tăng đáng kể năm 2025."},
            {"word": "mitigate", "pos": "v", "ipa": "/ˈmɪtɪɡeɪt/", "meaning": "giảm thiểu tác hại", "example_en": "Urban trees help mitigate extreme heat.", "example_vi": "Cây xanh đô thị giúp giảm thiểu nắng nóng cực đoan."},
            {"word": "play a pivotal role", "pos": "phr", "ipa": "/pleɪ ə ˈpɪvətl roʊl/", "meaning": "đóng vai trò then chốt", "example_en": "Teachers play a pivotal role in guiding inquiry.", "example_vi": "Giáo viên đóng vai trò then chốt trong định hướng khám phá."},
            {"word": "not given", "pos": "phr", "ipa": "/nɑːt ˈɡɪvn/", "meaning": "không được đề cập (IELTS Reading)", "example_en": "Choose NOT GIVEN when the passage omits the comparison.", "example_vi": "Chọn NOT GIVEN khi bài đọc hoàn toàn không nhắc tới phép so sánh đó."},
        ],
        "grammar_md": (
            "### 1. Bản chất của IELTS Reading là Paraphrasing (Diễn đạt lại)\n"
            "Câu hỏi hiếm khi lặp lại y nguyên từ trong bài đọc. Ví dụ: Bài đọc viết *\"drop sharply\"* → Câu hỏi viết *\"decline dramatically\"*.\n\n"
            "### 2. Phân biệt `FALSE` vs `NOT GIVEN` không bị mất điểm oan\n"
            "- **`FALSE`:** Bài đọc nêu thông tin **trái ngược trực tiếp** với câu hỏi.\n"
            "- **`NOT GIVEN`:** Bài đọc **không đề cập** tới chi tiết hoặc phép so sánh câu hỏi đưa ra (tuyệt đối không tự suy diễn ngoài văn bản!)."
        ),
        "formula": [
            {"label": "Paraphrase Topic", "value": "It is argued that + [đổi từ đồng nghĩa]", "tone": "primary"},
            {"label": "Thesis Statement", "value": "I firmly believe that...", "tone": "accent"},
            {"label": "Topic Sentence", "value": "A primary benefit is that...", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Đoạn đọc IELTS", "en": "Since 2020, urban cycling lanes have expanded substantially, yet overall traffic congestion has only declined slightly.", "vi": "Từ năm 2020, làn xe đạp đô thị đã mở rộng đáng kể, nhưng ùn tắc giao thông nói chung mới chỉ giảm nhẹ."},
            {"speaker": "Phân tích Band 6.5", "en": "Notice how 'expanded substantially' paraphrases 'grown significantly', and 'declined slightly' contradicts 'solved completely'.", "vi": "Chú ý 'expanded substantially' đồng nghĩa với 'grown significantly', còn 'declined slightly' mâu thuẫn với 'đã giải quyết hoàn toàn'."}
        ],
        "common_mistakes": [
            {"wrong": "Chép nguyên văn câu đề bài vào Mở bài Writing Task 2.", "right": "Diễn đạt lại (Paraphrase) bằng từ đồng nghĩa hoặc đổi cấu trúc Chủ động ↔ Bị động.", "reason": "Giám khảo IELTS trừ điểm tiêu chí Lexical Resource nếu sao chép nguyên đề bài."},
            {"wrong": "Đoán TRUE/FALSE bằng kiến thức đời sống thay vì dẫn chứng trong đoạn văn.", "right": "Chỉ đối chiếu đúng thông tin có mặt trong bài đọc.", "reason": "IELTS Reading kiểm tra kỹ năng đọc hiểu văn bản, không kiểm tra kiến thức nền."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Đọc câu trích: *\"Urban cycling lanes expanded substantially, yet congestion only declined slightly.\"* Nhận định: **\"Traffic congestion was completely eliminated after 2020.\"** là:",
                "audio_text": "",
                "options": ["TRUE", "FALSE", "NOT GIVEN", "Cả TRUE và NOT GIVEN"],
                "expected_answers": ["FALSE"],
                "hint_text": "So sánh cụm `only declined slightly` (chỉ giảm nhẹ) với `completely eliminated` (bị xóa bỏ hoàn toàn).",
                "why_correct": "Hai cụm mang nghĩa trái ngược trực tiếp (giảm nhẹ ≠ xóa bỏ hoàn toàn), nên đáp án chắc chắn là **FALSE**.",
                "grammar_tip": "Cẩn thận các từ tuyệt đối trong câu hỏi IELTS (`completely`, `always`, `only`, `all`) — chúng thường là dấu hiệu của câu FALSE.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Hoàn thiện cụm collocation học thuật chuẩn Band 6.5+: `Education plays a ___ role in economic growth.` (dùng tính từ `pivotal` hoặc `vital` hoặc `crucial`)",
                "audio_text": "",
                "options": [],
                "expected_answers": ["pivotal", "vital", "crucial", "key"],
                "hint_text": "Cụm cố định trong bài học: `play a p... role` (đóng vai trò then chốt).",
                "why_correct": "`play a pivotal / vital / crucial / key role in...` giúp câu viết trang trọng và nâng điểm Lexical Resource thay cho `very important`.",
                "grammar_tip": "Học từ vựng IELTS theo cụm (Collocations), không học từ đơn rời rạc.",
            },
            {
                "order_index": 3,
                "exercise_type": "MCQ",
                "prompt_text": "Cụm nào **paraphrase sát nghĩa nhất** cho *\"reduce the harmful effects of climate change\"*?",
                "audio_text": "",
                "options": [
                    "mitigate the adverse impacts of climate change",
                    "increase the global temperature rapidly",
                    "ignore the environmental regulations",
                    "measure the daily weather forecast",
                ],
                "expected_answers": ["mitigate the adverse impacts of climate change"],
                "hint_text": "`mitigate` = giảm thiểu, `adverse impacts` = các tác động có hại.",
                "why_correct": "Cặp đồng nghĩa học thuật chuẩn IELTS: `reduce` = `mitigate`, `harmful effects` = `adverse impacts`.",
                "grammar_tip": "Lập sổ tay cặp đồng nghĩa IELTS: `big → substantial`, `reduce → mitigate`, `problem → issue/drawback`.",
            },
        ],
    },
    # =========================================================================
    # CHỨNG CHỈ 2: TOEIC (B1–B2 — Part 5 Từ loại & Part 7 Email Công sở)
    # =========================================================================
    {
        "track_slug": "certificate",
        "slug": "en-cert-toeic-part5-part7",
        "level_code": "TOEIC_600",
        "grade_number": None,
        "cert_code": "TOEIC",
        "cefr_level": "B1+",
        "order_index": 2,
        "title": "TOEIC (Target 600–750+): Bẫy Từ loại Part 5 & Đọc nhanh Email Part 7",
        "duration_min": 25,
        "summary": "Giải nhanh Part 5 trong 15 giây bằng nhận diện hậu tố Danh–Động–Tính–Trạng và quét thông tin Email công sở.",
        "vocab": [
            {"word": "submission", "pos": "n", "ipa": "/səbˈmɪʃn/", "meaning": "việc nộp hồ sơ/báo cáo", "example_en": "The deadline for proposal submission is Friday.", "example_vi": "Hạn nộp đề xuất là Thứ Sáu."},
            {"word": "promptly", "pos": "adv", "ipa": "/ˈprɑːmptli/", "meaning": "nhanh chóng, đúng giờ", "example_en": "Customer inquiries are answered promptly.", "example_vi": "Thắc mắc của khách hàng được trả lời nhanh chóng."},
            {"word": "mandatory", "pos": "adj", "ipa": "/ˈmændətɔːri/", "meaning": "bắt buộc", "example_en": "Safety training is mandatory for all staff.", "example_vi": "Đào tạo an toàn là bắt buộc với mọi nhân viên."},
            {"word": "notify", "pos": "v", "ipa": "/ˈnoʊtɪfaɪ/", "meaning": "thông báo chính thức", "example_en": "Please notify HR of any schedule changes.", "example_vi": "Vui lòng thông báo phòng nhân sự nếu có đổi lịch."},
        ],
        "grammar_md": (
            "### Mẹo 'nhìn trước – ngó sau' giải TOEIC Part 5 trong 15 giây\n"
            "- **Sau mạo từ `a/an/the` hoặc tính từ sở hữu (`our/their`) + trước giới từ (`of/for`):** Chọn **Danh từ** (đuôi `-tion, -ment, -ity, -ness`).\n"
            "- **Đứng trước Danh từ để bổ nghĩa:** Chọn **Tính từ** (đuôi `-ive, -al, -ous, -able, -ory`).\n"
            "- **Bổ nghĩa cho Động từ thường hoặc Tính từ:** Chọn **Trạng từ** (đuôi `-ly`)."
        ),
        "formula": [
            {"label": "Cần Danh từ (N)", "value": "the + [N] + of", "tone": "primary"},
            {"label": "Cần Tính từ (Adj)", "value": "a + [Adj] + Noun", "tone": "accent"},
            {"label": "Cần Trạng từ (Adv)", "value": "Verb + [Adv -ly]", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Email Nội bộ (Part 7)", "en": "Subject: System Maintenance Notice. Dear Staff, the internal portal will be updated this Saturday from 10 PM to midnight. Please save all files before leaving on Friday.", "vi": "Tiêu đề: Thông báo Bảo trì Hệ thống. Thân gửi nhân viên, cổng nội bộ sẽ nâng cấp từ 22h đến 24h Thứ Bảy này. Vui lòng lưu toàn bộ tệp trước khi rời văn phòng Thứ Sáu."},
            {"speaker": "Mẹo quét Part 7", "en": "Always read the Subject line first to find the main purpose, then scan times and action verbs like 'save all files'.", "vi": "Luôn đọc dòng Subject trước để nắm mục đích chính, rồi quét mốc giờ và động từ yêu cầu hành động như 'save all files'."}
        ],
        "common_mistakes": [
            {"wrong": "Dịch từng chữ cả câu dài ở Part 5 làm hết giờ thi.", "right": "Nhìn 4 đáp án trước: nếu cùng 1 gốc từ (Word Family), chỉ cần nhìn 2 từ kề chỗ trống xác định từ loại.", "reason": "TOEIC 200 câu chỉ có 120 phút; tối ưu tốc độ Part 5 giúp dư thời gian cho Part 7."},
            {"wrong": "Nhầm mọi từ đuôi `-ly` đều là trạng từ (vd: `timely`, `friendly`, `costly` là TÍNH TỪ!).", "right": "Ghi nhớ nhóm ngoại lệ `Danh từ + ly = Tính từ` hay ra trong TOEIC (`timely`, `costly`, `monthly`).", "reason": "Đây là câu bẫy phân loại thí sinh đạt 600 vs 750+."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "TOEIC Part 5: `All team members must respond to client emails ___.`",
                "audio_text": "",
                "options": ["prompt", "promptly", "promptness", "prompted"],
                "expected_answers": ["promptly"],
                "hint_text": "Chỗ trống đứng cuối câu bổ nghĩa cho động từ `respond` (phản hồi như thế nào?).",
                "why_correct": "Cần một **Trạng từ** bổ nghĩa cho động từ `respond` → `promptly` (một cách nhanh chóng).",
                "grammar_tip": "Cấu trúc `S + V + O + [Adv]` là dạng câu Part 5 xuất hiện gần như ở mọi đề TOEIC.",
            },
            {
                "order_index": 2,
                "exercise_type": "MCQ",
                "prompt_text": "TOEIC Part 5: `The manager praised the ___ of the engineering report.`",
                "audio_text": "",
                "options": ["accurate", "accurately", "accuracy", "accuracies to"],
                "expected_answers": ["accuracy"],
                "hint_text": "Nhìn trước là `the`, nhìn sau là giới từ `of` → khung `the + [Danh từ] + of`.",
                "why_correct": "`accuracy` (độ chính xác) là danh từ điền vừa khít khung `the + N + of`.",
                "grammar_tip": "Hậu tố `-cy / -tion / -ment / -ity` báo hiệu ngay đó là Danh từ.",
            },
            {
                "order_index": 3,
                "exercise_type": "LISTEN_PICK",
                "prompt_text": "TOEIC Listening: Nghe thông báo ngắn và chọn yêu cầu dành cho nhân viên:",
                "audio_text": "Attention all staff. The server will undergo maintenance on Saturday night, so please back up your work before Friday evening.",
                "options": [
                    "Sao lưu dữ liệu trước tối Thứ Sáu",
                    "Đi làm thêm vào tối Thứ Bảy",
                    "Gửi báo cáo mới vào sáng Chủ nhật",
                    "Đổi mật khẩu máy tính ngay sáng Thứ Hai",
                ],
                "expected_answers": ["Sao lưu dữ liệu trước tối Thứ Sáu"],
                "hint_text": "Nghe câu mệnh lệnh đứng sau từ `please`.",
                "why_correct": "Thông báo yêu cầu rõ `please back up your work before Friday evening` (sao lưu công việc trước tối Thứ Sáu).",
                "grammar_tip": "Trong TOEIC Part 4 (Short Talks), câu yêu cầu hành động luôn đi kèm `please / be sure to / remember to`.",
            },
        ],
    },
    # =========================================================================
    # CHỨNG CHỈ 3: VSTEP B1–B2 (Chuẩn Bộ GD&ĐT VN)
    # =========================================================================
    {
        "track_slug": "certificate",
        "slug": "en-cert-vstep-b1-b2-letter-essay",
        "level_code": "VSTEP_B1_B2",
        "grade_number": None,
        "cert_code": "VSTEP",
        "cefr_level": "B1+",
        "order_index": 3,
        "title": "VSTEP (B1–B2 chuẩn Bộ GD&ĐT): Khung Viết Thư & Bài luận Đạt chuẩn Đầu ra Đại học",
        "duration_min": 25,
        "summary": "Nắm chuẩn cấu trúc VSTEP Writing Task 1 (Thư thân mật vs Trang trọng) và cụm từ liên kết ghi điểm B1–B2.",
        "vocab": [
            {"word": "I am writing to", "pos": "phr", "ipa": "/aɪ æm ˈraɪtɪŋ tuː/", "meaning": "Tôi viết thư này để... (Thư trang trọng)", "example_en": "I am writing to inquire about the scholarship program.", "example_vi": "Tôi viết thư này để hỏi thông tin về chương trình học bổng."},
            {"word": "look forward to", "pos": "phr", "ipa": "/lʊk ˈfɔːrwərd tuː/", "meaning": "mong chờ (+ V-ing)", "example_en": "I look forward to hearing from you soon.", "example_vi": "Tôi mong sớm nhận được phản hồi từ quý vị."},
            {"word": "in addition", "pos": "phr", "ipa": "/ɪn əˈdɪʃn/", "meaning": "ngoài ra, bên cạnh đó", "example_en": "In addition, group projects build teamwork skills.", "example_vi": "Ngoài ra, dự án nhóm rèn kỹ năng làm việc nhóm."},
            {"word": "sincerely", "pos": "adv", "ipa": "/sɪnˈsɪrli/", "meaning": "trân trọng (kết thư trang trọng)", "example_en": "Yours sincerely, Nguyen Huy Hoang.", "example_vi": "Trân trọng, Nguyễn Huy Hoàng."},
        ],
        "grammar_md": (
            "### 1. Phân biệt giọng văn Thư VSTEP Task 1 (1/3 tổng điểm Writing)\n"
            "- **Thư thân mật (gửi bạn bè):** `Dear Lan,` → dùng viết tắt (`I'm, can't`) → kết bằng `Best wishes, / Take care,`.\n"
            "- **Thư trang trọng (gửi trường/công ty):** `Dear Sir or Madam,` / `Dear Mr. Minh,` → **không viết tắt** (`I am, cannot`) → kết bằng `Yours faithfully,` / `Yours sincerely,`.\n\n"
            "### 2. Bẫy ngữ pháp kinh điển trong câu kết thư VSTEP\n"
            "`look forward to` có `to` là **giới từ**, nên theo sau bắt buộc là **`V-ing`** (`hearing`, `receiving`), KHÔNG dùng `hear`!"
        ),
        "formula": [
            {"label": "Mở thư trang trọng", "value": "I am writing to + V0", "tone": "primary"},
            {"label": "Nối ý thân thư", "value": "Firstly, ... In addition, ...", "tone": "accent"},
            {"label": "Kết thư ăn điểm", "value": "I look forward to + V-ing", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Mẫu Mở thư VSTEP", "en": "Dear Sir or Madam, I am writing to request more details about the upcoming STEM summer camp.", "vi": "Kính gửi Quý Ông/Bà, tôi viết thư này để xin thêm chi tiết về trại hè STEM sắp tới."},
            {"speaker": "Mẫu Kết thư VSTEP", "en": "Thank you for your time and assistance. I look forward to hearing from you soon. Yours faithfully,", "vi": "Cảm ơn quý vị đã dành thời gian hỗ trợ. Tôi mong sớm nhận được hồi âm. Trân trọng,"},
        ],
        "common_mistakes": [
            {"wrong": "I look forward to hear from you.", "right": "I look forward to hearing from you.", "reason": "Sau `look forward to` phải dùng **`V-ing`** (`hearing`)."},
            {"wrong": "Dùng 'Hi buddy!' và 'See ya!' trong thư trang trọng gửi hiệu trưởng.", "right": "Dùng `Dear Principal,` và `Yours sincerely,`.", "reason": "VSTEP chấm rất chặt tiêu chí Tone/Register (đúng văn phong trang trọng hay thân mật)."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Chọn câu kết thư trang trọng **đúng ngữ pháp** chuẩn VSTEP B1–B2:",
                "audio_text": "",
                "options": [
                    "I look forward to hear from you soon.",
                    "I look forward to hearing from you soon.",
                    "I looking forward to hear from you.",
                    "I look forward hear from you soon.",
                ],
                "expected_answers": ["I look forward to hearing from you soon."],
                "hint_text": "`to` trong `look forward to` là giới từ nên động từ đứng sau thêm `-ing`.",
                "why_correct": "`look forward to + V-ing` (`hearing`) là mẫu câu chuẩn xác giúp ăn trọn điểm ngữ pháp phần kết thư.",
                "grammar_tip": "Ghi nhớ bộ 3 cụm `to + V-ing` hay thi: `look forward to`, `be used to`, `object to`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Điền 1 từ hoàn thiện câu mở đầu thư trang trọng: `I am ___ to apply for the teaching assistant position.`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["writing"],
                "hint_text": "Hiện tại tiếp diễn của động từ `write` (bỏ `e` thêm `-ing`).",
                "why_correct": "`I am writing to + V0` là mẫu câu mở thư trang trọng kinh điển trong VSTEP.",
                "grammar_tip": "Chú ý chính tả: `write → writing` (chỉ có 1 chữ `t`, khác với `written` có 2 chữ `t`).",
            },
            {
                "order_index": 3,
                "exercise_type": "SENTENCE_ORDER",
                "prompt_text": "Sắp xếp thành câu mở thư xin thông tin khóa học:",
                "audio_text": "",
                "options": ["to", "writing", "am", "about", "inquire", "I", "the", "course"],
                "expected_answers": ["I am writing to inquire about the course", "I am writing to inquire about the course."],
                "hint_text": "Khung `I am writing to + động từ (inquire) + about + danh từ`.",
                "why_correct": "`inquire about` = hỏi thăm thông tin về (trang trọng hơn `ask about`).",
                "grammar_tip": "Thay `ask about` bằng `inquire about` giúp bài viết VSTEP dễ chạm ngưỡng B2.",
            },
        ],
    },
    # =========================================================================
    # CHỨNG CHỈ 4: CAMBRIDGE (A2–B1 — KET / PET)
    # =========================================================================
    {
        "track_slug": "certificate",
        "slug": "en-cert-cambridge-ket-pet",
        "level_code": "CAMBRIDGE_KET_PET",
        "grade_number": None,
        "cert_code": "CAMBRIDGE",
        "cefr_level": "A2+",
        "order_index": 4,
        "title": "Cambridge (Starters → Flyers → KET/PET): Đọc biển báo, Phản xạ hội thoại & Ghép câu",
        "duration_min": 20,
        "summary": "Luyện 3 dạng bài đặc trưng của kỳ thi Cambridge: hiểu nhanh thông báo ngắn, đáp lời giao tiếp tự nhiên và viết lại câu.",
        "vocab": [
            {"word": "notice", "pos": "n", "ipa": "/ˈnoʊtɪs/", "meaning": "biển thông báo", "example_en": "Read the library notice carefully.", "example_vi": "Đọc kỹ biển thông báo thư viện."},
            {"word": "return", "pos": "v", "ipa": "/rɪˈtɜːrn/", "meaning": "trả lại", "example_en": "Please return borrowed books by Friday.", "example_vi": "Vui lòng trả sách mượn trước Thứ Sáu."},
            {"word": "free of charge", "pos": "phr", "ipa": "/friː əv tʃɑːrdʒ/", "meaning": "hoàn toàn miễn phí", "example_en": "Entry to the science fair is free of charge.", "example_vi": "Vé vào ngày hội khoa học hoàn toàn miễn phí."},
            {"word": "instead of", "pos": "prep", "ipa": "/ɪnˈsted əv/", "meaning": "thay vì", "example_en": "Let's walk instead of taking a bus.", "example_vi": "Chúng mình đi bộ thay vì bắt xe buýt nhé."},
        ],
        "grammar_md": (
            "### Bí quyết làm bài Cambridge KET (A2) & PET (B1) điểm tuyệt đối\n"
            "1. **Phần Đọc Biển báo (Reading Part 1):** Tìm từ khóa đồng nghĩa ngắn gọn:\n"
            "   - `free of charge` = `you don't have to pay`.\n"
            "   - `students only` = `visitors cannot enter`.\n"
            "2. **Phần Viết lại câu tương đương:** Chuyển linh hoạt `too + adj + to V` ↔ `not + adj + enough + to V` và `Why don't we + V0?` ↔ `Let's + V0`."
        ),
        "formula": [
            {"label": "Biển báo gốc", "value": "Free of charge for under 12s", "tone": "primary"},
            {"label": "Nghĩa tương đương", "value": "Children under 12 don't have to pay", "tone": "accent"},
        ],
        "dialogue": [
            {"speaker": "Biển báo bảo tàng", "en": "SCIENCE MUSEUM: Free entry for students with a school ID card. Open 8 AM – 5 PM daily.", "vi": "BẢO TÀNG KHOA HỌC: Miễn phí vé cho học sinh có thẻ học sinh. Mở cửa 8h – 17h hằng ngày."},
            {"speaker": "Giám khảo Speaking", "en": "What do you usually do after school?", "vi": "Em thường làm gì sau giờ học?"},
            {"speaker": "Thí sinh KET/PET", "en": "After school, I usually finish my homework first, and then I practice coding for thirty minutes.", "vi": "Sau giờ học, em thường làm xong bài tập trước, rồi luyện lập trình khoảng 30 phút."},
        ],
        "common_mistakes": [
            {"wrong": "Trả lời giám khảo Cambridge Speaking bằng 1 từ cụt lủn ('Yes.' / 'Football.').", "right": "Luôn mở rộng câu trả lời thêm 1 ý lý do hoặc tần suất (`Yes, I play football twice a week with my friends.`).", "reason": "Thang điểm Cambridge đánh giá khả năng duy trì câu hoàn chỉnh và mở rộng ý."},
            {"wrong": "Nhầm 'You don't have to pay' (miễn phí) với 'You mustn't come' (không được đến).", "right": "Đọc kỹ động từ `pay` (trả tiền) đi với `don't have to`.", "reason": "Cambridge Reading Part 1 rất hay đổi câu biển báo sang mẫu `don't have to`."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Biển báo ghi: **\"SCIENCE FAIR: Entry is free of charge for students with a school ID.\"** Câu nào diễn đạt đúng ý biển báo?",
                "audio_text": "",
                "options": [
                    "Students with a school ID don't have to pay to enter.",
                    "Students must buy tickets two days in advance.",
                    "Only teachers are allowed to visit the science fair.",
                    "The science fair is closed to students this week.",
                ],
                "expected_answers": ["Students with a school ID don't have to pay to enter."],
                "hint_text": "`free of charge` đồng nghĩa với 'không phải trả tiền' (`don't have to pay`).",
                "why_correct": "Cụm `free of charge` tương đương hoàn toàn với `don't have to pay` — dạng paraphrase chuẩn của Cambridge KET/PET Part 1.",
                "grammar_tip": "Gạch chân điều kiện (`with a school ID`) và quyền lợi (`free of charge`) khi đọc biển báo.",
            },
            {
                "order_index": 2,
                "exercise_type": "SENTENCE_ORDER",
                "prompt_text": "Ghép câu đề nghị tương đương chuẩn Cambridge: 'Chúng mình đi bộ thay vì đi xe buýt nhé'",
                "audio_text": "",
                "options": ["instead", "walk", "of", "Let's", "taking", "a", "bus"],
                "expected_answers": ["Let's walk instead of taking a bus", "Let's walk instead of taking a bus."],
                "hint_text": "Sau `Let's` là động từ nguyên mẫu (`walk`), sau `instead of` là `V-ing` (`taking`).",
                "why_correct": "`Let's + V0` kết hợp `instead of + V-ing` tạo câu nói tự nhiên đạt điểm cao trong Speaking & Writing PET.",
                "grammar_tip": "`instead of` kết thúc bằng giới từ `of` nên động từ phía sau luôn chia `V-ing`.",
            },
            {
                "order_index": 3,
                "exercise_type": "LISTEN_PICK",
                "prompt_text": "Cambridge Listening: Nghe đoạn nhắn ngắn và chọn đúng hạn trả sách thư viện:",
                "audio_text": "Hi Tom, this is the school library. Please remember to return your physics book before four o'clock on Thursday.",
                "options": ["Trước 4 giờ chiều Thứ Năm", "Trước 4 giờ chiều Thứ Sáu", "Vào 8 giờ sáng Thứ Hai", "Cuối tháng này"],
                "expected_answers": ["Trước 4 giờ chiều Thứ Năm"],
                "hint_text": "Nghe mốc giờ và tên thứ ở cuối tin nhắn.",
                "why_correct": "Tin nhắn nhắc rõ `before four o'clock on Thursday` (trước 4 giờ chiều Thứ Năm).",
                "grammar_tip": "Trong bài nghe Cambridge, luôn ghi nháp nhanh 2 thông tin: Giờ (`4:00`) + Ngày (`Thursday`).",
            },
        ],
    },
]
