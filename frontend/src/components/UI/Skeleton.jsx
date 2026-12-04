import React from 'react';
import { cn } from '../../constants/stemConstants';

export function Skeleton({ className }) {
  return <div className={cn('animate-pulse rounded-lg bg-subtle', className)} />;
}

export function CardSkeleton({ lines = 3 }) {
  return (
    <div className="bg-surface border border-borderline rounded-lg p-4 space-y-3">
      <Skeleton className="h-4 w-1/3" />
      {Array.from({ length: lines }).map((_, idx) => (
        <Skeleton key={idx} className={cn('h-3.5', idx === lines - 1 ? 'w-2/3' : 'w-full')} />
      ))}
    </div>
  );
}

export function TableSkeleton({ rows = 5, cols = 5 }) {
  return (
    <div className="bg-surface border border-borderline rounded-lg overflow-hidden">
      <div className="bg-subtle border-b border-borderline px-4 py-3 flex gap-4">
        {Array.from({ length: cols }).map((_, idx) => (
          <Skeleton key={idx} className="h-3.5 flex-1 bg-borderline" />
        ))}
      </div>
      <div className="divide-y divide-borderline">
        {Array.from({ length: rows }).map((_, rIdx) => (
          <div key={rIdx} className="px-4 py-3 flex gap-4">
            {Array.from({ length: cols }).map((__, cIdx) => (
              <Skeleton key={cIdx} className="h-3.5 flex-1" />
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}

export function LessonWorkspaceSkeleton() {
  return (
    <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
      <div className="xl:col-span-8 bg-surface border border-borderline rounded-lg p-6 space-y-4">
        <Skeleton className="h-5 w-40" />
        <Skeleton className="h-7 w-3/4" />
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-11/12" />
        <Skeleton className="h-20 w-full" />
        <Skeleton className="h-4 w-4/5" />
      </div>
      <div className="xl:col-span-4 space-y-4">
        <CardSkeleton lines={4} />
        <CardSkeleton lines={3} />
      </div>
    </div>
  );
}
