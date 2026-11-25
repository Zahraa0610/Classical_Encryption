import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import type { Step } from "./types";

// The step player used by every cipher and tool. Props stay { steps }.
// Previous / Next, Play / Pause with speed, a slider, pins (a side tray and a
// side-by-side comparison), a debug inspector for `state`, and "Run to pinned step".

const SPEEDS = [{ label: "0.5x", ms: 2400 }, { label: "1x", ms: 1200 }, { label: "2x", ms: 600 }, { label: "4x", ms: 300 }];
type StateValue = NonNullable<Step["state"]>[string];

function isGrid(v: unknown): v is unknown[][] {
  return Array.isArray(v) && v.length > 0 && v.every(Array.isArray);
}

function Value({ value }: { value: StateValue | unknown }) {
  if (isGrid(value)) {
    return <table className="inspector-grid"><tbody>{value.map((row, r) => <tr key={r}>{row.map((cell, c) => <td key={c}>{String(cell)}</td>)}</tr>)}</tbody></table>;
  }
  if (Array.isArray(value)) {
    return <div className="inspector-list">{value.map((item, i) => <span key={i}>{typeof item === "object" ? JSON.stringify(item) : String(item)}</span>)}</div>;
  }
  if (value !== null && typeof value === "object") return <span className="mono">{JSON.stringify(value)}</span>;
  return <span className="mono">{String(value)}</span>;
}

export function Inspector({ state }: { state: Step["state"] }) {
  const entries = Object.entries(state ?? {});
  if (!entries.length) return <p className="muted inspector-empty">This step has no extra values to inspect.</p>;
  return <dl className="inspector">{entries.map(([key, value]) => <div key={key}><dt>{key}</dt><dd><Value value={value} /></dd></div>)}</dl>;
}

function StepCard({ step, total }: { step: Step; total: number }) {
  return <div className="step-content" aria-live="polite">
    <div className="step-kicker">Step {step.index + 1} of {total}{step.quizzable ? " · quiz step" : ""}</div>
    <h3>{step.title}</h3>
    <p>{step.explanation}</p>
    {step.formula && <p className="mono step-formula">{step.formula}</p>}
    <div className="step-values"><div><span>Step input</span><p className="mono">{step.input || "(empty)"}</p></div><div><span>Step output</span><p className="mono">{step.output || "(empty)"}</p></div></div>
  </div>;
}

export default function StepViewer({ steps }: { steps: Step[] }) {
  const [i, setI] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [toPin, setToPin] = useState(false); // playing until the next pinned step
  const [speed, setSpeed] = useState(1);
  const [pins, setPins] = useState<number[]>([]);
  const [compare, setCompare] = useState<number[]>([]);
  const [note, setNote] = useState("");
  const pinsRef = useRef(pins);
  pinsRef.current = pins;

  useEffect(() => { setI(0); setPlaying(false); setToPin(false); setPins([]); setCompare([]); setNote(""); }, [steps]);

  const last = steps.length - 1;
  const index = Math.min(i, Math.max(0, last));

  useEffect(() => {
    if (!playing) return;
    const timer = window.setTimeout(() => {
      const next = index + 1;
      if (next > last) { setPlaying(false); setToPin(false); return; }
      setI(next);
      if (next === last) { setPlaying(false); setToPin(false); }
      if (toPin && pinsRef.current.includes(next)) {
        setPlaying(false); setToPin(false); setNote(`Stopped at pinned step ${next + 1}.`);
      }
    }, SPEEDS[speed].ms);
    return () => window.clearTimeout(timer);
  }, [playing, toPin, index, last, speed]);

  if (!steps.length) return <div className="step-empty"><strong>No calculation yet</strong>Enter a message and run encryption or decryption to see the steps here.</div>;

  const step = steps[index];
  const pinned = pins.includes(index);
  const go = (n: number) => { setI(Math.max(0, Math.min(last, n))); setNote(""); };
  const stop = () => { setPlaying(false); setToPin(false); };
  function togglePlay() {
    if (playing) { stop(); return; }
    if (index >= last) setI(0);
    setNote(""); setToPin(false); setPlaying(true);
  }
  function togglePin(n: number) {
    setPins(p => p.includes(n) ? p.filter(x => x !== n) : [...p, n].sort((a, b) => a - b));
    setCompare(c => c.filter(x => x !== n));
  }
  function runToPin() {
    const target = pins.find(p => p > index);
    if (target === undefined) { setNote(pins.length ? "No pinned step after this one." : "Pin a step first, then run to it like a breakpoint."); return; }
    setNote(""); setToPin(true); setPlaying(true);
  }
  function toggleCompare(n: number) {
    setCompare(c => c.includes(n) ? c.filter(x => x !== n) : [...c, n].slice(-2));
  }
  function onKey(e: KeyboardEvent) {
    if ((e.target as HTMLElement).closest("input, select, textarea")) return;
    if (e.key === "ArrowRight") { e.preventDefault(); stop(); go(index + 1); }
    else if (e.key === "ArrowLeft") { e.preventDefault(); stop(); go(index - 1); }
  }
  const compared = compare.filter(n => n <= last).sort((a, b) => a - b);

  return <section className="card step-viewer" aria-label="Calculation walkthrough" onKeyDown={onKey}>
    <div className="step-toolbar">
      <div className="row">
        <button onClick={() => { stop(); go(index - 1); }} disabled={index === 0} aria-label="Previous step">Previous</button>
        <button className="primary" onClick={togglePlay} aria-pressed={playing}>{playing ? "Pause" : index >= last ? "Replay" : "Play"}</button>
        <button onClick={() => { stop(); go(index + 1); }} disabled={index === last} aria-label="Next step">Next</button>
        <label className="speed-select">Speed<select value={speed} onChange={e => setSpeed(Number(e.target.value))}>{SPEEDS.map((s, n) => <option key={s.label} value={n}>{s.label}</option>)}</select></label>
      </div>
      <div className="row">
        <button onClick={() => togglePin(index)} aria-pressed={pinned} className={pinned ? "pin-on" : ""}>{pinned ? "★ Pinned" : "☆ Pin step"}</button>
        <button onClick={runToPin} disabled={playing}>Run to pinned step</button>
      </div>
    </div>
    <div className="step-scrub">
      <div className="scrub-track">
        <input type="range" min={0} max={last} value={index} aria-label="Jump to step" onChange={e => { stop(); go(Number(e.target.value)); }} />
        <div className="pin-marks" aria-hidden="true">{pins.map(p => <span key={p} style={{ left: `${last ? (p / last) * 100 : 0}%` }} />)}</div>
      </div>
      <span className="muted">{index + 1} / {steps.length}</span>
      <label className="sr-only" htmlFor="step-jump">Jump to step</label>
      <select id="step-jump" value={index} onChange={e => { stop(); go(Number(e.target.value)); }}>{steps.map((s, n) => <option key={n} value={n}>{pins.includes(n) ? "★ " : ""}{n + 1}. {s.title}</option>)}</select>
    </div>
    {note && <p className="step-note" role="status">{note}</p>}

    <div className="step-layout">
      <div className="step-main">
        <StepCard step={step} total={steps.length} />
        <div className="inspector-wrap"><h4>Debug inspector</h4><Inspector state={step.state} /></div>
      </div>
      <aside className="pin-tray" aria-label="Pinned steps">
        <h4>Pinned steps <span className="pill">{pins.length}</span></h4>
        {pins.length === 0 ? <p className="muted">Pin steps to keep them here. Tick two to compare them side by side.</p> :
          <ul>{pins.map(p => <li key={p} className={p === index ? "current" : ""}>
            <input type="checkbox" checked={compare.includes(p)} onChange={() => toggleCompare(p)} aria-label={`Compare step ${p + 1}`} />
            <button className="link-button" onClick={() => { stop(); go(p); }}>{p + 1}. {steps[p]?.title}</button>
            <button className="link-button unpin" onClick={() => togglePin(p)} aria-label={`Unpin step ${p + 1}`}>×</button>
          </li>)}</ul>}
        {pins.length >= 2 && compared.length < 2 && <p className="muted">Tick two pinned steps to compare.</p>}
      </aside>
    </div>

    {compared.length === 2 && <div className="compare">
      <div className="panel-heading"><h3>Compare steps {compared[0] + 1} and {compared[1] + 1}</h3><button onClick={() => setCompare([])}>Close comparison</button></div>
      <div className="compare-grid">{compared.map(n => <div key={n} className="compare-col"><StepCard step={steps[n]} total={steps.length} /><Inspector state={steps[n].state} /></div>)}</div>
    </div>}
  </section>;
}
