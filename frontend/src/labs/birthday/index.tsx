import { useEffect, useState } from "react";
import { post } from "../../core/api";
import StepViewer from "../../core/StepViewer";
import type { ApiError, PageEntry, Step } from "../../core/types";
import "./birthday.css";

type Sample = { attempt: number; message: string; fingerprint: string };
type Prediction = { ok: true; bits: number; possibilities: number; predicted_attempts_50: number };
type Probability = { ok: true; people: number; probability: number; pairs: number; curve: { people: number; probability: number }[] };
type Result = {
  ok: true; found: boolean; attempts: number; unique: number; bits: number; space: number;
  approximate50: number; probabilityApprox: number; samples: Sample[];
  collision: { first: Sample; second: Sample } | null;
  predicted_attempts_50: number; probability_at_attempts: number;
  hash: string | null; full_hashes: string[]; trace_limit: number; omitted_attempts: number; steps: Step[];
};
function percent(value: number) {
  if (value > 0.9999 && value < 1) return ">99.99%";
  if (value > 0 && value < 0.0001) return "<0.01%";
  return `${(value * 100).toFixed(2)}%`;
}

function BirthdayChart({ data }: { data: Probability }) {
  const x = (k: number) => 46 + k * 4.2;
  const y = (p: number) => 170 - p * 140;
  return <svg className="birthday-chart" viewBox="0 0 500 210" role="img" aria-labelledby="birthday-chart-title birthday-chart-description">
    <title id="birthday-chart-title">Probability of a shared birthday</title>
    <desc id="birthday-chart-description">The probability rises with group size. With {data.people} people it is {percent(data.probability)}.</desc>
    {[0, 0.5, 1].map(p => <g key={p}>
      <line x1={46} y1={y(p)} x2={466} y2={y(p)} stroke="var(--border)" />
      <text x={40} y={y(p) + 4} textAnchor="end">{p * 100}%</text>
    </g>)}
    {[0, 23, 50, 100].map(k => <text key={k} x={x(k)} y={190} textAnchor="middle">{k}</text>)}
    <polyline points={data.curve.map(p => `${x(p.people)},${y(p.probability)}`).join(" ")} fill="none" stroke="var(--accent)" strokeWidth={3} />
    <circle cx={x(data.people)} cy={y(data.probability)} r={5} fill="var(--accent)" />
    <text x={256} y={207} textAnchor="middle">Number of people</text>
  </svg>;
}

function Birthday() {
  const [people, setPeople] = useState(23);
  const [bits, setBits] = useState(12);
  const [limit, setLimit] = useState(5000);
  const [prefix, setPrefix] = useState("MISSION");
  const [probability, setProbability] = useState<Probability | null>(null);
  const [prediction, setPrediction] = useState<Prediction | null>(null);
  const [probabilityError, setProbabilityError] = useState("");
  const [predictionError, setPredictionError] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let current = true;
    setProbabilityError("");
    post<Probability | ApiError>("/labs/birthday/probability", { people }).then(res => {
      if (!current) return;
      if (res.ok) setProbability(res); else setProbabilityError(res.error);
    }).catch(() => { if (current) setProbabilityError("Cannot load the probability. Check the Flask backend."); });
    return () => { current = false; };
  }, [people]);

  useEffect(() => {
    let current = true;
    setPredictionError("");
    post<Prediction | ApiError>("/labs/birthday/predict", { bits }).then(res => {
      if (!current) return;
      if (res.ok) setPrediction(res); else setPredictionError(res.error);
    }).catch(() => { if (current) setPredictionError("Cannot load the prediction. Check the Flask backend."); });
    return () => { current = false; };
  }, [bits]);

  function resetResult() { setResult(null); setError(""); }

  async function run(event: React.FormEvent) {
    // The previous result stays until the new one arrives: removing it first made the page
    // shorter and the browser jumped up.
    event.preventDefault(); setBusy(true); setError("");
    try {
      const res = await post<Result | ApiError>("/labs/birthday/attack", { bits, maxAttempts: limit, prefix });
      if (!res.ok) setError(res.error); else setResult(res);
    } catch { setError("Cannot reach the lab. Check that the Flask backend is running."); }
    finally { setBusy(false); }
  }

  return <div className="guide birthday-lab">
    <div className="eyebrow">EXTRA LAB / COLLISION HUNT</div>
    <h1>The birthday attack</h1>
    <p className="muted">How many messages does it take for two fingerprints to match? Hunt for a collision and discover why pairs matter.</p>

    <section className="card" aria-labelledby="birthday-people-heading">
      <h2 id="birthday-people-heading">1. Explore shared birthdays</h2>
      <p>Assume 365 equally likely birthdays, independent people, and no leap day. We calculate the chance that at least two people share a birthday.</p>
      <label htmlFor="birthday-people">Number of people: <strong>{people}</strong></label>
      <input id="birthday-people" className="birthday-slider" type="range" min={0} max={100} value={people} onChange={e => setPeople(Number(e.target.value))} />
      <button type="button" onClick={() => setPeople(23)}>Try 23 people</button>
      {probabilityError && <p className="error" role="alert">{probabilityError}</p>}
      {/* Keep the last chart on screen while the next value loads: swapping it for a
          "Calculating" line on every slider step made the chart flicker and the page jump. */}
      <div aria-live="polite">{probability ? <>
        <p className="birthday-stat">With {probability.people} people: {percent(probability.probability)} chance of a shared birthday</p>
        <p>{probability.pairs.toLocaleString()} possible pairs. Each person can match anyone already in the group.</p>
        <BirthdayChart data={probability} />
      </> : !probabilityError && <p>Calculating probability…</p>}</div>
      <p className="mono birthday-formula">P(collision) = 1 − ∏ from i=0 to k−1 of (1 − i/365)</p>
    </section>

    <div className="guide-grid">
      <form className="card" onSubmit={run} aria-busy={busy}>
        <h2>2. Set up your experiment</h2>
        <p className="muted">Hash unique messages with SHA-256 and keep only the first few bits. Smaller fingerprints collide faster.</p>
        <div className="lab-fields">
          <label>Fingerprint size<select value={bits} disabled={busy} onChange={e => { setBits(Number(e.target.value)); resetResult(); }}>
            {Array.from({ length: 21 }, (_, i) => i + 4).map(n => <option key={n} value={n}>{n} bits</option>)}
          </select></label>
          <label>Maximum attempts<input type="number" min={2} max={20000} step={1} required value={limit} disabled={busy} onChange={e => { setLimit(Number(e.target.value)); resetResult(); }} /></label>
          <label>Message prefix<input maxLength={60} required value={prefix} disabled={busy} onChange={e => { setPrefix(e.target.value); resetResult(); }} /></label>
        </div>
        {predictionError && <p className="error" role="alert">{predictionError}</p>}
        <div aria-live="polite">{prediction?.bits === bits ? <p className="guide-tip">
          {prediction.possibilities.toLocaleString()} possible fingerprints. About <strong>{Math.round(prediction.predicted_attempts_50).toLocaleString()} hashes</strong> gives a 50% collision chance under the uniform model.
        </p> : !predictionError && <p>Calculating prediction…</p>}</div>
        <p className="muted">This is a probability threshold, not a promised attempt count or the average stopping time. A run may finish earlier or later.</p>
        <button className="primary" disabled={busy}>{busy ? "Searching fingerprints…" : "Hunt for a collision"}</button>
        <span role="status">{busy ? " Comparing hashes…" : ""}</span>
        {error && <p className="error" role="alert">{error}</p>}
      </form>
      <div className="card">
        <h2>Why it works</h2>
        <p>Messages play the role of people; hash values play the role of birthdays. We compare every pair, rather than searching for one particular hash.</p>
        <p className="mono birthday-formula">k50 ≈ √(2 ln(2) × N) ≈ 1.1774 × √N</p>
        <p>A generic collision search on an n-bit hash takes work on the order of 2<sup>n/2</sup>. A 128-bit hash therefore offers about 64 bits of collision resistance; targeting 128-bit collision resistance requires a 256-bit hash.</p>
        <p className="guide-tip">This experiment finds collisions only in deliberately shortened fingerprints. Matching fingerprints does not mean the full SHA-256 hashes match, and does not decrypt your cipher messages.</p>
      </div>
    </div>

    <div aria-live="polite">{result && <section className={busy ? "card birthday-result is-stale" : "card birthday-result"} aria-busy={busy}>
      <div className="eyebrow">EXPERIMENT RESULT / {result.bits} BITS</div>
      <h2>{result.found ? "Collision found!" : "No collision this time"}</h2>
      <p>{result.attempts.toLocaleString()} messages checked · {result.unique.toLocaleString()} distinct fingerprints stored · {result.space.toLocaleString()} possible fingerprints.</p>
      <p className="muted">Prediction: about {Math.round(result.predicted_attempts_50).toLocaleString()} hashes for a 50% chance. Under the uniform independent model, the collision probability in a fixed run of {result.attempts.toLocaleString()} draws is {percent(result.probability_at_attempts)}. Each search uses a fresh random suffix.</p>
      {result.collision ? <>
        <div className="collision-pair">{[result.collision.first, result.collision.second].map((sample, i) => <div className="card" key={sample.attempt}>
          <h3>{i === 0 ? "First message" : "Matching message"} · attempt {sample.attempt}</h3>
          <p className="mono birthday-hash">{sample.message}</p>
          <span className="muted">First {result.bits} hash bits</span>
          <p className="mono fingerprint birthday-hash">{sample.fingerprint}</p>
        </div>)}</div>
        <p>Shared fingerprint in hexadecimal: <code>{result.hash}</code>. Leading zeros are retained; only {result.bits} bits are used.</p>
        <details className="guide-faq"><summary>Compare the full SHA-256 hashes</summary>
          {result.full_hashes.map((hash, i) => <p className="birthday-hash" key={i}>Message {i + 1}: <code>{hash}</code></p>)}
        </details>
      </> : <p>Try another run, increase the attempt limit, or choose fewer bits. A finite search can finish without finding a pair.</p>}
      <details className="guide-faq"><summary>Inspect the first {result.samples.length} samples</summary>
        <div className="guide-table"><table><thead><tr><th>Attempt</th><th>Message</th><th>Truncated hash (binary)</th></tr></thead>
          <tbody>{result.samples.map(sample => <tr key={sample.attempt}><td>{sample.attempt}</td><td className="mono birthday-hash">{sample.message}</td><td className="mono birthday-hash">{sample.fingerprint}</td></tr>)}</tbody>
        </table></div>
      </details>
      <p>{result.omitted_attempts > 0
        ? `The walkthrough shows the first ${result.trace_limit} attempts and the final outcome; ${result.omitted_attempts.toLocaleString()} intervening attempts are omitted from the trace.`
        : "The walkthrough shows every attempt and the final outcome."}</p>
      <details className="guide-faq"><summary>Explore the search steps</summary><StepViewer steps={result.steps} /></details>
    </section>}</div>
  </div>;
}

const page: PageEntry = { path: "/birthday", label: "Birthday attack", Component: Birthday, order: 40 };
export default page;
