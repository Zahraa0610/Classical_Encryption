import { useEffect, useState } from "react";
import type { Step } from "./types";

export default function StepViewer({ steps }: { steps: Step[] }) {
  const [i, setI] = useState(0);
  useEffect(() => setI(0), [steps]);
  if (!steps.length) return <div className="step-empty"><strong>No calculation yet</strong>Enter a message and run encryption or decryption to see the steps here.</div>;
  const index = Math.min(i, steps.length - 1);
  const step = steps[index];
  return <section className="card step-viewer" aria-label="Calculation walkthrough">
    <div className="step-navigation"><label>Jump to step<select value={index} onChange={e => setI(Number(e.target.value))}>{steps.map((s, n) => <option key={n} value={n}>{n + 1}. {s.title}</option>)}</select></label><div className="row"><button onClick={() => setI(Math.max(0, index - 1))} disabled={index === 0}>Previous</button><span className="muted">{index + 1} / {steps.length}</span><button onClick={() => setI(Math.min(steps.length - 1, index + 1))} disabled={index === steps.length - 1}>Next</button></div></div>
    <progress aria-label="Calculation progress" max={steps.length} value={index + 1} />
    <div className="step-content" aria-live="polite"><h3>{step.title}</h3><p>{step.explanation}</p>{step.formula && <p className="mono">{step.formula}</p>}<div className="step-values"><div><span>Step input</span><p className="mono">{step.input || "(empty)"}</p></div><div><span>Step output</span><p className="mono">{step.output || "(empty)"}</p></div></div>{step.state && <details className="step-details" key={`${index}-${step.title}`}><summary>View calculation data</summary><pre className="mono">{JSON.stringify(step.state, null, 2)}</pre></details>}</div>
  </section>;
}
