import { useState } from "react";
import { randomKey } from "../../core/api";
import type { KeyInputProps } from "../../core/types";

const ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";

export default function KeyInput({ value, onChange }: KeyInputProps) {
  const key = typeof value === "string" ? value : "";
  const [loading, setLoading] = useState(false);

  const letters = key.toUpperCase().replace(/[^A-Z]/g, "");
  const missing = [...ALPHABET].filter((ch) => !letters.includes(ch));

  async function pickRandom() {
    setLoading(true);
    try {
      const res = await randomKey("mono");
      onChange(res.key);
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
            maxLength={40}
            spellCheck={false}
            placeholder="26 letters, each used once"
            value={key}
            onChange={(e) => onChange(e.target.value.toUpperCase())}
          />
        </label>
        <button onClick={pickRandom} disabled={loading}>Random key</button>
      </div>
      <p className="muted" style={{ margin: "6px 0 0" }}>
        {letters.length} / 26 letters
        {missing.length > 0 && missing.length < 26 && <> &middot; not used yet: {missing.join(" ")}</>}
      </p>
    </div>
  );
}
