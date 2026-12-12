import { CalendarDays, MapPin, Users } from 'lucide-react';
import { formatDateTime } from '@/lib/events';

type Props = {
  startsAt: string;
  location: string;
  yesCount: number;
  capacity: number;
};

export default function EventMeta({ startsAt, location, yesCount, capacity }: Props) {
  const full = yesCount >= capacity;
  const nearly = !full && yesCount >= capacity * 0.8;
  const barColor = full ? 'bg-red-500' : nearly ? 'bg-amber-500' : 'bg-emerald-500';

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-x-5 gap-y-1.5 text-sm text-stone-600">
        <span className="inline-flex items-center gap-1.5">
          <CalendarDays className="h-4 w-4 text-stone-400" />
          {formatDateTime(startsAt)}
        </span>
        <span className="inline-flex items-center gap-1.5">
          <MapPin className="h-4 w-4 text-stone-400" />
          {location}
        </span>
      </div>
      <div className="flex items-center gap-3">
        <span className="inline-flex items-center gap-1.5 text-sm font-medium text-stone-700 whitespace-nowrap">
          <Users className="h-4 w-4 text-stone-400" />
          {yesCount} <span className="text-stone-400 font-normal">/ {capacity} going</span>
        </span>
        <div
          className="h-2 flex-1 max-w-[180px] rounded-full bg-stone-100 overflow-hidden"
          role="progressbar"
          aria-valuenow={yesCount}
          aria-valuemin={0}
          aria-valuemax={capacity}
        >
          <div
            className={`h-full rounded-full transition-all duration-500 ${barColor}`}
            style={{ width: `${Math.min(100, (yesCount / capacity) * 100)}%` }}
          />
        </div>
        {full && (
          <span className="text-xs font-semibold uppercase tracking-wide text-red-600 bg-red-50 border border-red-100 rounded-full px-2.5 py-0.5">
            Full
          </span>
        )}
      </div>
    </div>
  );
}
