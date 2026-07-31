import type { MarketplaceEvent } from "../../types/event";

interface EventCardProps {
  event: MarketplaceEvent;
  onSelect?: (eventId: string) => void;
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString(undefined, {
    weekday: "short",
    month: "short",
    day: "numeric",
  });
}

function lowestPrice(event: MarketplaceEvent): number | null {
  if (event.ticketTiers.length === 0) return null;
  return Math.min(...event.ticketTiers.map((t) => t.price));
}

export function EventCard({ event, onSelect }: EventCardProps) {
  const price = lowestPrice(event);

  return (
    <button
      type="button"
      onClick={() => onSelect?.(event.id)}
      className="group flex w-full flex-col overflow-hidden rounded-xl border border-slate-200 bg-white text-left shadow-sm transition hover:-translate-y-0.5 hover:shadow-md"
    >
      <div className="relative flex h-40 items-center justify-center bg-gradient-to-br from-indigo-500 to-purple-600">
        <span className="rounded-full bg-black/30 px-3 py-1 text-xs font-medium text-white">
          {event.category}
        </span>

        {/* Host organization badge */}
        <div className="absolute bottom-2 left-2 flex items-center gap-1.5 rounded-full bg-white/95 px-2.5 py-1 shadow">
          {event.organizer.logoUrl ? (
            <img
              src={event.organizer.logoUrl}
              alt={event.organizer.organizationName}
              className="h-4 w-4 rounded-full object-cover"
            />
          ) : (
            <span className="flex h-4 w-4 items-center justify-center rounded-full bg-indigo-600 text-[9px] font-bold text-white">
              {event.organizer.organizationName.charAt(0).toUpperCase()}
            </span>
          )}
          <span className="text-[11px] font-medium text-slate-700">
            {event.organizer.organizationName}
          </span>
        </div>
      </div>

      <div className="flex flex-1 flex-col gap-1.5 p-4">
        <span className="text-xs font-semibold uppercase tracking-wide text-indigo-600">
          {formatDate(event.date)}
        </span>
        <h3 className="line-clamp-2 text-base font-semibold text-slate-900 group-hover:text-indigo-700">
          {event.title}
        </h3>
        <p className="text-sm text-slate-500">{event.venue}</p>

        <div className="mt-2 flex items-center justify-between">
          <span className="text-sm font-semibold text-slate-900">
            {price === null ? "TBA" : price === 0 ? "Free" : `From $${price.toFixed(2)}`}
          </span>
          {event.capacity - event.ticketsSold <= 10 && (
            <span className="text-xs font-medium text-rose-600">Almost sold out</span>
          )}
        </div>
      </div>
    </button>
  );
}
