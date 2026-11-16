import { useEffect, useState } from "react";
import type { Step } from "./types";

/* STARTER StepViewer: previous / next only.
   Student 1 upgrades it (play, slider, pin tray, compare, debug inspector).
   The props must stay exactly { steps: Step[] } so everyone else's code keeps working. */
export default function StepViewer({ steps }: { steps: Step[] }) {
  const [i, setI] = useState(0);
  useEffect(() => setI(0), [steps]);
  if (!steps || steps.length === 0) return <p className="muted">No steps yet.</p>;
  const s = steps[Math.min(i, steps.length - 1)];
  return (
    <div className="card">
      <div className="row">
        <button onClick={() => setI(Math.max(0, i - 1))} disabled={i === 0}>Previous</button>
        <span className="muted">Step {i + 1} of {steps.length}</span>
        <button onClick={() => setI(Math.min(steps.length - 1, i + 1))} disabled={i >= steps.length - 1}>Next</button>
      </div>
      <h3>{s.title}</h3>
      <p>{s.explanation}</p>
      {s.formula && <p><span className="mono">{s.formula}</span></p>}
      <p><span className="mono">{s.input}</span> &rarr; <span className="mono">{s.output}</span></p>
      {s.state && <pre className="mono">{JSON.stringify(s.state, null, 1)}</pre>}
    </div>
  );
}
