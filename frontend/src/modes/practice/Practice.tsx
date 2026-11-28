import { useEffect, useMemo, useState, type ComponentType } from "react";
import { encrypt, listCiphers, randomKey, saveAttempt } from "../../core/api";
import { cipherUIs } from "../../core/discover";
import type { CipherInfo, KeyInputProps, Step } from "../../core/types";

const RANDOM_TEXTS = ["ATTACK AT DAWN", "MEET ME AT THE GATE", "HIDE THE GOLD", "CIPHER PRACTICE", "SEND THE SECRET"];
type Phase = "setup" | "running" | "done";

const escapeRe = (t: string) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
/** The step's formula as a hint, with the result replaced by "?" so the hint does not give
 *  the answer away: "(7 + 5) mod 26 = 12 -> M" becomes "(7 + 5) mod 26 = 12 -> ?". */
function hideAnswer(formula: string, output: string): string {
  if (/->|→/.test(formula)) return formula.replace(/(->|→)\s*[^;,]+/g, "$1 ?");
  const found = new RegExp(`(^|[^A-Za-z0-9])${escapeRe(output.trim())}(?![A-Za-z0-9])`).exec(formula);
  return found ? formula.slice(0, found.index + found[1].length) + "?" : formula;
}

/** A short, readable version of the key used for this practice run. */
function describeKey(key: unknown): string {
  if (key && typeof key === "object" && !Array.isArray(key)) {
    return Object.entries(key as Record<string, unknown>)
      .map(([k, v]) => `${k} = ${typeof v === "string" ? v : JSON.stringify(v)}`).join(", ");
  }
  return typeof key === "string" ? key : JSON.stringify(key);
}
type Reply = { value: string; correct: boolean };

export default function Practice() {
  const [ciphers, setCiphers] = useState<CipherInfo[]>([]);
  const [cipherId, setCipherId] = useState("");
  const [key, setKey] = useState<unknown>("");
  const [rawKey, setRawKey] = useState("");
  const [text, setText] = useState(RANDOM_TEXTS[0]);
  const [steps, setSteps] = useState<Step[]>([]);
  const [index, setIndex] = useState(0);
  const [replies, setReplies] = useState<Record<number, Reply>>({});
  const [answer, setAnswer] = useState("");
  const [showHint, setShowHint] = useState(false);
  const [phase, setPhase] = useState<Phase>("setup");
  const [error, setError] = useState("");
  const [saveMessage, setSaveMessage] = useState("");
  const [startedAt, setStartedAt] = useState(0);
  const [reviewStep, setReviewStep] = useState<Step | null>(null);
  const [usedKey, setUsedKey] = useState("");

  useEffect(() => {
    listCiphers().then((list) => { setCiphers(list); if (list.length) { const first = list.find(c => c.id === "caesar") ?? list[0]; setCipherId(first.id); setKey(cipherUIs[first.id]?.defaultKey ?? ""); } })
      .catch(() => setError("Could not load ciphers. Check that the Flask server is running."));
  }, []);

  const cipher = ciphers.find((item) => item.id === cipherId);
  const ui = cipherId ? cipherUIs[cipherId] : undefined;
  const KeyInput = ui?.KeyInput as ComponentType<KeyInputProps> | undefined;
  const current = steps[index];
  const quizSteps = useMemo(() => steps.filter((step) => step.quizzable), [steps]);
  const correctCount = Object.values(replies).filter((reply) => reply.correct).length;
  const missed = steps.filter((step, i) => step.quizzable && replies[i] && !replies[i].correct);

  function chooseCipher(id: string) {
    setCipherId(id); setKey(cipherUIs[id]?.defaultKey ?? ""); setRawKey("");
  }

  function readKey(): unknown {
    if (ui) return key;
    try { return JSON.parse(rawKey); } catch { return rawKey; }
  }

  async function useRandomKey() {
    if (!cipherId) return;
    try { const result = await randomKey(cipherId); setKey(result.key); setRawKey(JSON.stringify(result.key)); setError(""); }
    catch { setError("Could not get a random key for this cipher."); }
  }

  async function start() {
    if (!cipherId) { setError("Choose a cipher first."); return; }
    const message = text.trim() || RANDOM_TEXTS[Math.floor(Math.random() * RANDOM_TEXTS.length)];
    try {
      setError(""); setSaveMessage(""); setReviewStep(null);
      const result = await encrypt(cipherId, message, readKey());
      if (!result.ok) { setError(result.error); return; }
      if (!result.steps.length) { setError("This cipher did not return any steps to practise."); return; }
      setUsedKey(describeKey(readKey()));
      setSteps(result.steps); setIndex(0); setReplies({}); setAnswer(""); setShowHint(false);
      setStartedAt(Date.now()); setPhase("running");
    } catch { setError("Could not start practice. Check that the Flask server is running."); }
  }

  function record(value: string, correct: boolean) {
    if (!current || replies[index]) return;
    setReplies((old) => ({ ...old, [index]: { value, correct } }));
  }

  async function finish(finalReplies: Record<number, Reply>) {
    setPhase("done");
    const total = quizSteps.length;
    const correct = steps.reduce((n, step, i) => n + (step.quizzable && finalReplies[i]?.correct ? 1 : 0), 0);
    try {
      await saveAttempt({ mode: "practice", cipherId, correct, total, timeMs: Math.max(0, Date.now() - startedAt) });
      setSaveMessage("Practice result saved.");
    } catch { setSaveMessage("The result could not be saved. Check that the server is running."); }
  }

  async function next() {
    if (index >= steps.length - 1) { await finish(replies); return; }
    setIndex(index + 1); setAnswer(""); setShowHint(false);
  }

  if (phase === "setup") return <div>
    <h1>Practice</h1><p className="muted">Choose a cipher, set a key, and enter a message. You will work through its calculation and predict selected results. Start with Caesar if you are new.</p>
    <div className="card">
      <h2>Set up your practice</h2>
      <label className="row">Cipher<select value={cipherId} onChange={(e) => chooseCipher(e.target.value)}>{ciphers.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
      <h3>Key</h3>
      {KeyInput ? <KeyInput value={key} onChange={setKey} error={error || undefined} /> : <div className="row"><input style={{ flex: 1 }} placeholder="Key as JSON or text" value={rawKey} onChange={(e) => setRawKey(e.target.value)} /><button onClick={useRandomKey}>Random key</button></div>}
      {KeyInput && <p><button onClick={useRandomKey}>Random key</button></p>}
      <h3>Message</h3><textarea value={text} onChange={(e) => setText(e.target.value)} placeholder="Type a short text, or leave blank for a random one" />
      <p className="muted">Leave the message blank to choose a random practice text.</p>
      {error && <p className="error">{error}</p>}
      <button className="primary" onClick={start} disabled={!cipher}>Start practice</button>
    </div>
  </div>;

  if (phase === "done") return <div>
    <h1>Practice results</h1><div className="card"><h2>{correctCount} / {quizSteps.length} correct</h2><p>{saveMessage}</p>
      {missed.length ? <><h3>Review missed steps</h3><div className="row">{missed.map((step) => <button key={step.index} onClick={() => setReviewStep(step)}>{step.title}</button>)}</div></> : <p>Great work. No quizzable steps were missed.</p>}
      {reviewStep && <div className="card"><h3>{reviewStep.title}</h3><p>{reviewStep.explanation}</p>{reviewStep.formula && <p>Formula: <span className="mono">{reviewStep.formula}</span></p>}<p>Answer: <span className="mono">{reviewStep.output}</span></p><button onClick={() => setReviewStep(null)}>Close review</button></div>}
      <button className="primary" onClick={() => setPhase("setup")}>Practise again</button>
    </div>
  </div>;

  if (!current) return <p className="muted">Loading practice step...</p>;
  const isQuiz = Boolean(current.quizzable);
  const reply = replies[index];
  const currentQuizNumber = steps.slice(0, index + 1).filter((step) => step.quizzable).length;
  return <div>
    <div className="row" style={{ justifyContent: "space-between" }}><h1 style={{ margin: 0 }}>Practice step {index + 1} of {steps.length}</h1><span className="muted">Score: {correctCount} / {Object.keys(replies).length}</span></div>
    <div className="card"><p className="muted">{cipher?.name}{isQuiz ? " · Question " + currentQuizNumber + " of " + quizSteps.length : " · Learn this step"}</p>
      <h2>{current.title}</h2>
      {/* On a question the explanation and formula contain the answer, so they wait until it is answered or revealed. */}
      {(!isQuiz || reply) && <p>{current.explanation}</p>}
      <p>Input: <span className="mono">{current.input}</span>{usedKey && <> · Key: <span className="mono">{usedKey}</span></>}</p>
      {isQuiz ? <>
        {!reply && <p className="muted">Work out the output of this step, then check your answer. Use Hint for the calculation, or Show me to reveal it.</p>}
        {showHint && !reply && <p>Hint: <span className="mono">{current.formula ? hideAnswer(current.formula, current.output) : "Apply the cipher's rule to the input with the key above."}</span></p>}
        <form className="row" onSubmit={(e) => { e.preventDefault(); if (!reply && answer.trim()) record(answer, answer.trim().toUpperCase() === current.output.trim().toUpperCase()); }}>
          <input value={reply?.value ?? answer} disabled={Boolean(reply)} onChange={(e) => setAnswer(e.target.value)} placeholder="Type the output for this step" autoComplete="off" spellCheck={false} />
          {!reply && <button className="primary" type="submit" disabled={!answer.trim()}>Check answer</button>}
        </form>
        {!reply && <div className="row" style={{ marginTop: 10 }}><button onClick={() => setShowHint(true)}>Hint</button><button onClick={() => record("(showed answer)", false)}>Show me</button></div>}
        {reply && <p className={reply.correct ? "" : "error"} style={reply.correct ? { color: "var(--ok)" } : undefined}>{reply.value === "(showed answer)" ? "Here is the answer." : reply.correct ? "Correct." : "Not quite."} Answer: <span className="mono">{current.output}</span></p>}
        {reply && current.formula && <p>Formula: <span className="mono">{current.formula}</span></p>}
      </> : <p>Result: <span className="mono">{current.output}</span></p>}
      {!isQuiz && current.formula && <p>Formula: <span className="mono">{current.formula}</span></p>}
      <div className="row"><button onClick={next} className="primary" disabled={isQuiz && !reply}>{index === steps.length - 1 ? "Finish practice" : "Next step"}</button><button onClick={() => setPhase("setup")}>Exit practice</button></div>
    </div>
  </div>;
}
