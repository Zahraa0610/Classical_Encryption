import { useState } from "react";
import { post } from "../../core/api";
import type { ApiError, PageEntry } from "../../core/types";
type Result = { ok: true; a: number; modulus: number; reduced: number; gcd: number; x: number; y: number; inverse: number | null; rows: { q: number | null; r: number; s: number; t: number }[] };
function Euclid() {
  const [a, setA] = useState(15);
  const [modulus, setModulus] = useState(26);
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function run(e: React.FormEvent) {
    e.preventDefault(); setBusy(true); setError(""); setResult(null);
    try { const res = await post<Result | ApiError>("/tools/euclid/inverse", { a, modulus }); if (!res.ok) setError(res.error); else setResult(res); }
    catch { setError("Cannot reach the calculator. Check that the Flask backend is running."); }
    finally { setBusy(false); }
  }
  return <div className="guide"><div className="eyebrow">NUMBER THEORY / THE KEY BEHIND THE KEY</div><h1>Extended Euclid</h1><p className="muted">Find the inverse of an integer modulo another integer. This is the arithmetic used to undo Affine multipliers and Hill determinants.</p><form className="card" onSubmit={run}><h2>Find a modular inverse</h2><div className="row"><label>Integer a <input aria-label="Integer a" type="number" required step={1} min={-1e12} max={1e12} value={a} onChange={e => setA(Number(e.target.value))} /></label><label>Modulus m <input aria-label="Modulus m" type="number" required step={1} min={2} max={1e12} value={modulus} onChange={e => setModulus(Number(e.target.value))} /></label><button className="primary" disabled={busy}>{busy ? "Calculating…" : "Find inverse"}</button></div><p className="guide-tip">Try a = 15 and m = 26: the inverse is 7 because 15 × 7 mod 26 = 1. Try a = 13 to see why some integers have no inverse.</p>{error && <p className="error" role="alert">{error}</p>}</form><div aria-live="polite">{result && <section className="card"><div className="eyebrow">CALCULATION COMPLETE</div><h2>{result.inverse === null ? "No modular inverse exists" : `Inverse: ${result.inverse}`}</h2><p>gcd({result.a}, {result.modulus}) = {result.gcd}. {result.gcd === 1 ? "The numbers are coprime, so an inverse exists." : "An inverse exists only when the greatest common divisor is 1."}</p>{result.inverse !== null && <p className="mono">{result.a} × {result.inverse} ≡ 1 (mod {result.modulus})</p>}<h3>Follow the Euclidean table</h3><p className="muted">First reduce a modulo m: {result.a} mod {result.modulus} = {result.reduced}. Each row satisfies r = {result.reduced} × s + {result.modulus} × t. After the initial two rows, subtract q times the previous row from the row before it. The last nonzero remainder is the gcd.</p><div className="guide-table"><table><thead><tr><th scope="col">Quotient q</th><th scope="col">Remainder r</th><th scope="col">Coefficient s</th><th scope="col">Coefficient t</th></tr></thead><tbody>{result.rows.map((row, i) => <tr key={i}>{[row.q ?? "—", row.r, row.s, row.t].map((value, j) => <td key={j}>{value}</td>)}</tr>)}</tbody></table></div><h3>Verify with the original inputs</h3><p className="mono">{result.a} × ({result.x}) + {result.modulus} × ({result.y}) = {result.gcd}</p><p className="muted">The equation uses the original a. When the gcd is 1, reduce its coefficient {result.x} modulo {result.modulus} to get the inverse.</p></section>}</div></div>;
}
const page: PageEntry = { path: "/euclid", label: "Extended Euclid", Component: Euclid, order: 50 };
export default page;
