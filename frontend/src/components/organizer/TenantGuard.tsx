import type { PropsWithChildren } from "react";
import { Navigate, useParams } from "react-router-dom";
import { useAuth } from "../../hooks/useAuth";

/**
 * Client-side guard only — a UX convenience to avoid flashing organizer UI
 * to a non-member before redirecting. It is NOT a security boundary; the
 * backend's `get_organizer_context` dependency is the actual enforcement
 * point and re-validates membership on every API call regardless of what
 * this component allows to render.
 */
export function TenantGuard({ children }: PropsWithChildren) {
  const { tenantId } = useParams<{ tenantId: string }>();
  const { user, staffMemberships, isLoading } = useAuth();

  if (isLoading) return null;

  if (!user) return <Navigate to="/login" replace />;

  const isMember = staffMemberships.some((m) => m.tenantId === tenantId);
  if (!isMember) return <Navigate to="/" replace />;

  return <>{children}</>;
}
