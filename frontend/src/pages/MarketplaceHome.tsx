import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { fetchMarketplaceEvents } from "../api/events";
import { EventGrid } from "../components/marketplace/EventGrid";
import { FilterBar } from "../components/marketplace/FilterBar";
import type { EventSearchFilters, MarketplaceEvent } from "../types/event";

const CATEGORIES = ["Music", "Business", "Tech", "Sports", "Arts", "Food & Drink"];

export function MarketplaceHome() {
  const navigate = useNavigate();
  const [filters, setFilters] = useState<EventSearchFilters>({ page: 1, pageSize: 20 });
  const [events, setEvents] = useState<MarketplaceEvent[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    setIsLoading(true);
    fetchMarketplaceEvents(filters)
      .then((data) => {
        if (!cancelled) setEvents(data);
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [filters]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-8">
      <h1 className="mb-6 text-2xl font-bold text-slate-900">Discover events near you</h1>
      <FilterBar filters={filters} onChange={setFilters} categories={CATEGORIES} />
      <div className="mt-6">
        <EventGrid events={events} isLoading={isLoading} onSelectEvent={(id) => navigate(`/events/${id}`)} />
      </div>
    </div>
  );
}
