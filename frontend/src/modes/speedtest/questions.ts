// Pure logic for the Speed Test (no React), so it is easy to read and to test.
import type { Step } from "../../core/types";

export const WORDS = [
  "CAT", "DOG", "SUN", "KEY", "MAP", "BOX", "RED", "SEA", "CODE", "LOCK",
  "BOOK", "MOON", "STAR", "TREE", "FISH", "BIRD", "RAIN", "SNOW", "FIRE", "GOLD",
  "WORD", "LAMP", "DESK", "ROAD", "SHIP", "KING", "WOLF", "SAFE", "PATH", "GATE",
  "PLAN", "TIME", "NOTE", "CHAIR", "HOUSE", "APPLE", "RIVER", "CLOUD", "STONE", "LIGHT",
  "PAPER", "MUSIC", "TRAIN", "PLANT", "SMILE", "QUIET", "BRAVE", "SECRET", "CIPHER", "SIGNAL",
];

export interface Question {
  cipherId: string;
  cipherName: string;
  kind: "step" | "final";
  word: string;
  keyText: string;
  prompt: string;       // what the student is asked
  stepInput?: string;   // for step questions: what went into the step
  hint?: string;        // formula with the answer hidden
  answer: string;       // expected answer, shown after answering
}

export interface Answered { question: Question; given: string; correct: boolean; timeMs: number }

export const pick = <T,>(items: T[], rnd: () => number = Math.random): T =>
  items[Math.floor(rnd() * items.length)];

/** Show a raw key in a readable way: {a: 5, b: 8} -> "a = 5, b = 8". */
export function formatKey(key: unknown): string {
  if (typeof key === "string" || typeof key === "number") return String(key);
  if (key && typeof key === "object" && !Array.isArray(key)) {
    return Object.entries(key as Record<string, unknown>)
      .map(([k, v]) => `${k} = ${typeof v === "object" ? JSON.stringify(v) : String(v)}`)
      .join(", ");
  }
  return JSON.stringify(key);
}

/** Hide the result part of a step formula so it shows the method, not the answer.
 *  "C = (5 x 7 + 8) mod 26 = 43 mod 26 = 17 -> R"  ->  "C = (5 x 7 + 8) mod 26 = ?"
 *  "(7 + 3) mod 26 = 10 -> K"                       ->  "(7 + 3) mod 26 = ?"
 *  "H -> I"                                          ->  "H -> ?"                     */
export function maskFormula(formula?: string | null): string | undefined {
  if (!formula) return undefined;
  if (formula.includes("=")) {
    const parts = formula.split("=");
    const labelled = /^\s*[A-Za-z][\w^\-]*\s*$/.test(parts[0]) && parts.length > 2;
    const kept = labelled ? `${parts[0]}=${parts[1]}` : parts[0];
    return `${kept.trimEnd()} = ?`;
  }
  const arrow = formula.lastIndexOf("->");
  if (arrow > 0) return `${formula.slice(0, arrow).trimEnd()} -> ?`;
  return undefined;
}

/** Compare answers ignoring upper/lower case and spaces before or after the answer.
 *  Everything inside the answer must match: " cat " == "CAT", but "C A T" != "CAT". */
export const normalize = (s: string) => s.trim().toUpperCase();

/** Turn one encrypt result into a question: ask for one quizzable step or for the
 *  final ciphertext (50/50 when the cipher has quizzable steps). */
export function buildQuestion(
  cipher: { id: string; name: string }, word: string, key: unknown,
  output: string, steps: Step[], rnd: () => number = Math.random,
): Question {
  const keyText = formatKey(key);
  const quizzable = steps.filter((s) => s.quizzable && normalize(s.output) !== "");
  const base = { cipherId: cipher.id, cipherName: cipher.name, word, keyText };
  if (quizzable.length > 0 && rnd() < 0.5) {
    const s = pick(quizzable, rnd);
    return { ...base, kind: "step", prompt: `${s.title}: what is the result of this step?`,
      stepInput: s.input, hint: maskFormula(s.formula), answer: s.output };
  }
  return { ...base, kind: "final", prompt: `Encrypt the word ${word}. What is the ciphertext?`,
    hint: quizzable.length ? maskFormula(quizzable[0].formula) : undefined, answer: output };
}

export function check(q: Question, given: string): boolean {
  return normalize(given) !== "" && normalize(given) === normalize(q.answer);
}

/** One attempt per cipher, so the dashboard can show accuracy per cipher. */
export function attemptsPerCipher(answers: Answered[]) {
  const byCipher = new Map<string, { correct: number; total: number; timeMs: number }>();
  for (const a of answers) {
    const row = byCipher.get(a.question.cipherId) ?? { correct: 0, total: 0, timeMs: 0 };
    row.total += 1;
    row.correct += a.correct ? 1 : 0;
    row.timeMs += a.timeMs;
    byCipher.set(a.question.cipherId, row);
  }
  return [...byCipher.entries()].map(([cipherId, r]) => ({ mode: "speedtest" as const, cipherId, ...r }));
}

export function summarize(answers: Answered[]) {
  const total = answers.length;
  const correct = answers.filter((a) => a.correct).length;
  const timeMs = answers.reduce((t, a) => t + a.timeMs, 0);
  return { total, correct, timeMs,
    accuracy: total ? Math.round((100 * correct) / total) : 0,
    avgMs: total ? Math.round(timeMs / total) : 0 };
}

export const seconds = (ms: number) => `${(ms / 1000).toFixed(1)} s`;
