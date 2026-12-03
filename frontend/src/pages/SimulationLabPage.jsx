import React from 'react';
import AppShell from '../components/Layout/AppShell';

export default function SimulationLabPage() {
  return (
    <AppShell title="UI-02: Phòng Mô phỏng HTML5 Canvas (FR-09)">
      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
        <h3 className="text-base font-bold text-[#0F766E] mb-2">Trạng thái khung dự án (G2.3 Scaffold)</h3>
        <p className="text-sm text-slate-600">Khung phòng thí nghiệm ảo 60 FPS — triển khai chi tiết tại Sprint G3.2.</p>
      </div>
    </AppShell>
  );
}
