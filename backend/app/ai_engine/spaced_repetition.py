"""
Động cơ Lặp lại Ngắt quãng SM-2 (Spaced Repetition Algorithm) thuần Python.
Tách biệt hoàn toàn khỏi tầng CSDL để dễ kiểm thử đơn vị (unit-test) và bảo trì.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

MIN_EASE_FACTOR = 1.3
MAX_EASE_FACTOR = 3.0
DEFAULT_EASE_FACTOR = 2.5

AGAIN_INTERVAL_DAYS = 1
HARD_INITIAL_INTERVAL_DAYS = 3
GOOD_INITIAL_INTERVAL_DAYS = 6

VALID_QUALITIES = ("AGAIN", "HARD", "GOOD")


@dataclass(frozen=True)
class SM2Result:
    repetitions: int
    interval_days: int
    ease_factor: float
    next_review_at: str
    last_reviewed_at: str


def calculate_sm2(
    quality: str,
    repetitions: int = 0,
    interval_days: int = 0,
    ease_factor: float = DEFAULT_EASE_FACTOR,
    now: Optional[datetime] = None,
) -> SM2Result:
    """
    Tính lịch ôn tập kế tiếp theo biến thể SM-2 sư phạm 3 mức rõ ràng:
    - AGAIN (Quên): đặt lại repetitions = 0, ôn lại sau 1 ngày, giảm hệ số dễ nhớ (ease_factor).
    - HARD (Khó): ôn lại sau 3 ngày (hoặc tăng nhẹ 1.25x chu kỳ cũ), giảm nhẹ ease_factor.
    - GOOD (Nhớ chắc): lần đầu 6 ngày, các lần sau nhân theo ease_factor và tăng nhẹ ease_factor.
    """
    grade = str(quality or "").strip().upper()
    if grade not in VALID_QUALITIES:
        raise ValueError(f"Mức đánh giá trí nhớ không hợp lệ: '{quality}'. Chỉ chấp nhận {VALID_QUALITIES}.")

    reps = max(0, int(repetitions))
    prev_interval = max(0, int(interval_days))
    ef = max(MIN_EASE_FACTOR, float(ease_factor))
    anchor = now or datetime.now(timezone.utc)

    if grade == "AGAIN":
        next_reps = 0
        next_interval = AGAIN_INTERVAL_DAYS
        next_ef = max(MIN_EASE_FACTOR, round(ef - 0.20, 2))
    elif grade == "HARD":
        next_reps = reps + 1
        next_interval = (
            HARD_INITIAL_INTERVAL_DAYS
            if prev_interval < HARD_INITIAL_INTERVAL_DAYS
            else max(HARD_INITIAL_INTERVAL_DAYS, int(round(prev_interval * 1.25)))
        )
        next_ef = max(MIN_EASE_FACTOR, round(ef - 0.14, 2))
    else:
        # Nhớ chắc (GOOD): lần nhớ đầu lên 6 ngày giữ nguyên ef=2.5, các chu kỳ tiếp theo nhân ef
        next_reps = reps + 1
        if reps == 0 or prev_interval == 0:
            next_interval = GOOD_INITIAL_INTERVAL_DAYS
            next_ef = round(ef, 2)
        else:
            next_interval = max(prev_interval + 1, int(round(prev_interval * ef)))
            next_ef = min(MAX_EASE_FACTOR, round(ef + 0.10, 2))

    next_due = anchor + timedelta(days=next_interval)
    return SM2Result(
        repetitions=next_reps,
        interval_days=next_interval,
        ease_factor=next_ef,
        next_review_at=next_due.strftime("%Y-%m-%d %H:%M:%S"),
        last_reviewed_at=anchor.strftime("%Y-%m-%d %H:%M:%S"),
    )
