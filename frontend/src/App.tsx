import { Route, Routes } from "react-router-dom";
import { TenantGuard } from "./components/organizer/TenantGuard";
import { MarketplaceLayout } from "./layouts/MarketplaceLayout";
import { OrganizerLayout } from "./layouts/OrganizerLayout";
import { AuthPage } from "./pages/AuthPage";
import { EventDetail } from "./pages/EventDetail";
import { MarketplaceHome } from "./pages/MarketplaceHome";
import { OrganizerDashboard } from "./pages/organizer/OrganizerDashboard";
import { OrganizerEventsPage, OrganizerOnboardingRedirect } from "./pages/organizer/OrganizerEventsPage";

export default function App() {
  return (
    <Routes>
      {/* Unified public marketplace — one frontend, all tenants aggregated */}
      <Route element={<MarketplaceLayout />}>
        <Route path="/" element={<MarketplaceHome />} />
        <Route path="/events/:eventId" element={<EventDetail />} />
        <Route path="/login" element={<AuthPage mode="login" />} />
        <Route path="/register" element={<AuthPage mode="register" />} />
      </Route>

      <Route path="/organizer/onboarding" element={<OrganizerOnboardingRedirect />} />

      {/* Embedded organizer portal — same app, same domain, gated route */}
      <Route
        path="/organizer/:tenantId/*"
        element={
          <TenantGuard>
            <OrganizerLayout />
          </TenantGuard>
        }
      >
        <Route path="dashboard" element={<OrganizerDashboard />} />
        <Route path="events" element={<OrganizerEventsPage />} />
        <Route path="onboarding" element={<OrganizerOnboardingRedirect />} />
      </Route>
    </Routes>
  );
}
