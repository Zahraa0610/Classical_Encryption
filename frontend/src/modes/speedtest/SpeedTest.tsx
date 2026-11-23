import { useEffect, useRef, useState } from "react";
import { encrypt, listCiphers, randomKey, saveAttempt } from "../../core/api";
import type { CipherInfo } from "../../core/types";
import {
  type Answered, type Question, WORDS, attemptsPerCipher, buildQuestion, check, pick, seconds, summarize,
} from "./questions";

type Phase = "setup" | "loading" | "running" | "done";
const LENGTHS = [5, 10, 20];

const OFFLINE = "The server is not reachable, so no questions could be made. Start Flask " +
  "(cd backend, then flask --app app run) and try again.";

async function makeQuestion(choices: CipherInfo[]): Promise<Question> {
  // try a few times in case one cipher's endpoint fails (e.g. a cipher still in progress)
  let lastProblem = OFFLINE;
  for (let tries = 0; tries < 5; tries++) {
    const cipher = pick(choices);
    try {
      const { key } = await randomKey(cipher.id);
      const word = pick(WORDS);
      const res = await encrypt(cipher.id, word, key);
      if (res.ok) return buildQuestion(cipher, word, key, res.output, res.steps);
      lastProblem = `${cipher.name} could not make a question (${res.error}). Untick it and try again.`;
    } catch { /* network error or broken endpoint: try another cipher */ }
  }
  throw new Error(lastProblem);
}

export default function SpeedTest() {
  const [ciphers, setCiphers] = useState<CipherInfo[]>([]);
  const [selected, setSelected] = useState<string[]>([]);
  const [length, setLength] = useState(5);
  const [phase, setPhase] = useState<Phase>("setup");
  const [error, setError] = useState<string>();

  const [questions, setQuestions] = useState<Question[]>([]);
  const [answers, setAnswers] = useState<Answered[]>([]);
  const [given, setGiven] = useState("");
  // true after an answer is checked: we show right/wrong until the student clicks Next
  const [revealed, setRevealed] = useState(false);
  const [shownAt, setShownAt] = useState(0);
  const [now, setNow] = useState(Date.now());
  const [saveNote, setSaveNote] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);
  const nextRef = useRef<HTMLButtonElement>(null);
  // a finished test is saved exactly once; reset when a new test starts
  const savedRef = useRef(false);

  useEffect(() => {
    listCiphers()
      .then((list) => {
        if (!Array.isArray(list)) throw new Error();
        setCiphers(list); setSelected(list.some(c => c.id === "caesar") ? ["caesar"] : list.slice(0, 1).map(c => c.id));
      })
      .catch(() => setError("Could not load the cipher list: the server is not reachable. " +
        "Start Flask (cd backend, then flask --app app run) and reload this page."));
  }, []);

  const current = questions[answers.length];

  // live timer: ticks while a question is waiting for an answer
  useEffect(() => {
    if (phase !== "running" || revealed) return;
    const t = setInterval(() => setNow(Date.now()), 200);
    return () => clearInterval(t);
  }, [phase, revealed]);

  useEffect(() => {
    if (phase === "running") (revealed ? nextRef : inputRef).current?.focus();
  }, [phase, revealed, answers.length]);

  async function start() {
    const choices = ciphers.filter((c) => selected.includes(c.id));
    if (choices.length === 0) { setError("Pick at least one cipher."); return; }
    setError(undefined); setPhase("loading");
    try {
      const qs = await Promise.all(Array.from({ length }, () => makeQuestion(choices)));
      savedRef.current = false;
      setQuestions(qs); setAnswers([]); setGiven(""); setRevealed(false); setSaveNote("");
      const t = Date.now(); setShownAt(t); setNow(t); setPhase("running");
    } catch (e) {
      setError((e as Error).message); setPhase("setup");
    }
  }

  function submit() {
    if (!current || revealed || given.trim() === "") return;
    const timeMs = Date.now() - shownAt;
    setAnswers([...answers, { question: current, given, correct: check(current, given), timeMs }]);
    setRevealed(true);
  }

  function next() {
    if (answers.length >= questions.length) { finish(answers); return; }
    setGiven(""); setRevealed(false);
    const t = Date.now(); setShownAt(t); setNow(t);
  }

  // Only called when the last answer is checked, so leaving in the middle saves nothing.
  async function finish(all: Answered[]) {
    setPhase("done");
    if (savedRef.current) return; // e.g. "See results" pressed twice
    savedRef.current = true;
    setSaveNote("Saving your result...");
    try {
      const results = await Promise.all(attemptsPerCipher(all).map((a) => saveAttempt(a)));
      setSaveNote(results.every((r) => r?.ok)
        ? "Result saved. See it on the Dashboard."
        : "The server refused to save this result.");
    } catch {
      setSaveNote("The result could not be saved: the server is not reachable.");
    }
  }

  function toggle(id: string) {
    setSelected(selected.includes(id) ? selected.filter((s) => s !== id) : [...selected, id]);
  }

  // ------------------------------------------------------------------ setup
  if (phase === "setup" || phase === "loading") {
    return (
      <div>
        <h1>Speed Test</h1>
        <p className="muted">
          Choose the ciphers to include and a test length. Caesar with five questions is a good first test. Each question uses a random key and a short word.
          You are asked for one calculation step or the whole ciphertext. The timer measures your answer speed; there is no countdown deadline.
        </p>
        <form className="card" onSubmit={(e) => { e.preventDefault(); if (phase === "setup" && ciphers.length) start(); }}>
          <h3>Ciphers</h3>
          <div className="row">
            {ciphers.map((c) => (
              <label key={c.id} className="row" style={{ gap: 4 }}>
                <input type="checkbox" checked={selected.includes(c.id)} onChange={() => toggle(c.id)} />
                {c.name}
              </label>
            ))}
          </div>
          <h3>Number of questions</h3>
          <div className="row">
            {LENGTHS.map((n) => (
              <button type="button" key={n} className={n === length ? "primary" : ""} onClick={() => setLength(n)}>{n}</button>
            ))}
          </div>
          <p className="muted">
            Answers are compared ignoring upper/lower case and spaces before or after your answer.
          </p>
          <p style={{ marginTop: 16 }}>
            <button type="submit" className="primary" disabled={phase === "loading" || ciphers.length === 0}>
              {phase === "loading" ? "Preparing questions..." : "Start test"}
            </button>
          </p>
          {error && <p className="error">{error}</p>}
        </form>
      </div>
    );
  }

  // ------------------------------------------------------------------- done
  if (phase === "done") {
    const s = summarize(answers);
    return (
      <div>
        <h1>Speed Test results</h1>
        <div className="card">
          <div className="row" style={{ gap: 32 }}>
            <div><div className="muted">Score</div><h2 style={{ margin: 0 }}>{s.correct} / {s.total}</h2></div>
            <div><div className="muted">Accuracy</div><h2 style={{ margin: 0 }}>{s.accuracy}%</h2></div>
            <div><div className="muted">Average per question</div><h2 style={{ margin: 0 }}>{seconds(s.avgMs)}</h2></div>
            <div><div className="muted">Total time</div><h2 style={{ margin: 0 }}>{seconds(s.timeMs)}</h2></div>
          </div>
          {saveNote && <p className="muted">{saveNote}</p>}
          <div className="row">
            <button type="button" className="primary" onClick={start}>Same settings again</button>
            <button type="button" onClick={() => setPhase("setup")}>Change settings</button>
          </div>
        </div>
        <div className="card" style={{ overflowX: "auto" }}>
          <h3>Review</h3>
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr className="muted" style={{ textAlign: "left" }}>
                <th>#</th><th>Cipher</th><th>Question</th><th>Your answer</th><th>Correct answer</th><th>Time</th>
              </tr>
            </thead>
            <tbody>
              {answers.map((a, i) => (
                <tr key={i} style={{ borderTop: "1px solid var(--border)" }}>
                  <td>{i + 1}</td>
                  <td>{a.question.cipherName}</td>
                  <td>{a.question.prompt}</td>
                  <td className={a.correct ? "" : "error"} style={{ color: a.correct ? "var(--ok)" : undefined }}>
                    {a.correct ? "✓ " : "✗ "}{a.given}
                  </td>
                  <td className="mono">{a.question.answer}</td>
                  <td>{seconds(a.timeMs)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  }

  // ---------------------------------------------------------------- running
  const answeredTime = answers.reduce((t, a) => t + a.timeMs, 0);
  const elapsed = revealed ? answeredTime : answeredTime + (now - shownAt);
  const last = answers[answers.length - 1];
  const q = revealed ? last.question : current;
  const number = revealed ? answers.length : answers.length + 1;

  return (
    <div>
      <div className="row" style={{ justifyContent: "space-between" }}>
        <h1 style={{ margin: 0 }}>Question {number} of {questions.length}</h1>
        <span className="mono" style={{ fontSize: 22 }}>{seconds(elapsed)}</span>
      </div>
      <p className="muted">Score so far: {answers.filter((a) => a.correct).length} / {answers.length}</p>
      <div className="card">
        <p className="muted" style={{ marginTop: 0 }}>{q.cipherName}</p>
        <p>Key: <span className="mono">{q.keyText}</span></p>
        <h3>{q.prompt}</h3>
        {q.kind === "step" && q.stepInput && <p>Input: <span className="mono">{q.stepInput}</span></p>}
        {q.kind === "final" && <p>Plaintext: <span className="mono">{q.word}</span></p>}
        {q.hint && (
          <p>{q.kind === "final" ? "Formula for the first letter" : "Formula"}: <span className="mono">{q.hint}</span></p>
        )}
        <form className="row" onSubmit={(e) => { e.preventDefault(); revealed ? next() : submit(); }}>
          <input ref={inputRef} value={revealed ? last.given : given} disabled={revealed}
            placeholder="Your answer" autoComplete="off" spellCheck={false}
            onChange={(e) => setGiven(e.target.value)} />
          {revealed
            ? <button ref={nextRef} type="submit" className="primary">
                {answers.length >= questions.length ? "See results" : "Next question"}
              </button>
            : <button type="submit" className="primary" disabled={given.trim() === ""}>Check</button>}
        </form>
        {revealed && (last.correct
          ? <p style={{ color: "var(--ok)", fontWeight: 600 }}>{"✓"} Correct ({seconds(last.timeMs)})</p>
          : <p className="error" style={{ fontWeight: 600 }}>
              {"✗"} Not quite. The answer is <span className="mono">{last.question.answer}</span>.
            </p>)}
      </div>
    </div>
  );
}
