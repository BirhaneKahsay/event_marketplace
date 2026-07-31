import { type FormEvent, useEffect, useState } from "react";
import { Navigate, useParams } from "react-router-dom";
import { createOrganizerEvent, listOrganizerEvents } from "../../api/events";
import { useAuth } from "../../hooks/useAuth";
import type { MarketplaceEvent } from "../../types/event";

interface EventFormState {
  title: string;
  description: string;
  category: string;
  venue: string;
  date: string;
  capacity: string;
}

interface OrganizerEventsPageProps {
  initialTenantId?: string;
}

const emptyForm: EventFormState = {
  title: "",
  description: "",
  category: "",
  venue: "",
  date: "",
  capacity: "",
};

export function OrganizerOnboardingRedirect() {
  const { tenantId: routeTenantId } = useParams<{ tenantId?: string }>();
  const { user, staffMemberships, isLoading } = useAuth();

  if (isLoading) return null;
  if (!user) return <Navigate to="/login" replace />;
  if (staffMemberships.length === 0) return <Navigate to="/" replace />;

  const resolvedTenantId = routeTenantId ?? staffMemberships[0].tenantId;

  return <OrganizerEventsPage initialTenantId={resolvedTenantId} />;
}

export function OrganizerEventsPage({ initialTenantId }: OrganizerEventsPageProps) {
  const { tenantId: routeTenantId } = useParams<{ tenantId: string }>();
  const tenantId = routeTenantId ?? initialTenantId;
  const [events, setEvents] = useState<MarketplaceEvent[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [form, setForm] = useState<EventFormState>(emptyForm);

  useEffect(() => {
    if (!tenantId) return;

    setIsLoading(true);
    listOrganizerEvents(tenantId)
      .then(setEvents)
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load events"))
      .finally(() => setIsLoading(false));
  }, [tenantId]);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!tenantId) return;

    const parsedDate = new Date(form.date);
    if (Number.isNaN(parsedDate.getTime())) {
      setError("Please choose a valid event date and time.");
      return;
    }

    setIsSubmitting(true);
    setError(null);

    try {
      const createdEvent = await createOrganizerEvent(tenantId, {
        title: form.title.trim(),
        description: form.description.trim() || null,
        category: form.category.trim(),
        venue: form.venue.trim(),
        date: parsedDate.toISOString(),
        capacity: Number(form.capacity),
      });

      setEvents((prev) => [createdEvent, ...prev]);
      setForm(emptyForm);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to create event");
    } finally {
      setIsSubmitting(false);
    }
  };

  if (!tenantId) {
    return <p className="text-slate-600">Missing organization context.</p>;
  }

  return (
    <div className="space-y-8">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h1 className="text-2xl font-semibold text-slate-900">Create an event</h1>
        <p className="mt-2 text-sm text-slate-600">
          Publish new events for your organization in the shared marketplace.
        </p>

        <form className="mt-6 grid gap-4 md:grid-cols-2" onSubmit={handleSubmit}>
          <label className="md:col-span-2">
            <span className="mb-1 block text-sm font-medium text-slate-700">Title</span>
            <input
              required
              value={form.title}
              onChange={(event) => setForm((current) => ({ ...current, title: event.target.value }))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2"
            />
          </label>

          <label className="md:col-span-2">
            <span className="mb-1 block text-sm font-medium text-slate-700">Description</span>
            <textarea
              rows={4}
              value={form.description}
              onChange={(event) => setForm((current) => ({ ...current, description: event.target.value }))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2"
            />
          </label>

          <label>
            <span className="mb-1 block text-sm font-medium text-slate-700">Category</span>
            <input
              required
              value={form.category}
              onChange={(event) => setForm((current) => ({ ...current, category: event.target.value }))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2"
            />
          </label>

          <label>
            <span className="mb-1 block text-sm font-medium text-slate-700">Venue</span>
            <input
              required
              value={form.venue}
              onChange={(event) => setForm((current) => ({ ...current, venue: event.target.value }))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2"
            />
          </label>

          <label>
            <span className="mb-1 block text-sm font-medium text-slate-700">Date &amp; time</span>
            <input
              required
              type="datetime-local"
              value={form.date}
              onChange={(event) => setForm((current) => ({ ...current, date: event.target.value }))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2"
            />
          </label>

          <label>
            <span className="mb-1 block text-sm font-medium text-slate-700">Capacity</span>
            <input
              required
              min="1"
              type="number"
              value={form.capacity}
              onChange={(event) => setForm((current) => ({ ...current, capacity: event.target.value }))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2"
            />
          </label>

          {error ? <p className="md:col-span-2 text-sm text-red-600">{error}</p> : null}

          <div className="md:col-span-2">
            <button
              type="submit"
              disabled={isSubmitting}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-indigo-300"
            >
              {isSubmitting ? "Creating…" : "Create event"}
            </button>
          </div>
        </form>
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-xl font-semibold text-slate-900">Your events</h2>
        {isLoading ? (
          <p className="mt-4 text-sm text-slate-500">Loading events…</p>
        ) : events.length === 0 ? (
          <p className="mt-4 text-sm text-slate-500">No events yet. Create your first one above.</p>
        ) : (
          <ul className="mt-4 space-y-3">
            {events.map((event) => (
              <li key={event.id} className="rounded-lg border border-slate-200 p-4">
                <div className="flex items-center justify-between gap-3">
                  <div>
                    <p className="font-semibold text-slate-900">{event.title}</p>
                    <p className="text-sm text-slate-600">{event.venue} • {event.category}</p>
                  </div>
                  <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium uppercase tracking-wide text-slate-700">
                    {event.status}
                  </span>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
