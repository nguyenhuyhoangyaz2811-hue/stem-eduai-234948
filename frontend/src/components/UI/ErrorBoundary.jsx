import React from 'react';
import { AlertTriangle, RefreshCw } from 'lucide-react';

export default class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, message: '' };
  }

  static getDerivedStateFromError(error) {
    return {
      hasError: true,
      message: error?.message || 'Đã xảy ra lỗi hiển thị không mong muốn.',
    };
  }

  componentDidCatch() {
    // Giữ lỗi gọn trong state hiển thị khôi phục, không để màn hình trắng xóa
  }

  handleReload = () => {
    this.setState({ hasError: false, message: '' });
    window.location.reload();
  };

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen flex items-center justify-center bg-canvas text-ink p-6">
          <div className="max-w-md w-full bg-surface border border-borderline rounded-lg p-6 space-y-4">
            <div className="flex items-center gap-2.5 text-danger">
              <AlertTriangle size={20} strokeWidth={1.75} />
              <h1 className="font-heading text-[18px] font-bold">
                Phiên hiển thị gặp sự cố tạm thời
              </h1>
            </div>
            <p className="text-[13.5px] text-ink-secondary leading-relaxed">
              Dữ liệu học tập đã lưu trên máy chủ vẫn an toàn. Hãy tải lại trang để khôi phục giao diện làm việc.
            </p>
            {this.state.message && (
              <p className="text-[12px] font-mono bg-subtle border border-borderline rounded-lg p-2.5 text-ink-muted break-words">
                {this.state.message}
              </p>
            )}
            <button
              type="button"
              onClick={this.handleReload}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-primary-solid hover:bg-primary-solidhover text-white text-[13px] font-semibold transition duration-150"
            >
              <RefreshCw size={15} strokeWidth={1.75} />
              <span>Tải lại trang</span>
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
