import { useState } from "react";
import { randomKey } from "../../core/api";
import type { KeyInputProps } from "../../core/types";

const ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";

/** Live check of a typed key. Mirrors the backend rule: 26 letters, each once;
 *  lower case and spaces are fine. Returns null when the key is valid. */
export function keyProblem(key: string): string | null {
  const cleaned = key.replace(/\s+/g, "").toUpperCase();
  if (cleaned === "") return "Type 26 letters, each used once, or press Random key.";
  const bad = [...new Set([...cleaned].filter((ch) => !ALPHABET.includes(ch)))];
  if (bad.length) return `Only letters A-Z are allowed. Remove: ${bad.join(" ")}`;
  const repeated = [...new Set([...cleaned].filter((ch, i) => cleaned.indexOf(ch) !== i))];
  const missing = [...ALPHABET].filter((ch) => !cleaned.includes(ch));
  const parts: string[] = [];
  if (repeated.length) parts.push(`used twice: ${repeated.join(" ")}`);
  if (missing.length) parts.push(`not used yet: ${missing.join(" ")}`);
  return parts.length ? parts.join(" · ") : null;
}

export default function KeyInput({ value, onChange }: KeyInputProps) {
  const key = typeof value === "string" ? value : "";
  const [loading, setLoading] = useState(false);
  const [fetchError, setFetchError] = useState<string>();

  const count = key.replace(/\s+/g, "").length;
  const problem = keyProblem(key);
  // still typing (only letters missing) -> muted; a real mistake (bad char, repeat, too long) -> error
  const isMistake = !!problem && (count > 26 || /^(Only|used twice)/.test(problem));

  async function pickRandom() {
    setLoading(true);
    try {
      const res = await randomKey("mono");
      onChange(res.key);
      setFetchError(undefined);
    } catch {
      setFetchError("Could not get a random key: the server is not reachable.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div className="row">
        <label className="row" style={{ flex: 1 }}>
          Cipher alphabet
          <input
            className="mono"
            style={{ flex: 1, minWidth: 260, letterSpacing: 2 }}
            maxLength={60}
            spellCheck={false}
            autoComplete="off"
            placeholder="26 letters, each used once"
            value={key}
            onChange={(e) => onChange(e.target.value.toUpperCase())}
          />
        </label>
        <button type="button" onClick={pickRandom} disabled={loading}>
          {loading ? "Loading..." : "Random key"}
        </button>
      </div>
      <p className="muted" style={{ margin: "6px 0 0" }}>
        {count} / 26 characters. The key is the cipher alphabet: its 1st letter replaces A, its 2nd
        replaces B, and so on. Lower case and spaces are fine.
      </p>
      {problem
        ? <p className={isMistake ? "error" : "muted"} style={{ margin: "4px 0 0" }}>{problem}</p>
        : <p style={{ margin: "4px 0 0", color: "var(--ok)" }}>Valid key: every letter is used exactly once.</p>}
      {fetchError && <p className="error" style={{ margin: "4px 0 0" }}>{fetchError}</p>}
    </div>
  );
}
