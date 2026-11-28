// Client for /api/rooms (shared by /play and /teach). Every call sends the secret token
// in the X-Room-Token header; the server checks it, checks answers and keeps the time.
import { useCallback, useEffect, useRef, useState } from "react";
import type { Step } from "../../core/types";

export type RoomStatus = "lobby" | "countdown" | "running" | "ended";
export type RoomMode = "competition" | "duel" | "exam";

export interface PublicQuestion {
  index: number;
  cipherId: string;
  cipherName: string;
  kind: "step" | "final";
  direction: "encrypt" | "decrypt";
  source: string;
  keyText: string;
  prompt: string;
  stepInput: string | null;
  hint: string | null;
  startedAt?: number;
  deadline?: number; // duel: the question closes at this server time
}

export interface DuelResult {
  index: number; prompt: string; cipherName: string; answer: string;
  winnerId: number | null; winnerName: string | null; timeMs: number;
}
export interface ChatMessage { id: number; fromId: number; name: string; text: string; at: number }
export interface DuelState {
  questionTimeS: number; count: number; currentQ: number;
  startsAt: number | null;   // countdown ends
  nextAt: number | null;     // during the reveal pause: when the next question opens
  deadline: number | null;   // while a question is open
  scores: Record<string, number>;
  results: DuelResult[];
  winnerId: number | null;
  lockedUntil: number | null;
  opponent: { id: number; name: string; ready: boolean; typingAnswer: boolean; typingChat: boolean } | null;
  messages: ChatMessage[];
  quickMessages: string[];
}

export interface BoardRow {
  id: number; name: string; rank: number;
  correct: number; answered: number; timeMs: number; finished: boolean;
}

export interface ReviewItem extends PublicQuestion {
  answer: string;
  mine?: { given: string; correct: boolean } | null;
}

export interface RoomState {
  ok: true;
  now: number;
  role: "host" | "player";
  room: {
    code: string; title: string; mode: RoomMode; status: RoomStatus; count: number;
    timeLimitS: number | null; ciphers: string[]; startsAt: number | null; endsAt: number | null;
    endedAt: number | null; round: number;
  };
  players: { id: number; name: string; ready: boolean }[];
  leaderboard: BoardRow[];
  me?: {
    id: number; name: string; ready: boolean;
    // competition only:
    currentIdx?: number; finished?: boolean;
    answers?: { index: number; correct: boolean; timeMs: number }[];
  };
  question?: PublicQuestion;
  podium?: BoardRow[];
  review?: ReviewItem[];
  duel?: DuelState;
}

export const OFFLINE =
  "Can't reach the CipherLab server. Check that Flask is running; we keep trying every second.";

export class RoomError extends Error {
  constructor(message: string, public status: number, public reason: string, public data: any = {}) {
    super(message);
  }
  /** The server refused for good (wrong code, wrong token): stop polling. */
  get fatal() { return this.status === 401 || this.status === 403 || this.status === 404; }
}

async function req<T>(method: "GET" | "POST" | "PATCH", path: string, body?: unknown, token?: string): Promise<T> {
  const headers: Record<string, string> = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers["X-Room-Token"] = token;
  let res: Response;
  try {
    res = await fetch(`/api/rooms${path}`, {
      method, headers, body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new RoomError(OFFLINE, 0, "offline");
  }
  let data: any;
  try {
    data = await res.json();
  } catch {
    // the Vite proxy answers 500/502/504 with an empty or HTML body when Flask is down
    throw new RoomError(OFFLINE, 0, "offline");
  }
  if (!res.ok || data?.ok === false) {
    throw new RoomError(data?.error ?? `The server answered ${res.status}.`, res.status,
      data?.reason ?? "error", data ?? {});
  }
  return data as T;
}

export interface CreateRoomInput {
  title: string; mode: RoomMode; ciphers: string[]; count: number; timeLimitMin: number;
}
export interface MyRoom { code: string; title: string; mode: RoomMode; status: RoomStatus; players: number; createdAt: number }
export interface Joined { token: string; playerId: number; name: string; code: string; mode: RoomMode }

const enc = encodeURIComponent;
export const roomsApi = {
  teacher: () => req<{ teacherToken: string }>("POST", "/teacher", {}),
  create: (input: CreateRoomInput, token: string) =>
    req<{ code: string; title: string }>("POST", "/create", input, token),
  mine: (token: string) => req<{ rooms: MyRoom[] }>("GET", "/mine", undefined, token),
  join: (code: string, name: string) => req<Joined>("POST", `/${enc(code)}/join`, { name }),
  state: (code: string, token: string) => req<RoomState>("GET", `/${enc(code)}/state`, undefined, token),
  start: (code: string, token: string) => req<{ ok: true }>("POST", `/${enc(code)}/start`, {}, token),
  end: (code: string, token: string) => req<{ ok: true }>("POST", `/${enc(code)}/end`, {}, token),
  kick: (code: string, playerId: number, token: string) =>
    req<{ ok: true }>("POST", `/${enc(code)}/kick`, { playerId }, token),
  answer: (code: string, index: number, answer: string, token: string) =>
    req<{ index: number; correct: boolean; finished?: boolean; won?: boolean; lockedUntil?: number }>(
      "POST", `/${enc(code)}/answer`, { index, answer }, token),
  leave: (code: string, token: string) => req<{ ok: true }>("POST", `/${enc(code)}/leave`, {}, token),
  // duel
  createDuel: (input: { name: string; ciphers: string[]; count: number; questionTimeS: number }) =>
    req<Joined>("POST", "/create", { mode: "duel", ...input }),
  ready: (code: string, ready: boolean, token: string) =>
    req<{ ok: true }>("POST", `/${enc(code)}/ready`, { ready }, token),
  typing: (code: string, where: "answer" | "chat", token: string) =>
    req<{ ok: true }>("POST", `/${enc(code)}/typing`, { where }, token),
  chat: (code: string, text: string, token: string) =>
    req<{ ok: true }>("POST", `/${enc(code)}/chat`, { text }, token),
  rematch: (code: string, token: string) => req<{ ok: true }>("POST", `/${enc(code)}/rematch`, {}, token),
};

// ------------------------------------------------------------ assignments
export type Direction = "encrypt" | "decrypt";
export interface AssignmentQuestion {
  cipherId: string; cipherName: string; kind: "final"; direction: Direction;
  source: string; keyText: string; prompt: string; hint: string | null; answer: string;
  steps: Step[];
}
export interface Assignment {
  id: number; title: string; saved: boolean;
  settings: { ciphers: string[]; count: number; direction: Direction | "mixed" };
  questions: AssignmentQuestion[]; createdAt: number; updatedAt: number;
}
export interface AssignmentSummary { id: number; title: string; count: number; updatedAt: number }

export const assignmentsApi = {
  create: (input: { title: string; ciphers: string[]; count: number; direction: Direction | "mixed" }, token: string) =>
    req<Assignment>("POST", "/assignments", input, token),
  list: (token: string) => req<{ assignments: AssignmentSummary[] }>("GET", "/assignments", undefined, token),
  get: (id: number, token: string) => req<Assignment>("GET", `/assignments/${id}`, undefined, token),
  update: (id: number, changes: { title?: string; saved?: boolean }, token: string) =>
    req<Assignment>("PATCH", `/assignments/${id}`, changes, token),
  regenerate: (id: number, index: number, direction: Direction, token: string) =>
    req<Assignment>("POST", `/assignments/${id}/questions/${index}/regenerate`, { direction }, token),
};

/** Tell the server "I am typing" at most once a second. Only the moment is sent, never the text. */
export function useTypingPing(code: string, token: string, where: "answer" | "chat") {
  const last = useRef(0);
  return useCallback(() => {
    const now = Date.now();
    if (now - last.current < 1000) return;
    last.current = now;
    roomsApi.typing(code, where, token).catch(() => { /* a missed ping only hides the dots */ });
  }, [code, token, where]);
}

// ------------------------------------------------------------- token storage
// localStorage is per browser profile, which is why testing needs a normal and a private
// window. If storage is blocked we fall back to memory (lost on reload, but still works).
const memory = new Map<string, string>();
function readStore(key: string): string | null {
  try { return window.localStorage.getItem(key); } catch { return memory.get(key) ?? null; }
}
function writeStore(key: string, value: string | null) {
  try {
    if (value === null) window.localStorage.removeItem(key); else window.localStorage.setItem(key, value);
  } catch {
    if (value === null) memory.delete(key); else memory.set(key, value);
  }
}

export const cleanCode = (code: string) => code.replace(/[\s-]/g, "").toUpperCase();

export interface PlayerSession { token: string; playerId: number; name: string }
const playerKey = (code: string) => `cipherlab.room.${cleanCode(code)}`;

export function loadPlayer(code: string): PlayerSession | null {
  try {
    const raw = readStore(playerKey(code));
    const s = raw ? JSON.parse(raw) : null;
    return s && typeof s.token === "string" ? s : null;
  } catch {
    return null;
  }
}
export const savePlayer = (code: string, s: PlayerSession) => writeStore(playerKey(code), JSON.stringify(s));
export const forgetPlayer = (code: string) => writeStore(playerKey(code), null);

const TEACHER_KEY = "cipherlab.teacher";
let pendingTeacher: Promise<string> | null = null;
/** This browser's host token for Teach. Anyone can host: when logged in, the server ties
 *  hosting to the account (so rooms follow you to any device) and the token only matters
 *  for guests. The saved token is checked with the server each time a Teach page opens;
 *  if it is refused (the rooms database was reset, or it belongs to an account that has
 *  logged out) a new one replaces it. Concurrent callers (React StrictMode runs effects
 *  twice) share one request. */
export function teacherToken(): Promise<string> {
  if (!pendingTeacher) {
    pendingTeacher = (async () => {
      const saved = readStore(TEACHER_KEY);
      if (saved) {
        try {
          await roomsApi.mine(saved);
          return saved;
        } catch (e) {
          // Only a refused token is replaced; offline and other errors are reported as usual.
          if (!(e instanceof RoomError && e.status === 403)) throw e;
        }
      }
      const { teacherToken: token } = await roomsApi.teacher();
      writeStore(TEACHER_KEY, token);
      return token;
    })().finally(() => { pendingTeacher = null; });
  }
  return pendingTeacher;
}

/** teacherToken() for host screens: null while checking, then the token or an error. */
export function useTeacherToken(): { token: string | null; error: RoomError | null } {
  const [token, setToken] = useState<string | null>(null);
  const [error, setError] = useState<RoomError | null>(null);
  useEffect(() => {
    let live = true;
    teacherToken()
      .then((t) => { if (live) setToken(t); })
      .catch((e) => { if (live) setError(e instanceof RoomError ? e : new RoomError(OFFLINE, 0, "offline")); });
    return () => { live = false; };
  }, []);
  return { token, error };
}

// ------------------------------------------------------------------ polling
/** Poll the room state about once per second. Keeps the last good state while offline,
 *  and stops for good on a fatal answer (wrong code, removed player, wrong token). */
export function useRoomState(code: string, token: string | null) {
  const [state, setState] = useState<RoomState | null>(null);
  const [error, setError] = useState<RoomError | null>(null);
  const offset = useRef(0); // server clock minus browser clock
  const stopped = useRef(false);

  const refresh = useCallback(async () => {
    if (!token || stopped.current) return;
    try {
      const s = await roomsApi.state(code, token);
      offset.current = s.now - Date.now();
      setState(s); setError(null);
    } catch (e) {
      const err = e instanceof RoomError ? e : new RoomError(OFFLINE, 0, "offline");
      if (err.fatal) stopped.current = true;
      setError(err);
    }
  }, [code, token]);

  useEffect(() => {
    stopped.current = false;
    setState(null); setError(null);
    let alive = true;
    let timer: number | undefined;
    const loop = async () => {
      await refresh();
      if (alive && !stopped.current) timer = window.setTimeout(loop, 1000);
    };
    loop();
    return () => { alive = false; window.clearTimeout(timer); };
  }, [refresh]);

  /** Current time on the server's clock (for countdowns). */
  const serverNow = useCallback(() => Date.now() + offset.current, []);
  return { state, error, refresh, serverNow };
}

/** Re-render every `ms` milliseconds (for timers). */
export function useTick(ms = 250) {
  const [, setN] = useState(0);
  useEffect(() => {
    const t = window.setInterval(() => setN((n) => n + 1), ms);
    return () => window.clearInterval(t);
  }, [ms]);
}

export const clock = (ms: number) => {
  const total = Math.max(0, Math.ceil(ms / 1000));
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")}`;
};
export const secs = (ms: number) => `${(ms / 1000).toFixed(1)} s`;
