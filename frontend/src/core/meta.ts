import type { IconName } from "./Icons";

// Display-only metadata for the shell (icons, levels, worked examples). Ciphers and
// pages without an entry still work: they fall back to generic values.
export type Level = "Beginner" | "Intermediate" | "Advanced";

export const cipherMeta: Record<string, { icon: IconName; category: string; level: Level; example?: { from: string; to: string; key: string } }> = {
  caesar: { icon: "caesar", category: "Letter shift", level: "Beginner", example: { from: "HELLO", to: "KHOOR", key: "shift 3" } },
  mono: { icon: "mono", category: "Substitution", level: "Beginner", example: { from: "HELLO", to: "ITSSG", key: "QWERTY…" } },
  affine: { icon: "affine", category: "Modular arithmetic", level: "Intermediate", example: { from: "HELLO", to: "RCLLA", key: "a=5, b=8" } },
  vigenere: { icon: "vigenere", category: "Repeating keyword", level: "Intermediate", example: { from: "HELLO", to: "RIJVS", key: "key KEY" } },
  playfair: { icon: "playfair", category: "Letter pairs", level: "Advanced", example: { from: "HELLO", to: "CFSUPM", key: "MONARCHY" } },
  hill: { icon: "hill", category: "Matrix multiplication", level: "Advanced", example: { from: "HELP", to: "HIAT", key: "[[3,3],[2,5]]" } },
};

export const levels: { level: Level; className: string; note: string }[] = [
  { level: "Beginner", className: "lvl-beginner", note: "swap letters" },
  { level: "Intermediate", className: "lvl-intermediate", note: "add arithmetic" },
  { level: "Advanced", className: "lvl-advanced", note: "pairs and matrices" },
];

export const levelClass = (level?: Level) => levels.find(l => l.level === level)?.className ?? "lvl-beginner";

export const pageMeta: Record<string, { icon: IconName; text: string; tag: string }> = {
  "/practice": { icon: "practice", text: "Predict each step of a cipher, with hints and a review of missed steps.", tag: "STEP BY STEP" },
  "/speedtest": { icon: "timer", text: "Timed questions with random keys across the ciphers you pick.", tag: "AGAINST THE CLOCK" },
  "/dashboard": { icon: "chart", text: "Your accuracy and speed per cipher, and what to practise next.", tag: "PROGRESS" },
  "/euclid": { icon: "divide", text: "Modular inverses with the full Extended Euclid table.", tag: "TOOL" },
  "/birthday": { icon: "hash", text: "Find collisions in truncated SHA-256 fingerprints.", tag: "LAB" },
  "/play": { icon: "users", text: "Join a classroom room or challenge a friend to a duel.", tag: "MULTIPLAYER" },
  "/teach": { icon: "school", text: "Host a live competition or build a printable assignment.", tag: "CLASSROOM" },
  "/guide": { icon: "help", text: "How to use every part of CipherLab.", tag: "HELP" },
};

export const cipherOrder = ["caesar", "mono", "affine", "vigenere", "playfair", "hill"];
export const cleanName = (name: string) => name.replace(" (demo)", "");
