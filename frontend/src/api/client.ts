import { clearAccessToken, getAccessToken, isAccessTokenExpiringSoon, setAccessToken } from "./authStore";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

let refreshInFlight: Promise<boolean> | null = null;

/** Calls the refresh endpoint, which reads the httpOnly cookie the
 * browser attaches automatically (credentials: "include") and returns a
 * fresh access token. De-duped so concurrent 401s don't fire N parallel
 * refresh calls. */
async function refreshAccessToken(): Promise<boolean> {
  if (!refreshInFlight) {
    refreshInFlight = fetch(`${API_BASE_URL}/auth/refresh`, {
      method: "POST",
      credentials: "include",
    })
      .then(async (res) => {
        if (!res.ok) {
          clearAccessToken();
          return false;
        }
        const data = await res.json();
        setAccessToken(data.access_token, data.expires_in_seconds);
        return true;
      })
      .catch(() => {
        clearAccessToken();
        return false;
      })
      .finally(() => {
        refreshInFlight = null;
      });
  }
  return refreshInFlight;
}

export async function apiRequest<T>(path: string, options: RequestInit = {}, _retried = false): Promise<T> {
  if (isAccessTokenExpiringSoon() && getAccessToken() !== null) {
    await refreshAccessToken();
  }

  const token = getAccessToken();

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    credentials: "include", // sends the httpOnly refresh cookie when relevant
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });

  if (response.status === 401 && !_retried) {
    const refreshed = await refreshAccessToken();
    if (refreshed) return apiRequest<T>(path, options, true);
  }

  if (!response.ok) {
    const body = await response.json().catch(() => ({ detail: response.statusText }));
    throw new ApiError(response.status, body.detail ?? "Request failed");
  }

  return response.status === 204 ? (undefined as T) : response.json();
}
