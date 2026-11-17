import { useState } from "react";
import { encrypt, post, randomKey } from "../../core/api";
import type { ApiError } from "../../core/types";

interface Candidate { a: number; b: number; aInverse: number; preview: string }
interface CrackResult {
  ok: true;
  totalLetters: number;
  frequencies: { letter: string; count: number; percent: number }[];
  assumed: [string, string];
  observed: [string, string];
  equations: string[];
  candidates: Candidate[];
  message: string;
  keysTried: number;
}

const EXAMPLE =
  "Every student in the network security course meets the affine cipher early in the term. " +
  "The cipher takes each letter, turns it into a number, multiplies it by a secret value, adds " +
  "another secret value, and then reduces the result modulo twenty six. It seems secure at first, " +
  "yet the attacker only needs the letter frequencies of the ciphertext to recover the key.";

const letterBox = { width: 48, textAlign: "center" as const, textTransform: "uppercase" as const };

export default function Crack() {
  const [text, setText] = useState("");
  const [first, setFirst] = useState("E");
  const [second, setSecond] = useState("T");
  const [result, setResult] = useState<CrackResult | null>(null);
  const [error, setError] = useState<string>();
  const [busy, setBusy] = useState(false);

  async function run(t = text, f = first, s = second) {
    setBusy(true);
    try {
      const res = await post<CrackResult | ApiError>("/ciphers/affine/crack", { text: t, first: f, second: s });
      if (!res.ok) { setError(res.error); setResult(null); return; }
      setError(undefined); setResult(res);
    } catch {
      setError("Could not reach the server. Is Flask running?");
    } finally {
      setBusy(false);
    }
  }

  function swap() {
    setFirst(second); setSecond(first);
    run(text, second, first);
  }

  async function loadExample() {
    const { key } = await randomKey("affine");
    const res = await encrypt("affine", EXAMPLE, key);
    if (res.ok) { setText(res.output); setResult(null); setError(undefined); }
  }

  const maxCount = result ? result.frequencies[0].count : 1;

  return (
    <div>
      <div className="card">
        <h3>Crack an affine ciphertext</h3>
        <p className="muted">
          Paste a ciphertext. We count its letters and assume the two most frequent ones are the
          encryptions of the two plaintext letters you choose (E and T are the most common in English).
          That gives two equations; we test all 312 valid keys against them.
        </p>
        <textarea value={text} placeholder="Paste ciphertext here (longer is better)"
          onChange={(e) => setText(e.target.value)} />
        <div className="row" style={{ marginTop: 8 }}>
          <label className="row">Most frequent is plaintext
            <input style={letterBox} maxLength={1} value={first} onChange={(e) => setFirst(e.target.value.toUpperCase())} />
          </label>
          <label className="row">Second is plaintext
            <input style={letterBox} maxLength={1} value={second} onChange={(e) => setSecond(e.target.value.toUpperCase())} />
          </label>
          <button className="primary" disabled={busy} onClick={() => run()}>Crack</button>
          <button onClick={swap} disabled={busy}>Swap letters</button>
          <button onClick={loadExample}>Load an example</button>
        </div>
        {error && <p className="error">{error}</p>}
      </div>

      {result && (
        <>
          <div className="cols">
            <div className="card">
              <h3>1. Letter frequencies</h3>
              <p className="muted">{result.totalLetters} letters counted.</p>
              <table style={{ borderCollapse: "collapse", width: "100%" }}>
                <tbody>
                  {result.frequencies.slice(0, 10).map((f, i) => (
                    <tr key={f.letter} style={{ fontWeight: i < 2 ? 700 : 400 }}>
                      <td style={{ width: 28 }} className="mono">{f.letter}</td>
                      <td style={{ padding: "2px 8px" }}>
                        <div style={{ height: 12, borderRadius: 3, width: `${(100 * f.count) / maxCount}%`,
                          background: i < 2 ? "var(--accent)" : "var(--border)" }} />
                      </td>
                      <td style={{ width: 90, textAlign: "right" }} className="muted">{f.count} ({f.percent}%)</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {result.frequencies.length > 10 && <p className="muted">Top 10 of {result.frequencies.length} letters shown.</p>}
            </div>
            <div className="card">
              <h3>2. Equations</h3>
              <p>
                Assume <span className="mono">{result.assumed[0]}</span> &rarr; <span className="mono">{result.observed[0]}</span>{" "}
                and <span className="mono">{result.assumed[1]}</span> &rarr; <span className="mono">{result.observed[1]}</span>.
                Since C = (a &times; P + b) mod 26:
              </p>
              {result.equations.map((eq) => <p key={eq}><span className="mono">{eq}</span></p>)}
            </div>
          </div>

          <div className="card">
            <h3>3. Candidate keys</h3>
            <p>{result.message}</p>
            {result.candidates.length === 0 ? (
              <button className="primary" onClick={swap}>
                Swap: try {result.assumed[1]} first and {result.assumed[0]} second
              </button>
            ) : result.candidates.map((c) => (
              <div key={`${c.a}-${c.b}`} className="card" style={{ marginBottom: 8 }}>
                <div className="row">
                  <strong>a = {c.a}, b = {c.b}</strong>
                  <span className="muted">a<sup>-1</sup> = {c.aInverse}</span>
                  <span className="mono">P = {c.aInverse} &times; (C - {c.b}) mod 26</span>
                </div>
                <p className="mono" style={{ whiteSpace: "pre-wrap", display: "block", marginBottom: 0 }}>{c.preview}</p>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
