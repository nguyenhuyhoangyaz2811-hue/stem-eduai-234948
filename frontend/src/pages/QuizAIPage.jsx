import React from 'react';
import AppShell from '../components/Layout/AppShell';

export default function QuizAIPage() {
  return (
    <AppShell title="UI-03: Kiểm tra Tự động & Gợi ý AI (FR-10, FR-11)">
      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
        <h3 className="text-base font-bold text-[#0F766E] mb-2">Trạng thái khung dự án (G2.3 Scaffold)</h3>
        <p className="text-sm text-slate-600">Khung chấm điểm tự động & Scikit-learn/Groq AI — triển khai tại Sprint G3.2.</p>
      </div>
    </AppShell>
  );
}
