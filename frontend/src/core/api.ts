import type { ApiError, Attempt, CipherInfo, CipherRun } from "./types";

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
