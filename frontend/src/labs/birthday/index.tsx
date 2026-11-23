import { useState } from "react";
import { post } from "../../core/api";
import type { ApiError, PageEntry } from "../../core/types";

type Sample = { attempt: number; message: string; fingerprint: string };
type Result = { ok: true; found: boolean; attempts: number; unique: number; bits: number; space: number; approximate50: number; probabilityApprox: number; samples: Sample[]; collision: { first: Sample; second: Sample } | null };
function Birthday() {
  const [bits, setBits] = useState(12);
  const [limit, setLimit] = useState(5000);
  const [prefix, setPrefix] = useState("MISSION");
  const [result, setResult] = useState<Result | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function run(e: React.FormEvent) {
    e.preventDefault(); setBusy(true); setError(""); setResult(null);
    try { const res = await post<Result | ApiError>("/labs/birthday/attack", { bits, maxAttempts: limit, prefix }); if (!res.ok) setError(res.error); else setResult(res); }
    catch { setError("Cannot reach the lab. Check that the Flask backend is running."); }
    finally { setBusy(false); }
  }
  return <div className="guide"><div className="eyebrow">EXTRA LAB / COLLISION HUNT</div><h1>The birthday attack</h1><p className="muted">How many messages does it take for two fingerprints to match? Hunt for a collision and discover why pairs matter.</p>
    <div className="guide-grid"><form className="card" onSubmit={run}><h2>Set up your experiment</h2><p className="muted">We hash unique messages with SHA-256 and keep only the first few bits. Smaller fingerprints collide faster.</p><div className="lab-fields"><label>Fingerprint size<select value={bits} disabled={busy} onChange={e => setBits(Number(e.target.value))}>{[4, 8, 12, 16, 20, 24].map(n => <option key={n} value={n}>{n} bits ({(2 ** n).toLocaleString()} possibilities)</option>)}</select></label><label>Maximum attempts<input type="number" min={2} max={20000} required value={limit} disabled={busy} onChange={e => setLimit(Number(e.target.value))} /></label><label>Message prefix<input maxLength={60} required value={prefix} disabled={busy} onChange={e => setPrefix(e.target.value)} /></label></div><p className="guide-tip">About {Math.ceil(Math.sqrt(2 * 2 ** bits * Math.log(2))).toLocaleString()} samples gives a 50% collision chance under the uniform model. This is an estimate, not a guarantee.</p><button className="primary" disabled={busy}>{busy ? "Searching fingerprints…" : "Hunt for a collision"}</button>{error && <p className="error" role="alert">{error}</p>}</form>
    <div className="card"><h2>Why it works</h2><p>In a group of 23 people, the chance that any two share a birthday is about 50% (using 365 equally likely birthdays). You compare every pair, rather than searching for one particular birthday.</p><p>The same idea applies to a hash with N possible fingerprints: a collision often appears after roughly √N samples, well before N samples.</p><div className="mono">P(collision) ≈ 1 − exp(−n(n−1)/(2N))</div><p className="guide-tip">This is a hash collision demonstration, not a classical cipher or a decryption technique. Matching truncated fingerprints does not mean the full SHA-256 hashes match. It does not break your cipher messages.</p></div></div>
    <div aria-live="polite">{result && <section className="card"><div className="eyebrow">EXPERIMENT RESULT / {result.bits} BITS</div><h2>{result.found ? "Collision found!" : "No collision this time"}</h2><p>{result.attempts.toLocaleString()} messages checked · {result.unique.toLocaleString()} distinct fingerprints stored · {result.space.toLocaleString()} possible fingerprints.</p><p className="muted">Approximate chance of at least one collision in a fixed run of {result.attempts.toLocaleString()} samples: {(result.probabilityApprox * 100).toFixed(1)}%. Each experiment uses a fresh random suffix in its message names; your result will vary.</p>{result.collision ? <div className="collision-pair">{[result.collision.first, result.collision.second].map((s, i) => <div className="card" key={s.attempt}><h3>{i === 0 ? "First message" : "Matching message"} · attempt {s.attempt}</h3><p className="mono">{s.message}</p><span className="muted">First {result.bits} hash bits</span><p className="mono fingerprint">{s.fingerprint}</p></div>)}</div> : <p>Try another run, increase the attempt limit, or choose fewer bits. A finite search can finish without finding a pair.</p>}<details className="guide-faq"><summary>Inspect the first {result.samples.length} samples</summary><div className="guide-table"><table><thead><tr><th>Attempt</th><th>Message</th><th>Truncated hash (binary)</th></tr></thead><tbody>{result.samples.map(s => <tr key={s.attempt}><td>{s.attempt}</td><td className="mono">{s.message}</td><td className="mono">{s.fingerprint}</td></tr>)}</tbody></table></div></details></section>}</div>
  </div>;
}
const page: PageEntry = { path: "/birthday", label: "Birthday attack", Component: Birthday, order: 40 };
export default page;
