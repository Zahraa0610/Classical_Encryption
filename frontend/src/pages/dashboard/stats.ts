// Pure statistics for the Dashboard (no React), so it is easy to read and to test.
import type { Attempt } from "../../core/types";

export interface CipherStats {
  cipherId: string;
  attempts: number;          // number of saved attempts (practice + speed test)
  correct: number;           // questions answered correctly
  total: number;             // questions answered
  accuracy: number | null;   // 0-100, null when no questions answered
  speedTests: number;
  bestMsPerQuestion: number | null;   // fastest speed-test average time per question
  latestMsPerQuestion: number | null; // most recent speed-test average time per question
}

const num = (v: unknown) => (typeof v === "number" && isFinite(v) ? v : Number(v) || 0);

export function statsByCipher(attempts: Attempt[]): CipherStats[] {
  const map = new Map<string, CipherStats>();
  for (const a of attempts) {           // the API returns attempts oldest first
    if (!a.cipherId) continue;
    const s = map.get(a.cipherId) ?? {
      cipherId: a.cipherId, attempts: 0, correct: 0, total: 0, accuracy: null,
      speedTests: 0, bestMsPerQuestion: null, latestMsPerQuestion: null,
    };
    const total = num(a.total);
    s.attempts += 1;
    s.correct += num(a.correct);
    s.total += total;
    if (a.mode === "speedtest" && total > 0) {
      const perQ = Math.round(num(a.timeMs) / total);
      s.speedTests += 1;
      s.latestMsPerQuestion = perQ;
      s.bestMsPerQuestion = s.bestMsPerQuestion === null ? perQ : Math.min(s.bestMsPerQuestion, perQ);
    }
    s.accuracy = s.total > 0 ? Math.round((100 * s.correct) / s.total) : null;
    map.set(a.cipherId, s);
  }
  return [...map.values()].sort((x, y) => x.cipherId.localeCompare(y.cipherId));
}

export const MIN_QUESTIONS = 3; // need a few answers before calling a cipher "weak"

/** Lowest accuracy among ciphers with enough answers; ties -> fewer questions answered. */
export function weakestCipher(stats: CipherStats[]): CipherStats | null {
  const candidates = stats.filter((s) => s.accuracy !== null && s.total >= MIN_QUESTIONS);
  if (candidates.length === 0) return null;
  return candidates.reduce((w, s) =>
    s.accuracy! < w.accuracy! || (s.accuracy === w.accuracy && s.total < w.total) ? s : w);
}

export function overall(attempts: Attempt[]) {
  const correct = attempts.reduce((t, a) => t + num(a.correct), 0);
  const total = attempts.reduce((t, a) => t + num(a.total), 0);
  return { attempts: attempts.length, correct, total,
    accuracy: total > 0 ? Math.round((100 * correct) / total) : null };
}

export const fmtSeconds = (ms: number | null) => (ms === null ? "-" : `${(ms / 1000).toFixed(1)} s`);
