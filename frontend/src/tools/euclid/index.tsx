import { useState, type FormEvent } from "react";
import { post } from "../../core/api";
import StepViewer from "../../core/StepViewer";
import type { ApiError, PageEntry, Step } from "../../core/types";

type Row = { q: number | null; r: number; s: number; t: number };
type Result = { ok: true; a: number; m: number; reduced: number; gcd: number; x: number; y: number; inverse: number | null; message: string; rows: Row[]; steps: Step[] };
const EXAMPLES = [[17, 3120], [15, 26], [13, 26]];

function Euclid() {
  const [a, setA] = useState("15");
  const [m, setM] = useState("26");
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function run(av: string, mv: string) {
    setBusy(true); setError(""); setResult(null);
    try {
      const res = await post<Result | ApiError>("/tools/euclid", { a: Number(av), m: Number(mv) });
      if (!res.ok) setError(res.error); else setResult(res);
    } catch { setError("Cannot reach the calculator. Check that the Flask backend is running."); }
    finally { setBusy(false); }
  }
  function submit(e: FormEvent) { e.preventDefault(); run(a, m); }
  return <div className="guide">
    <div className="eyebrow">NUMBER THEORY / THE KEY BEHIND THE KEY</div>
    <h1>Extended Euclid</h1>
    <p className="muted">Find the inverse of an integer modulo another integer. This is the arithmetic used to undo Affine multipliers and Hill determinants.</p>
    <form className="card" onSubmit={submit}>
      <h2>Find a modular inverse</h2>
      <div className="row">
        <label>Integer a <input aria-label="Integer a" type="number" required step={1} min={-1e12} max={1e12} value={a} onChange={e => setA(e.target.value)} /></label>
        <label>Modulus m <input aria-label="Modulus m" type="number" required step={1} min={2} max={1e12} value={m} onChange={e => setM(e.target.value)} /></label>
        <button className="primary" disabled={busy}>{busy ? "Calculating…" : "Find inverse"}</button>
      </div>
      <div className="row example-row"><span className="muted">Examples:</span>{EXAMPLES.map(([x, y]) => <button type="button" key={`${x}-${y}`} onClick={() => { setA(String(x)); setM(String(y)); run(String(x), String(y)); }}>{x} mod {y}</button>)}</div>
      {error && <p className="error" role="alert">{error}</p>}
    </form>
    <div aria-live="polite">{result && <>
      <section className={`card euclid-result ${result.inverse === null ? "no-inverse" : "has-inverse"}`}>
        <div className="eyebrow">RESULT</div>
        <h2>{result.inverse === null ? "No modular inverse" : `Inverse: ${result.inverse}`}</h2>
        <p>{result.message}</p>
        <p className="mono">{result.a} × ({result.x}) + {result.m} × ({result.y}) = {result.gcd}</p>
        {result.a !== result.reduced && <p className="muted">The table starts from {result.a} mod {result.m} = {result.reduced}.</p>}
      </section>
      <div className="section-heading"><div><h2>Follow the Euclidean table</h2><p className="muted">One step per row. Every row keeps r = {result.reduced} × s + {result.m} × t; the last non-zero remainder is the gcd.</p></div><span className="pill">{result.steps.length} rows</span></div>
      <StepViewer steps={result.steps} />
      <details className="card"><summary>Show the whole table</summary><div className="guide-table"><table><thead><tr><th scope="col">Row</th><th scope="col">Quotient q</th><th scope="col">Remainder r</th><th scope="col">Coefficient s</th><th scope="col">Coefficient t</th></tr></thead><tbody>{result.rows.map((row, i) => <tr key={i}><td>{i + 1}</td>{[row.q ?? "—", row.r, row.s, row.t].map((value, j) => <td key={j}>{value}</td>)}</tr>)}</tbody></table></div></details>
    </>}</div>
  </div>;
}
const page: PageEntry = { path: "/euclid", label: "Extended Euclid", Component: Euclid, order: 50 };
export default page;
