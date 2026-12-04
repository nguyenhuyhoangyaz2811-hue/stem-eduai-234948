"""
Middleware hệ thống cấp sản phẩm cho STEM-EduAI V3.0:
- Gắn X-Request-ID (truy vết yêu cầu) và X-Process-Time-Ms (đo thời gian phản hồi).
- Gắn đủ 5 HTTP Security Headers phòng thủ chiều sâu (G4.2).
- Giới hạn tần suất đăng nhập in-memory (Sliding Window) chống brute-force mật khẩu,
  tự động bỏ qua khi TESTING=1 hoặc chạy dưới pytest (có cờ ép bật phục vụ unit-test riêng).
- Bắt ngoại lệ không mong muốn toàn cục trả JSON sạch, không lộ Python stack trace.
"""

from __future__ import annotations

import logging
import os
import re
import time
import uuid
from collections import defaultdict, deque
from typing import Deque, Dict

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

_SAFE_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9_-]{4,64}$")
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "X-XSS-Protection": "1; mode=block",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
}


class SlidingWindowRateLimiter:
    """Bộ giới hạn tần suất theo cửa sổ trượt gọn nhẹ lưu trong bộ nhớ tiến trình."""

    def __init__(self, max_requests: int = 15, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)
        # Cờ cho phép kiểm thử riêng rate limiter ngay cả khi đang chạy pytest
        self.force_enabled: bool = False

    def is_active(self) -> bool:
        if self.force_enabled:
            return True
        if os.getenv("TESTING") == "1" or "PYTEST_CURRENT_TEST" in os.environ:
            return False
        return True

    def reset(self) -> None:
        self._hits.clear()

    def allow(self, key: str) -> tuple[bool, int]:
        now = time.monotonic()
        bucket = self._hits[key]
        cutoff = now - self.window_seconds
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            retry_after = max(1, int(self.window_seconds - (now - bucket[0])))
            return False, retry_after
        bucket.append(now)
        return True, 0


login_rate_limiter = SlidingWindowRateLimiter(
    max_requests=int(os.getenv("LOGIN_RATE_LIMIT_MAX", "15")),
    window_seconds=int(os.getenv("LOGIN_RATE_LIMIT_WINDOW_SEC", "60")),
)


def _resolve_request_id(request: Request) -> str:
    incoming = (request.headers.get("X-Request-ID") or "").strip()
    if incoming and _SAFE_REQUEST_ID_RE.match(incoming):
        return incoming
    return uuid.uuid4().hex[:12]


def _apply_common_headers(response, request_id: str, elapsed_ms: float) -> None:
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
    for header_name, header_value in SECURITY_HEADERS.items():
        response.headers[header_name] = header_value


def register_system_middlewares(app: FastAPI) -> None:
    """Đăng ký lớp middleware truy vết, giới hạn đăng nhập, bảo mật header và bắt lỗi toàn cục."""

    @app.middleware("http")
    async def observability_security_middleware(request: Request, call_next):
        start = time.perf_counter()
        request_id = _resolve_request_id(request)
        request.state.request_id = request_id

        # Chống brute-force mật khẩu trên endpoint đăng nhập
        if (
            request.method == "POST"
            and request.url.path == "/api/auth/login"
            and login_rate_limiter.is_active()
        ):
            client_ip = request.client.host if request.client else "unknown"
            allowed, retry_after = login_rate_limiter.allow(client_ip)
            if not allowed:
                elapsed_ms = (time.perf_counter() - start) * 1000.0
                res = JSONResponse(
                    status_code=429,
                    content={
                        "detail": f"Bạn đã thử đăng nhập quá nhiều lần. Vui lòng chờ {retry_after} giây.",
                        "request_id": request_id,
                    },
                )
                res.headers["Retry-After"] = str(retry_after)
                _apply_common_headers(res, request_id, elapsed_ms)
                return res

        try:
            response = await call_next(request)
        except Exception:
            logger.exception("Unhandled exception [request_id=%s path=%s]", request_id, request.url.path)
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            res = JSONResponse(
                status_code=500,
                content={
                    "detail": "Hệ thống gặp sự cố xử lý tạm thời. Vui lòng thử lại sau.",
                    "request_id": request_id,
                },
            )
            _apply_common_headers(res, request_id, elapsed_ms)
            return res

        elapsed_ms = (time.perf_counter() - start) * 1000.0
        _apply_common_headers(response, request_id, elapsed_ms)
        return response
