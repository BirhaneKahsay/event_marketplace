import { apiRequest } from "./client";
import { clearAccessToken, setAccessToken } from "./authStore";

interface AccessTokenResponse {
  access_token: string;
  expires_in_seconds: number;
}

export async function login(email: string, password: string): Promise<void> {
  const data = await apiRequest<AccessTokenResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  setAccessToken(data.access_token, data.expires_in_seconds);
}

export async function register(name: string, email: string, password: string): Promise<void> {
  const data = await apiRequest<AccessTokenResponse>("/auth/register", {
    method: "POST",
    body: JSON.stringify({ name, email, password }),
  });
  setAccessToken(data.access_token, data.expires_in_seconds);
}

export async function logout(): Promise<void> {
  await apiRequest<void>("/auth/logout", { method: "POST" });
  clearAccessToken();
}
