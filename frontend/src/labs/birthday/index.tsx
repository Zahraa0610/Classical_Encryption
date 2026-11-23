import { useEffect, useState } from "react";
import { post } from "../../core/api";
import StepViewer from "../../core/StepViewer";
import type { ApiError, PageEntry, Step } from "../../core/types";
import "./birthday.css";

interface Prediction {
  bits: number;
  possibilities: number;
  predicted_attempts_50: number;
}
interface Probability {
  ok: true;
  people: number;
  probability: number;
  pairs: number;
  curve: { people: number; probability: number }[];
}
interface Collision extends Prediction {
  ok: true;
  messages: string[];
  hash: string;
  full_hashes: string[];
  attempts: number;
  probability_at_attempts: number;
  omitted_attempts: number;
  trace_limit: number;
  steps: Step[];
}
const percent = (value: number) => `${(value * 100).toFixed(2)}%`;
const integer = (value: number) => Math.round(value).toLocaleString();

function BirthdayChart({ data }: { data: Probability }) {
  const x = (people: number) => 46 + people * 4.2;
  const y = (probability: number) => 170 - probability * 140;
  return (
    <svg className="birthday-chart" viewBox="0 0 500 210" role="img" aria-labelledby="birthday-chart-title birthday-chart-description">
      <title id="birthday-chart-title">Probability of a shared birthday</title>
      <desc id="birthday-chart-description">The probability rises with group size. With {data.people} people it is {percent(data.probability)}.</desc>
      {[0, 0.5, 1].map((p) => <g key={p}>
        <line x1={46} y1={y(p)} x2={466} y2={y(p)} stroke="var(--border)" />
        <text x={40} y={y(p) + 4} textAnchor="end">{p * 100}%</text>
      </g>)}
      {[0, 23, 50, 100].map((k) => <text key={k} x={x(k)} y={190} textAnchor="middle">{k}</text>)}
      <polyline points={data.curve.map((p) => `${x(p.people)},${y(p.probability)}`).join(" ")}
        fill="none" stroke="var(--accent)" strokeWidth={3} />
      <circle cx={x(data.people)} cy={y(data.probability)} r={5} fill="var(--accent)" />
      <text x={256} y={207} textAnchor="middle">Number of people</text>
    </svg>
  );
}

function BirthdayLab() {
  const [people, setPeople] = useState(23);
  const [bits, setBits] = useState(16);
  const [probability, setProbability] = useState<Probability | null>(null);
  const [prediction, setPrediction] = useState<Prediction | null>(null);
  const [result, setResult] = useState<Collision | null>(null);
  const [probabilityError, setProbabilityError] = useState("");
  const [predictionError, setPredictionError] = useState("");
  const [attackError, setAttackError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let current = true;
    setProbabilityError("");
    post<Probability | ApiError>("/labs/birthday/probability", { people }).then((response) => {
      if (!current) return;
      if (response.ok) setProbability(response);
      else setProbabilityError(response.error);
    }).catch(() => { if (current) setProbabilityError("Could not load the probability. Check that the backend is running."); });
    return () => { current = false; };
  }, [people]);

  useEffect(() => {
    let current = true;
    setPredictionError("");
    post<(Prediction & { ok: true }) | ApiError>("/labs/birthday/predict", { bits }).then((response) => {
      if (!current) return;
      if (response.ok) setPrediction(response);
      else setPredictionError(response.error);
    }).catch(() => { if (current) setPredictionError("Could not load the prediction. Check that the backend is running."); });
    return () => { current = false; };
  }, [bits]);

  async function runAttack() {
    setBusy(true);
    setAttackError("");
    setResult(null);
    try {
      const response = await post<Collision | ApiError>("/labs/birthday/attack", { bits });
      if (response.ok) setResult(response);
      else setAttackError(response.error);
    } catch {
      setAttackError("Could not run the experiment. Check that the backend is running, then try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="birthday-lab">
      <h1>Birthday Attack Lab</h1>
      <p className="muted">See how matching any pair makes collisions appear sooner than you might expect.</p>
      <section className="card" aria-labelledby="birthday-people-heading">
        <h2 id="birthday-people-heading">1. Shared birthdays</h2>
        <p>Assume 365 equally likely birthdays, independent people, and no leap day. We calculate the chance that at least two people share a birthday.</p>
        <label htmlFor="birthday-people">Number of people: <strong>{people}</strong></label>
        <input id="birthday-people" className="birthday-slider" type="range" min={0} max={100} value={people}
          onChange={(event) => setPeople(Number(event.target.value))} />
        <button type="button" onClick={() => setPeople(23)}>Try 23 people</button>
        {probabilityError && <p className="error" role="alert">{probabilityError}</p>}
        <div aria-live="polite">
          {probability?.people === people ? <>
            <p className="birthday-stat">{percent(probability.probability)} chance of a shared birthday</p>
            <p>{integer(probability.pairs)} possible pairs. Each additional person can match anyone already in the group.</p>
            <BirthdayChart data={probability} />
          </> : !probabilityError && <p>Calculating probability…</p>}
        </div>
        <p className="mono">P(collision) = 1 − ∏ᵢ₌₀ᵏ⁻¹ (1 − i/365)</p>
      </section>

      <section className="card" aria-labelledby="birthday-hash-heading">
        <h2 id="birthday-hash-heading">2. Predict a hash collision</h2>
        <p>Messages play the role of people; shortened hash values play the role of birthdays. The search stops when any two different messages match.</p>
        <label className="row">Hash size
          <select value={bits} disabled={busy} onChange={(event) => { setBits(Number(event.target.value)); setResult(null); setAttackError(""); }}>
            {Array.from({ length: 17 }, (_, i) => i + 8).map((n) => <option key={n} value={n}>{n} bits</option>)}
          </select>
        </label>
        {predictionError && <p className="error" role="alert">{predictionError}</p>}
        <div aria-live="polite">
          {prediction?.bits === bits ? <>
            <p><strong>{integer(prediction.possibilities)}</strong> possible outputs (2<sup>{bits}</sup>).</p>
            <p className="birthday-stat">About {integer(prediction.predicted_attempts_50)} hashes for a 50% collision chance</p>
          </> : !predictionError && <p>Calculating prediction…</p>}
        </div>
        <p className="mono">k₅₀ ≈ √(2 ln(2) × N) ≈ 1.1774 × √N</p>
        <p className="muted">This is a probability threshold, not a promised attempt count or the average stopping time. A single run may finish earlier or later.</p>
      </section>

      <section className="card" aria-labelledby="birthday-attack-heading" aria-busy={busy}>
        <h2 id="birthday-attack-heading">3. Find a real collision</h2>
        <p>Hash different generated messages with SHA-256 and keep exactly the first {bits} bits. Each run starts a fresh search.</p>
        <button type="button" className="primary" disabled={busy} onClick={runAttack}>{busy ? "Searching…" : "Find a collision"}</button>
        <span className="muted" role="status">{busy ? " Comparing hashes…" : ""}</span>
        {attackError && <p className="error" role="alert">{attackError}</p>}
        {result && <div aria-live="polite">
          <p className="birthday-stat">Collision found after {integer(result.attempts)} hashes</p>
          <p>Prediction: about {integer(result.predicted_attempts_50)} hashes for a 50% chance.
            The theoretical collision chance by {integer(result.attempts)} draws is {percent(result.probability_at_attempts)}.</p>
          <div className="birthday-table-wrap"><table className="birthday-results">
            <caption>Two different messages, one {result.bits}-bit shortened hash</caption>
            <thead><tr><th scope="col">Message</th><th scope="col">Shortened hash (hex)</th></tr></thead>
            <tbody>{result.messages.map((message) => <tr key={message}><td><code>{message}</code></td><td><code>{result.hash}</code></td></tr>)}</tbody>
          </table></div>
          <p className="muted">Hexadecimal uses leading zeros for display; only {result.bits} bits are retained.</p>
          <details><summary>Compare the full SHA-256 hashes</summary>
            {result.full_hashes.map((hash, index) => <p key={index} className="birthday-hash">Message {index + 1}: <code>{hash}</code></p>)}
          </details>
          <p>{result.omitted_attempts > 0
            ? `The viewer shows the first ${result.trace_limit} attempts and the final collision. ${integer(result.omitted_attempts)} intervening attempts are omitted from the trace.`
            : "The viewer shows every attempt and the final collision."}</p>
          <details><summary>Explore the search steps</summary><StepViewer steps={result.steps} /></details>
        </div>}
      </section>

      <section className="card">
        <h2>4. Why hash size matters</h2>
        <p>A generic collision search on an n-bit hash takes work on the order of 2<sup>n/2</sup> because any pair can match.
          A 128-bit hash therefore offers about 64 bits of collision resistance; targeting 128-bit collision resistance requires a 256-bit hash.
          This experiment finds collisions only in deliberately shortened hashes.</p>
      </section>
    </div>
  );
}

const page: PageEntry = { path: "/labs/birthday", label: "Birthday Attack Lab", Component: BirthdayLab, order: 40 };
export default page;
