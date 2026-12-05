import React from 'react';
import { cn } from '../../constants/stemConstants';

function ShimmerBar({ className = '' }) {
  return <div className={cn('skeleton-shimmer rounded-[10px]', className)} aria-hidden="true" />;
}

/**
 * Bộ khung tải mượt (Skeleton Loaders) đồng bộ Playful Daylight & Cozy Midnight (STEM-EduAI V8.0-C).
 * 4 biến thể khớp hình học thật: dashboard | grid | lesson | table.
 * Tự đứng yên khi prefers-reduced-motion: reduce và tự ẩn sạch khi in ấn A4 (.no-print).
 */
export default function PageSkeleton({ variant = 'dashboard', className = '' }) {
  return (
    <div
      role="status"
      aria-busy="true"
      aria-label="Đang tải nội dung trang"
      className={cn('page-skeleton no-print space-y-5', className)}
    >
      <span className="sr-only">Đang tải dữ liệu...</span>

      {variant === 'dashboard' && (
        <>
          {/* Hero banner skeleton */}
          <div className="card-tactile p-5 sm:p-6 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
            <div className="space-y-3 flex-1">
              <ShimmerBar className="h-5 w-44 rounded-full" />
              <ShimmerBar className="h-7 w-3/4 max-w-md" />
              <ShimmerBar className="h-4 w-full max-w-xl" />
              <ShimmerBar className="h-3 w-2/3 max-w-sm rounded-full" />
            </div>
            <ShimmerBar className="h-24 w-24 rounded-2xl shrink-0" />
          </div>

          {/* 4 thẻ lối tắt / KPI */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {Array.from({ length: 4 }).map((_, idx) => (
              <div key={idx} className="card-tactile p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <ShimmerBar className="h-9 w-9 rounded-[11px]" />
                  <ShimmerBar className="h-5 w-16 rounded-full" />
                </div>
                <ShimmerBar className="h-5 w-2/3" />
                <ShimmerBar className="h-3.5 w-full" />
              </div>
            ))}
          </div>

          {/* Lưới 8 thẻ môn học 4x2 */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {Array.from({ length: 8 }).map((_, idx) => (
              <div key={idx} className="card-tactile p-4 space-y-3">
                <div className="flex items-center gap-3">
                  <ShimmerBar className="h-10 w-10 rounded-[12px] shrink-0" />
                  <div className="space-y-2 flex-1">
                    <ShimmerBar className="h-4 w-3/4" />
                    <ShimmerBar className="h-3 w-1/2" />
                  </div>
                </div>
                <ShimmerBar className="h-2.5 w-full rounded-full" />
              </div>
            ))}
          </div>
        </>
      )}

      {variant === 'grid' && (
        <>
          {/* Header + thanh bộ lọc */}
          <div className="card-tactile p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="space-y-2 flex-1 min-w-[220px]">
                <ShimmerBar className="h-6 w-64" />
                <ShimmerBar className="h-4 w-96 max-w-full" />
              </div>
              <ShimmerBar className="h-10 w-36 rounded-[12px]" />
            </div>
            <div className="flex flex-wrap gap-2">
              {Array.from({ length: 5 }).map((_, idx) => (
                <ShimmerBar key={idx} className="h-8 w-24 rounded-full" />
              ))}
            </div>
          </div>

          {/* Lưới thẻ 3 cột */}
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {Array.from({ length: 6 }).map((_, idx) => (
              <div key={idx} className="card-tactile p-5 space-y-3.5">
                <div className="flex items-center justify-between gap-2">
                  <ShimmerBar className="h-6 w-24 rounded-full" />
                  <ShimmerBar className="h-5 w-14 rounded-full" />
                </div>
                <ShimmerBar className="h-5 w-4/5" />
                <ShimmerBar className="h-3.5 w-full" />
                <ShimmerBar className="h-3.5 w-5/6" />
                <div className="pt-2 flex items-center justify-between">
                  <ShimmerBar className="h-3.5 w-24" />
                  <ShimmerBar className="h-8 w-28 rounded-[10px]" />
                </div>
              </div>
            ))}
          </div>
        </>
      )}

      {variant === 'lesson' && (
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
          <div className="xl:col-span-8 card-tactile p-6 space-y-4">
            <div className="flex items-center gap-2">
              <ShimmerBar className="h-5 w-24 rounded-full" />
              <ShimmerBar className="h-5 w-28 rounded-full" />
            </div>
            <ShimmerBar className="h-7 w-3/4" />
            <ShimmerBar className="h-4 w-full" />
            <ShimmerBar className="h-4 w-11/12" />
            <ShimmerBar className="h-28 w-full rounded-[14px]" />
            <ShimmerBar className="h-4 w-5/6" />
            <ShimmerBar className="h-4 w-4/5" />
          </div>
          <div className="xl:col-span-4 space-y-4">
            <div className="card-tactile p-5 space-y-3">
              <ShimmerBar className="h-5 w-1/2" />
              <ShimmerBar className="h-4 w-full" />
              <ShimmerBar className="h-4 w-4/5" />
              <ShimmerBar className="h-10 w-full rounded-[12px]" />
            </div>
            <div className="card-tactile p-5 space-y-3">
              <ShimmerBar className="h-5 w-2/3" />
              <ShimmerBar className="h-20 w-full rounded-[12px]" />
              <ShimmerBar className="h-9 w-full rounded-[12px]" />
            </div>
          </div>
        </div>
      )}

      {variant === 'table' && (
        <>
          {/* 4 KPI đầu bảng */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {Array.from({ length: 4 }).map((_, idx) => (
              <div key={idx} className="card-tactile p-4 space-y-2.5">
                <ShimmerBar className="h-3.5 w-24" />
                <ShimmerBar className="h-7 w-20" />
                <ShimmerBar className="h-3 w-32" />
              </div>
            ))}
          </div>

          {/* Khối bảng dữ liệu */}
          <div className="card-tactile overflow-hidden">
            <div className="px-5 py-4 border-b border-borderline flex flex-wrap items-center justify-between gap-3">
              <ShimmerBar className="h-5 w-52" />
              <div className="flex gap-2">
                <ShimmerBar className="h-8 w-28 rounded-[10px]" />
                <ShimmerBar className="h-8 w-28 rounded-[10px]" />
              </div>
            </div>
            <div className="divide-y divide-bordersubtle">
              {Array.from({ length: 6 }).map((_, rIdx) => (
                <div key={rIdx} className="px-5 py-3.5 grid grid-cols-4 gap-4 items-center">
                  <ShimmerBar className="h-4 w-4/5" />
                  <ShimmerBar className="h-4 w-3/4" />
                  <ShimmerBar className="h-4 w-2/3" />
                  <ShimmerBar className="h-6 w-20 rounded-full justify-self-end" />
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
