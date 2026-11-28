import type { ApiError, Attempt, AuthError, CipherInfo, CipherRun, Me, PendingSignup, Theme } from "./types";

async function call<T>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(`/api${path}`, {
    method: body === undefined ? "GET" : "POST",
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    credentials: "same-origin",
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  return (await res.json()) as T;
}

export const listCiphers = () => call<CipherInfo[]>("/ciphers");
export const randomKey = (id: string) => call<{ key: unknown }>(`/ciphers/${id}/random-key`);
export const validateKey = (id: string, key: unknown) =>
  call<{ ok: true; details: any } | ApiError>(`/ciphers/${id}/validate`, { key });
export const encrypt = (id: string, text: string, key: unknown) =>
  call<CipherRun | ApiError>(`/ciphers/${id}/encrypt`, { text, key });
export const decrypt = (id: string, text: string, key: unknown) =>
  call<CipherRun | ApiError>(`/ciphers/${id}/decrypt`, { text, key });
export const saveAttempt = (a: Attempt) => call<{ ok: boolean }>("/attempts", a);
export const listAttempts = () => call<Attempt[]>("/attempts");
// For lab / tool endpoints of your own, e.g. post("/labs/birthday/attack", { bits: 16 })
export const post = <T,>(path: string, body: unknown) => call<T>(path, body);

// Accounts. Guests are the default: everyone can use the app without signing up.
// Sign up is two steps: signUp() emails a 6-digit code, verifyEmail() creates the account.
export const whoAmI = () => call<Me>("/auth/me");
export const signUp = (name: string, email: string, password: string) =>
  call<PendingSignup | AuthError>("/auth/signup", { name, email, password });
export const verifyEmail = (code: string) => call<Me | AuthError>("/auth/verify", { code });
export const resendCode = () => call<PendingSignup | AuthError>("/auth/resend", {});
export const cancelSignup = () => call<Me>("/auth/cancel-signup", {});
export const logIn = (email: string, password: string) => call<Me | AuthError>("/auth/login", { email, password });
export const logOut = () => call<Me>("/auth/logout", {});
export const continueAsGuest = () => call<Me>("/auth/guest", {});
export const saveTheme = (theme: Theme) => call<Me | ApiError>("/auth/theme", { theme });
