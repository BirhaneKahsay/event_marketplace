import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { apiRequest } from "../api/client";
import { fetchEventDetail } from "../api/events";
import type { ReservationRequest, ReservationResponse } from "../types/booking";
import type { MarketplaceEvent } from "../types/event";

interface ReservationResponseWire {
  booking_id: string;
  total_amount: number;
  payment_status: ReservationResponse["paymentStatus"];
  hold_expires_in_seconds: number;
}

export function EventDetail() {
  const { eventId } = useParams<{ eventId: string }>();
  const navigate = useNavigate();
  const [event, setEvent] = useState<MarketplaceEvent | null>(null);
  const [selectedTierId, setSelectedTierId] = useState<string | null>(null);
  const [quantity, setQuantity] = useState(1);
  const [isBooking, setIsBooking] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!eventId) return;
    fetchEventDetail(eventId).then((data) => {
      setEvent(data);
      setSelectedTierId(data.ticketTiers[0]?.id ?? null);
    });
  }, [eventId]);

  async function handleReserve() {
    if (!event || !selectedTierId) return;
    setIsBooking(true);
    setError(null);
    try {
      // Single-tier selection in this UI, but the request always carries
      // the multi-tier `items` array shape the backend expects — a future
      // "add another tier" control just pushes more entries here.
      const payload: ReservationRequest = {
        eventId: event.id,
        items: [{ tierId: selectedTierId, quantity }],
      };

      const reservation = await apiRequest<ReservationResponseWire>("/marketplace/bookings", {
        method: "POST",
        body: JSON.stringify({
          event_id: payload.eventId,
          items: payload.items.map((item) => ({ tier_id: item.tierId, quantity: item.quantity })),
        }),
      });

      navigate(`/checkout/${reservation.booking_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not reserve tickets. Please try again.");
    } finally {
      setIsBooking(false);
    }
  }

  if (!event) {
    return <div className="mx-auto max-w-3xl px-4 py-16 text-center text-slate-500">Loading event…</div>;
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-10">
      <div className="mb-4 flex items-center gap-2 text-sm text-slate-500">
        <span className="flex h-5 w-5 items-center justify-center rounded-full bg-indigo-600 text-[10px] font-bold text-white">
          {event.organizer.organizationName.charAt(0).toUpperCase()}
        </span>
        Hosted by {event.organizer.organizationName}
      </div>

      <h1 className="text-3xl font-bold text-slate-900">{event.title}</h1>
      <p className="mt-1 text-slate-500">
        {new Date(event.date).toLocaleString()} · {event.venue}
      </p>
      <p className="mt-4 text-slate-700">{event.description}</p>

      <div className="mt-8 rounded-xl border border-slate-200 bg-white p-5">
        <h2 className="mb-3 text-lg font-semibold text-slate-900">Select tickets</h2>
        <div className="space-y-2">
          {event.ticketTiers.map((tier) => (
            <label
              key={tier.id}
              className={`flex cursor-pointer items-center justify-between rounded-lg border p-3 ${
                selectedTierId === tier.id ? "border-indigo-500 bg-indigo-50" : "border-slate-200"
              }`}
            >
              <div className="flex items-center gap-3">
                <input
                  type="radio"
                  name="tier"
                  checked={selectedTierId === tier.id}
                  onChange={() => setSelectedTierId(tier.id)}
                />
                <span className="font-medium text-slate-800">{tier.name}</span>
              </div>
              <div className="flex items-center gap-3">
                <span className="text-sm text-slate-500">{tier.availableAllocation} left</span>
                <span className="font-semibold">${tier.price.toFixed(2)}</span>
              </div>
            </label>
          ))}
        </div>

        <div className="mt-4 flex items-center gap-3">
          <label htmlFor="qty" className="text-sm text-slate-600">
            Quantity
          </label>
          <input
            id="qty"
            type="number"
            min={1}
            max={10}
            value={quantity}
            onChange={(e) => setQuantity(Number(e.target.value))}
            className="w-20 rounded-lg border border-slate-300 px-2 py-1 text-sm"
          />
        </div>

        {error && <p className="mt-3 text-sm text-rose-600">{error}</p>}

        <button
          type="button"
          disabled={!selectedTierId || isBooking}
          onClick={handleReserve}
          className="mt-5 w-full rounded-lg bg-indigo-600 py-2.5 font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
        >
          {isBooking ? "Reserving…" : "Reserve tickets"}
        </button>
      </div>
    </div>
  );
}
