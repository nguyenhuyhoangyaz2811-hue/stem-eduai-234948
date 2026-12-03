import React from 'react';
import AppShell from '../components/Layout/AppShell';

export default function AdminPage() {
  return (
    <AppShell title="UI-06: Quản trị RBAC, Phân môn & Backup (FR-02, FR-14)">
      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
        <h3 className="text-base font-bold text-[#0F766E] mb-2">Trạng thái khung dự án (G2.3 Scaffold)</h3>
        <p className="text-sm text-slate-600">Khung quản trị hệ thống Admin — triển khai tại Sprint G3.1 & G3.3.</p>
      </div>
    </AppShell>
  );
}
