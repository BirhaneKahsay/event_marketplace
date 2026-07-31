import { apiRequest } from "./client";
import type { EventSearchFilters, MarketplaceEvent } from "../types/event";

interface OrganizerEventCreatePayload {
  title: string;
  description: string | null;
  category: string;
  venue: string;
  date: string;
  capacity: number;
}

function buildQuery(filters: EventSearchFilters): string {
  const params = new URLSearchParams();
  if (filters.q) params.set("q", filters.q);
  if (filters.category) params.set("category", filters.category);
  if (filters.venue) params.set("venue", filters.venue);
  if (filters.dateFrom) params.set("date_from", filters.dateFrom);
  if (filters.dateTo) params.set("date_to", filters.dateTo);
  params.set("page", String(filters.page ?? 1));
  params.set("page_size", String(filters.pageSize ?? 20));
  return params.toString();
}

export async function fetchMarketplaceEvents(filters: EventSearchFilters): Promise<MarketplaceEvent[]> {
  return apiRequest<MarketplaceEvent[]>(`/marketplace/events?${buildQuery(filters)}`);
}

export async function fetchEventDetail(eventId: string): Promise<MarketplaceEvent> {
  return apiRequest<MarketplaceEvent>(`/marketplace/events/${eventId}`);
}

export async function listOrganizerEvents(tenantId: string): Promise<MarketplaceEvent[]> {
  return apiRequest<MarketplaceEvent[]>(`/organizer/${tenantId}/events`);
}

export async function createOrganizerEvent(tenantId: string, payload: OrganizerEventCreatePayload): Promise<MarketplaceEvent> {
  return apiRequest<MarketplaceEvent>(`/organizer/${tenantId}/events`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
