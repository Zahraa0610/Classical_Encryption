import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import { Icon } from "./Icons";
import type { Step } from "./types";

// The step player used by every cipher and tool. Props stay { steps }.
// Previous / Next, Play / Pause with speed, a clickable step timeline, pins (a side tray
// and a side-by-side comparison), a debug inspector for `state`, and "Run to pinned step".

const SPEEDS = [{ label: "0.5x", ms: 2400 }, { label: "1x", ms: 1200 }, { label: "2x", ms: 600 }, { label: "4x", ms: 300 }];
type StateValue = NonNullable<Step["state"]>[string];
const short = (s: string) => !!s && s.length <= 4;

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
  const tiles = short(step.input) && short(step.output);
  return <div className="step-content" aria-live="polite">
    <div className="step-kicker">Step {step.index + 1} of {total}{step.quizzable ? " · quiz step" : ""}</div>
    <h3>{step.title}</h3>
    {tiles ? <div className="step-tiles">
      <span className="step-tile">{step.input}</span>
      <span className="step-tile-arrow" aria-hidden="true">{Icon.arrowRight({ size: 28 })}</span>
      <span className="step-tile out">{step.output}</span>
      <span className="sr-only">Input {step.input}, output {step.output}</span>
    </div> : <div className="step-values"><div><span>Step input</span><p className="mono">{step.input || "(empty)"}</p></div><div><span>Step output</span><p className="mono">{step.output || "(empty)"}</p></div></div>}
    {step.formula && <p className="mono step-formula">{step.formula}</p>}
    <p className="step-explanation">{step.explanation}</p>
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
  const chipRow = useRef<HTMLDivElement>(null);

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

  // Keep the current chip visible in the timeline.
  useEffect(() => {
    const row = chipRow.current;
    const chip = row?.querySelector<HTMLElement>(`[data-step="${index}"]`);
    if (row && chip) {
      const left = chip.offsetLeft - row.offsetLeft;
      if (left < row.scrollLeft || left + chip.offsetWidth > row.scrollLeft + row.clientWidth) {
        row.scrollTo({ left: left - row.clientWidth / 2 + chip.offsetWidth / 2, behavior: "smooth" });
      }
    }
  }, [index, steps]);

  if (!steps.length) return <div className="step-empty"><strong>No calculation yet</strong>Enter a message and run encryption or decryption to see each step here.</div>;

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
  const pct = last > 0 ? (index / last) * 100 : 100;

  return <section className="step-viewer" aria-label="Calculation walkthrough" onKeyDown={onKey}>
    <div className="step-toolbar">
      <div className="row">
        <button className="icon-button" onClick={() => { stop(); go(index - 1); }} disabled={index === 0} aria-label="Previous step">{Icon.prev()}</button>
        <button className="primary" onClick={togglePlay} aria-pressed={playing}>{playing ? Icon.pause({ size: 14 }) : Icon.play({ size: 14 })}{playing ? "Pause" : index >= last ? "Replay" : "Play"}</button>
        <button className="icon-button" onClick={() => { stop(); go(index + 1); }} disabled={index === last} aria-label="Next step">{Icon.next()}</button>
        <div className="segmented segmented-sm" role="group" aria-label="Playback speed">
          {SPEEDS.map((s, n) => <button key={s.label} aria-pressed={speed === n} onClick={() => setSpeed(n)}>{s.label}</button>)}
        </div>
      </div>
      <div className="row">
        <button onClick={() => togglePin(index)} aria-pressed={pinned} className={pinned ? "pin-on" : ""}>{Icon.star({ size: 15 })}{pinned ? "Pinned" : "Pin step"}</button>
        <button onClick={runToPin} disabled={playing}>{Icon.skip({ size: 15 })}Run to next pin</button>
      </div>
    </div>

    <div className="step-chips" ref={chipRow} role="group" aria-label="Jump to step">
      {steps.map((s, n) => {
        const pair = short(s.input) && short(s.output) && s.input !== s.output;
        return <button key={n} data-step={n} className={`step-chip${n === index ? " current" : ""}${pins.includes(n) ? " pinned" : ""}${pair ? "" : " numbered"}`}
          aria-current={n === index ? "step" : undefined} aria-label={`Step ${n + 1}: ${s.title}${pins.includes(n) ? " (pinned)" : ""}`}
          title={`${n + 1}. ${s.title}`} onClick={() => { stop(); go(n); }}>
          {pair ? <><span>{s.input}</span><span className="chip-arrow" aria-hidden="true">↓</span><strong>{s.output}</strong></> : <strong>{n + 1}</strong>}
        </button>;
      })}
    </div>
    <div className="step-progress" aria-hidden="true"><div style={{ width: `${pct}%` }} /></div>
    <div className="step-count muted">Step {index + 1} of {steps.length} · use ← → keys to move</div>
    {note && <p className="step-note" role="status">{note}</p>}

    <div className="step-layout">
      <div className="step-main panel-inset">
        <StepCard step={step} total={steps.length} />
      </div>
      <div className="panel-inset inspector-wrap"><h4>Debug inspector</h4><Inspector state={step.state} /></div>
      <aside className="pin-tray panel-inset" aria-label="Pinned steps">
        <h4>Pinned steps <span className="pill pill-pin">{pins.length}</span></h4>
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
