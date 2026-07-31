import { Link, Outlet, useParams } from "react-router-dom";

export function OrganizerLayout() {
  const { tenantId } = useParams<{ tenantId: string }>();

  return (
    <div className="min-h-screen bg-slate-100">
      <header className="border-b border-slate-200 bg-slate-900 text-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
          <div className="flex items-center gap-3">
            <Link to="/" className="text-sm text-slate-300 hover:text-white">
              ← Marketplace
            </Link>
            <span className="text-slate-500">/</span>
            <span className="text-sm font-semibold">Organizer Portal</span>
          </div>
          <nav className="flex items-center gap-4 text-sm font-medium text-slate-200">
            <Link to={`/organizer/${tenantId}/dashboard`}>Dashboard</Link>
            <Link to={`/organizer/${tenantId}/events`}>Events</Link>
            <Link to={`/organizer/${tenantId}/scan`}>Check-in</Link>
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-4 py-8">
        <Outlet />
      </main>
    </div>
  );
}
