import { type FormEvent, useState } from "react";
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
  solving?: string[];
  candidates: Candidate[];
  message: string;
  warnings?: string[];
  keysTried: number;
}

const EXAMPLE =
  "Every student in the network security course meets the affine cipher early in the term. " +
  "The cipher takes each letter, turns it into a number, multiplies it by a secret value, adds " +
  "another secret value, and then reduces the result modulo twenty six. It seems secure at first, " +
  "yet the attacker only needs the letter frequencies of the ciphertext to recover the key.";

const OFFLINE = "Could not reach the server. Is Flask running (flask --app app run)?";
const letterBox = { width: 48, textAlign: "center" as const, textTransform: "uppercase" as const };

/** Client-side check of the two assumed letters, so the student sees the problem at once. */
function letterProblem(first: string, second: string): string | null {
  if (!/^[A-Z]$/.test(first) || !/^[A-Z]$/.test(second)) return "Enter one letter A-Z in each box.";
  if (first === second) return `You entered ${first} twice. Pick two different letters, for example E and T.`;
  return null;
}

export default function Crack() {
  const [text, setText] = useState("");
  const [first, setFirst] = useState("E");
  const [second, setSecond] = useState("T");
  const [result, setResult] = useState<CrackResult | null>(null);
  const [error, setError] = useState<string>();
  const [busy, setBusy] = useState(false);

  async function run(t = text, f = first, s = second) {
    const problem = letterProblem(f, s);
    if (problem) { setError(problem); setResult(null); return; }
    if (t.trim() === "") { setError("Paste a ciphertext first."); setResult(null); return; }
    setBusy(true);
    try {
      const res = await post<CrackResult | ApiError>("/ciphers/affine/crack", { text: t, first: f, second: s });
      if (!res.ok) { setError(res.error); setResult(null); return; }
      setError(undefined); setResult(res);
    } catch {
      setError(OFFLINE); setResult(null);
    } finally {
      setBusy(false);
    }
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!busy) run();
  }

  function swap() {
    setFirst(second); setSecond(first);
    run(text, second, first);
  }

  async function loadExample() {
    setBusy(true);
    try {
      const { key } = await randomKey("affine");
      const res = await encrypt("affine", EXAMPLE, key);
      if (!res.ok) { setError(res.error); return; }
      setText(res.output); setResult(null); setError(undefined);
    } catch {
      setError(OFFLINE);
    } finally {
      setBusy(false);
    }
  }

  const freqs = result?.frequencies ?? [];
  const maxCount = freqs.length ? freqs[0].count : 1;

  return (
    <div>
      <form className="card" onSubmit={onSubmit}>
        <h3>Crack an affine ciphertext</h3>
        <p className="muted">
          Paste a ciphertext. We count its letters and assume the two most frequent ones are the
          encryptions of the two plaintext letters you choose. In English these are usually E and T,
          but you can try any two different letters. That gives two equations, which we solve, and
          we also test all 312 valid keys against them.
        </p>
        <textarea value={text} placeholder="Paste ciphertext here (longer is better: 100+ letters)"
          onChange={(e) => setText(e.target.value)} />
        <div className="row" style={{ marginTop: 8 }}>
          <label className="row">Most frequent is plaintext
            <input style={letterBox} maxLength={1} value={first} aria-label="First assumed letter"
              onChange={(e) => setFirst(e.target.value.toUpperCase().trim())} />
          </label>
          <label className="row">Second is plaintext
            <input style={letterBox} maxLength={1} value={second} aria-label="Second assumed letter"
              onChange={(e) => setSecond(e.target.value.toUpperCase().trim())} />
          </label>
          <button type="submit" className="primary" disabled={busy}>{busy ? "Working..." : "Crack"}</button>
          <button type="button" onClick={swap} disabled={busy}>Swap letters</button>
          <button type="button" onClick={loadExample} disabled={busy}>Load an example</button>
        </div>
        <p className="muted" style={{ marginBottom: 0 }}>Tip: press Enter in a letter box to crack.</p>
        {error && <p className="error">{error}</p>}
      </form>

      {result && (
        <>
          {result.warnings && result.warnings.length > 0 && (
            <div className="card" style={{ borderColor: "var(--error)" }}>
              <h3 style={{ marginTop: 0 }}>Be careful</h3>
              {result.warnings.map((w) => <p key={w} style={{ marginBottom: 0 }}>{w}</p>)}
            </div>
          )}
          <div className="cols">
            <div className="card">
              <h3>1. Letter frequencies</h3>
              <p className="muted">{result.totalLetters} letters counted. The two most frequent are highlighted.</p>
              <table style={{ borderCollapse: "collapse", width: "100%" }}>
                <tbody>
                  {freqs.slice(0, 10).map((f, i) => (
                    <tr key={f.letter} style={{ fontWeight: i < 2 ? 700 : 400 }}>
                      <td style={{ width: 28 }} className="mono">{f.letter}</td>
                      <td style={{ padding: "2px 8px" }}>
                        <div style={{ height: 12, borderRadius: 3, width: `${(100 * f.count) / maxCount}%`,
                          background: i < 2 ? "var(--accent)" : "var(--muted)" }} />
                      </td>
                      <td style={{ width: 90, textAlign: "right" }} className="muted">{f.count} ({f.percent}%)</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {freqs.length > 10 && <p className="muted">Top 10 of {freqs.length} letters shown.</p>}
            </div>
            <div className="card">
              <h3>2. Equations</h3>
              <p>
                Assume <span className="mono">{result.assumed[0]}</span> &rarr; <span className="mono">{result.observed[0]}</span>{" "}
                and <span className="mono">{result.assumed[1]}</span> &rarr; <span className="mono">{result.observed[1]}</span>.
                Since C = (a &times; P + b) mod 26:
              </p>
              {result.equations.map((eq) => <p key={eq}><span className="mono">{eq}</span></p>)}
              {result.solving && result.solving.length > 0 && (
                <>
                  <p className="muted" style={{ marginBottom: 4 }}>Solving it:</p>
                  <ol style={{ marginTop: 0, paddingLeft: 20 }}>
                    {result.solving.map((line) => <li key={line}>{line}</li>)}
                  </ol>
                </>
              )}
            </div>
          </div>

          <div className="card">
            <h3>3. Candidate keys</h3>
            <p>{result.message}</p>
            {result.candidates.length === 0 ? (
              <button type="button" className="primary" onClick={swap} disabled={busy}>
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
