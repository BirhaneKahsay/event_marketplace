import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { apiRequest } from "../../api/client";

interface TenantRevenueSummary {
  tenantId: string;
  grossSales: number;
  totalCommission: number;
  netPayout: number;
  paidBookingsCount: number;
}

export function OrganizerDashboard() {
  const { tenantId } = useParams<{ tenantId: string }>();
  const [summary, setSummary] = useState<TenantRevenueSummary | null>(null);

  useEffect(() => {
    if (!tenantId) return;
    // The backend re-derives tenant scope from the auth token server-side;
    // tenantId in the URL only selects which dashboard the SPA renders.
    apiRequest<TenantRevenueSummary>(`/organizer/${tenantId}/dashboard/revenue`).then(setSummary);
  }, [tenantId]);

  if (!summary) {
    return <p className="text-slate-500">Loading dashboard…</p>;
  }

  const cards = [
    { label: "Gross sales", value: summary.grossSales },
    { label: "Platform commission", value: summary.totalCommission },
    { label: "Net payout", value: summary.netPayout },
  ];

  return (
    <div>
      <h1 className="mb-6 text-2xl font-bold text-slate-900">Dashboard</h1>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {cards.map((card) => (
          <div key={card.label} className="rounded-xl border border-slate-200 bg-white p-5">
            <p className="text-sm text-slate-500">{card.label}</p>
            <p className="mt-1 text-2xl font-bold text-slate-900">${card.value.toFixed(2)}</p>
          </div>
        ))}
      </div>
      <p className="mt-6 text-sm text-slate-500">{summary.paidBookingsCount} paid bookings to date</p>
    </div>
  );
}
