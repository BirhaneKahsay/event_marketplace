import type { OrganizerSummary } from "./tenant";

export type EventStatus = "draft" | "published" | "cancelled";

export interface TicketTier {
  id: string;
  name: string;
  price: number;
  availableAllocation: number;
}

/** Global marketplace event — aggregated across all tenants. Every card
 * the consumer sees carries its host organization's summary so the UI
 * can render the organizer badge without a second request. */
export interface MarketplaceEvent {
  id: string;
  title: string;
  description: string | null;
  category: string;
  venue: string;
  date: string; // ISO 8601
  capacity: number;
  ticketsSold: number;
  status: EventStatus;
  organizer: OrganizerSummary;
  ticketTiers: TicketTier[];
}

export interface EventSearchFilters {
  q?: string;
  category?: string;
  venue?: string;
  dateFrom?: string;
  dateTo?: string;
  page?: number;
  pageSize?: number;
}
