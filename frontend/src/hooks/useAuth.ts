import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";

interface AuthUser {
  id: string;
  name: string;
  email: string;
}

interface StaffMembership {
  tenantId: string;
  organizationName: string;
  staffRole: "tenant_admin" | "scan_agent";
}

interface AuthState {
  user: AuthUser | null;
  staffMemberships: StaffMembership[];
  isLoading: boolean;
}

interface MeResponseWire {
  user: AuthUser;
  staff_memberships: { tenant_id: string; organization_name: string; staff_role: "tenant_admin" | "scan_agent" }[];
}

export function useAuth(): AuthState {
  const [state, setState] = useState<AuthState>({ user: null, staffMemberships: [], isLoading: true });

  useEffect(() => {
    // No token lives in localStorage to check synchronously — apiRequest's
    // built-in refresh flow will use the httpOnly cookie (if any) to
    // silently obtain a fresh access token before this call resolves.
    apiRequest<MeResponseWire>("/auth/me")
      .then(({ user, staff_memberships }) =>
        setState({
          user,
          staffMemberships: staff_memberships.map((m) => ({
            tenantId: m.tenant_id,
            organizationName: m.organization_name,
            staffRole: m.staff_role,
          })),
          isLoading: false,
        })
      )
      .catch(() => setState({ user: null, staffMemberships: [], isLoading: false }));
  }, []);

  return state;
}
