import React from 'react';
import { Home, RefreshCw } from 'lucide-react';
import StemMascot from './StemMascot';

/**
 * Lớp bảo vệ lỗi toàn cục (ErrorBoundary V8.0-C):
 * Bọc khu vực ứng dụng trong App.jsx để không bao giờ rơi vào màn hình trắng xóa.
 * Hiển thị thẻ phục hồi Tactile Playful Craft cùng Gấu trúc Pando (mood="encourage")
 * và 2 nút hành động rõ ràng: "Thử lại" & "Về trang chính".
 */
export default class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, message: '' };
  }

  static getDerivedStateFromError(error) {
    return {
      hasError: true,
      message: error?.message || 'Đã xảy ra sự cố hiển thị tạm thời.',
    };
  }

  componentDidCatch() {
    // Giữ thông điệp phục hồi gọn gàng trong state, không ghi log ồn ra console sản phẩm
  }

  handleRetry = () => {
    this.setState({ hasError: false, message: '' });
    window.location.reload();
  };

  handleGoHome = () => {
    this.setState({ hasError: false, message: '' });
    window.location.assign('/');
  };

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen flex items-center justify-center bg-canvas text-ink p-5 sm:p-8">
          <div className="max-w-lg w-full card-tactile p-6 sm:p-8 text-center space-y-5">
            <div className="flex justify-center">
              <StemMascot size="lg" mood="encourage" />
            </div>

            <div className="space-y-2">
              <h1 className="font-heading text-[21px] sm:text-[23px] font-extrabold text-ink">
                Ối! Giao diện gặp trục trặc nhỏ
              </h1>
              <p className="text-[14px] text-ink-secondary leading-relaxed">
                Đừng lo lắng, toàn bộ tiến độ học tập, điểm XP và bài làm đã lưu trên máy chủ vẫn an toàn 100%.
                Hãy thử tải lại hoặc quay về trang chính nhé!
              </p>
            </div>

            {this.state.message && (
              <p className="text-[12px] font-mono bg-subtle border border-borderline rounded-[12px] px-3.5 py-2.5 text-ink-muted break-words text-left">
                Chi tiết kỹ thuật: {this.state.message}
              </p>
            )}

            <div className="flex flex-wrap items-center justify-center gap-3 pt-1">
              <button
                type="button"
                onClick={this.handleRetry}
                className="btn-tactile-primary inline-flex items-center gap-2 px-5 py-2.5 rounded-[12px] border-2 text-[13.5px] font-heading font-extrabold cursor-pointer"
              >
                <RefreshCw size={15} strokeWidth={2.2} aria-hidden="true" />
                <span>Thử lại</span>
              </button>
              <button
                type="button"
                onClick={this.handleGoHome}
                className="btn-tactile-secondary inline-flex items-center gap-2 px-5 py-2.5 rounded-[12px] border-2 text-[13.5px] font-heading font-extrabold cursor-pointer"
              >
                <Home size={15} strokeWidth={2.2} aria-hidden="true" />
                <span>Về trang chính</span>
              </button>
            </div>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
