/**
 * Access tokens live ONLY in memory — never in localStorage/sessionStorage,
 * which are readable by any script on the page and are the classic XSS
 * exfiltration target. The refresh token never touches JS at all: the
 * backend sets it as an httpOnly, Secure, SameSite=Strict cookie, so it's
 * invisible to client-side code entirely (including a compromised
 * dependency). Losing the access token to an in-page XSS still only
 * exposes a ~15-minute-lived credential, not a long-lived session.
 */
let accessToken: string | null = null;
let expiresAt = 0;

export function setAccessToken(token: string, expiresInSeconds: number): void {
  accessToken = token;
  expiresAt = Date.now() + expiresInSeconds * 1000;
}

export function clearAccessToken(): void {
  accessToken = null;
  expiresAt = 0;
}

export function getAccessToken(): string | null {
  return accessToken;
}

export function isAccessTokenExpiringSoon(): boolean {
  return accessToken === null || Date.now() > expiresAt - 30_000;
}
