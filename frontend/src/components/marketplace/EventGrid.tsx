import type { MarketplaceEvent } from "../../types/event";
import { EventCard } from "./EventCard";

interface EventGridProps {
  events: MarketplaceEvent[];
  isLoading: boolean;
  onSelectEvent: (eventId: string) => void;
}

export function EventGrid({ events, isLoading, onSelectEvent }: EventGridProps) {
  if (isLoading) {
    return (
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {Array.from({ length: 8 }).map((_, i) => (
          <div key={i} className="h-64 animate-pulse rounded-xl bg-slate-100" />
        ))}
      </div>
    );
  }

  if (events.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 py-20 text-center">
        <p className="text-lg font-medium text-slate-700">No events match your filters</p>
        <p className="mt-1 text-sm text-slate-500">Try widening your search or clearing a filter.</p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
      {events.map((event) => (
        <EventCard key={event.id} event={event} onSelect={onSelectEvent} />
      ))}
    </div>
  );
}
