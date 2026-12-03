import React from 'react';
import AppShell from '../components/Layout/AppShell';

export default function MasterDetailPage() {
  return (
    <AppShell title="UI-04: Quản lý Đề thi & Câu hỏi Master–Detail (FR-07)">
      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
        <h3 className="text-base font-bold text-[#0F766E] mb-2">Trạng thái khung dự án (G2.3 Scaffold)</h3>
        <p className="text-sm text-slate-600">Khung giao diện Chính–Phụ đồng bộ không reload — triển khai tại Sprint G3.2.</p>
      </div>
    </AppShell>
  );
}
