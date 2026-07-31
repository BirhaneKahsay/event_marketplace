import { Link, Outlet } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { logout } from "../api/auth";

export function MarketplaceLayout() {
  const { user, isLoading } = useAuth();

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
          <Link to="/" className="text-lg font-bold text-indigo-700">
            Marketplace
          </Link>
          <nav className="flex items-center gap-4 text-sm font-medium text-slate-600">
            {isLoading ? null : user ? (
              <>
                <span className="text-slate-700">Hi, {user.name}</span>
                <button
                  type="button"
                  onClick={() => logout().finally(() => window.location.reload())}
                  className="text-indigo-700 hover:text-indigo-900"
                >
                  Log out
                </button>
              </>
            ) : (
              <>
                <Link to="/login">Log in</Link>
                <Link to="/register">Sign up</Link>
              </>
            )}
            <Link
              to="/organizer/onboarding"
              className="rounded-lg bg-indigo-600 px-3 py-1.5 text-white hover:bg-indigo-700"
            >
              Create events
            </Link>
          </nav>
        </div>
      </header>
      <Outlet />
    </div>
  );
}
