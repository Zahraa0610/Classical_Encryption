// Assignment builder: /teach (new + saved list) and /teach?assignment=ID (edit, student
// sheet, answer key, print). Printing uses window.print() and the @media print rules in
// rooms.css: only the .rl-sheet is printed, black on white.
import { type FormEvent, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listCiphers } from "../../core/api";
import type { CipherInfo } from "../../core/types";
import {
  type Assignment, type AssignmentQuestion, type AssignmentSummary, type Direction, RoomError, OFFLINE,
  assignmentsApi, useTeacherToken,
} from "../play/roomsApi";

const errorText = (e: unknown) => (e instanceof RoomError ? e.message : OFFLINE);
const DIRECTION_LABELS = { encrypt: "Encrypt", decrypt: "Decrypt", mixed: "Mixed (random per question)" };

// ------------------------------------------------------------------- home
export function AssignmentsCard({ token, open }: { token: string; open: (id: number) => void }) {
  const [ciphers, setCiphers] = useState<CipherInfo[] | null>(null);
  const [chosen, setChosen] = useState<string[]>([]);
  const [title, setTitle] = useState("");
  const [count, setCount] = useState("8");
  const [direction, setDirection] = useState<Direction | "mixed">("encrypt");
  const [saved, setSaved] = useState<AssignmentSummary[] | null>(null);
  const [error, setError] = useState<string>();
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    listCiphers()
      .then((list) => {
        if (!Array.isArray(list)) throw new Error();
        setCiphers(list); setChosen(list.map((c) => c.id));
      })
      .catch(() => setError(OFFLINE));
    assignmentsApi.list(token).then((r) => setSaved(r.assignments)).catch((e) => setError(errorText(e)));
  }, [token]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (chosen.length === 0) { setError("Choose at least one cipher."); return; }
    setBusy(true); setError(undefined);
    try {
      const a = await assignmentsApi.create({ title, ciphers: chosen, count: Number(count), direction }, token);
      open(a.id);
    } catch (err) {
      setError(errorText(err)); setBusy(false);
    }
  }

  return (
    <div className="card">
      <h3 style={{ marginTop: 0 }}>Printable assignments</h3>
      <form className="rl-form" onSubmit={submit} style={{ maxWidth: "none" }}>
        <label>Title
          <input value={title} maxLength={60} placeholder="Homework 2: affine cipher" onChange={(e) => setTitle(e.target.value)} />
        </label>
        <div className="row">
          {ciphers === null ? <span className="muted">Loading ciphers...</span> : ciphers.map((c) => (
            <label key={c.id} className="row" style={{ gap: 4 }}>
              <input type="checkbox" checked={chosen.includes(c.id)}
                onChange={() => setChosen(chosen.includes(c.id) ? chosen.filter((x) => x !== c.id) : [...chosen, c.id])} />
              {c.name}
            </label>
          ))}
        </div>
        <div className="row">
          <label>Questions (1-30)
            <input type="number" min={1} max={30} value={count} style={{ width: 90 }} onChange={(e) => setCount(e.target.value)} />
          </label>
          <label>Each question asks to
            <select value={direction} onChange={(e) => setDirection(e.target.value as Direction | "mixed")}>
              {(Object.keys(DIRECTION_LABELS) as (Direction | "mixed")[]).map((d) => (
                <option key={d} value={d}>{DIRECTION_LABELS[d]}</option>
              ))}
            </select>
          </label>
        </div>
        <div><button type="submit" className="primary" disabled={busy || !ciphers}>{busy ? "Generating..." : "Generate"}</button></div>
        {error && <p className="error" style={{ margin: 0 }}>{error}</p>}
      </form>
      <h4 style={{ marginBottom: 4 }}>Saved assignments</h4>
      {saved && saved.length === 0 && <p className="muted" style={{ margin: 0 }}>None saved yet.</p>}
      {saved && saved.length > 0 && (
        <table className="rl-table">
          <thead><tr><th>Title</th><th className="rl-num">Questions</th><th>Last changed</th></tr></thead>
          <tbody>
            {saved.map((a) => (
              <tr key={a.id}>
                <td><Link to={`/teach?assignment=${a.id}`}>{a.title}</Link></td>
                <td className="rl-num">{a.count}</td>
                <td className="muted">{new Date(a.updatedAt).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

// ---------------------------------------------------------------- builder
type View = "edit" | "sheet" | "key";

export function AssignmentBuilder({ id }: { id: number }) {
  const { token, error: tokenError } = useTeacherToken();
  const [a, setA] = useState<Assignment | null>(null);
  const [title, setTitle] = useState("");
  const [view, setView] = useState<View>("edit");
  const [error, setError] = useState<string>();
  const [fatal, setFatal] = useState<string>();
  const [busyIndex, setBusyIndex] = useState<number | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (tokenError) { setError(errorText(tokenError)); return; }
    if (!token) return;
    assignmentsApi.get(id, token)
      .then((r) => { setA(r); setTitle(r.title); })
      .catch((e) => (e instanceof RoomError && e.status === 404 ? setFatal(e.message) : setError(errorText(e))));
  }, [id, token, tokenError]);

  const back = <Link to="/teach">&larr; Back to Teach</Link>;
  if (fatal) return <div><p>{back}</p><div className="rl-banner">{fatal}</div></div>;
  if (!a || !token) return <div><p>{back}</p>{error ? <div className="rl-banner">{error}</div> : <p className="muted">Loading...</p>}</div>;

  const dirty = !a.saved || title.trim() !== a.title;

  async function save() {
    setSaving(true); setError(undefined);
    try {
      const r = await assignmentsApi.update(a!.id, { title, saved: true }, token!);
      setA(r); setTitle(r.title);
    } catch (e) { setError(errorText(e)); } finally { setSaving(false); }
  }

  async function regenerate(index: number, direction: Direction) {
    setBusyIndex(index); setError(undefined);
    try { setA(await assignmentsApi.regenerate(a!.id, index, direction, token!)); }
    catch (e) { setError(errorText(e)); }
    finally { setBusyIndex(null); }
  }

  const sheetTitle = title.trim() || a.title;
  return (
    <div>
      <div className="rl-noprint">
        <p>{back}</p>
        <form className="card rl-head" onSubmit={(e) => { e.preventDefault(); save(); }}>
          <label className="row" style={{ flex: 1 }}>Title
            <input value={title} maxLength={60} style={{ flex: 1, minWidth: 180 }} onChange={(e) => setTitle(e.target.value)} />
          </label>
          <div className="row">
            <span className={dirty ? "muted" : "rl-ok"}>{dirty ? "Not saved" : "Saved"}</span>
            <button type="submit" className="primary" disabled={saving || !dirty}>{saving ? "Saving..." : "Save"}</button>
          </div>
        </form>
        <div className="row" style={{ marginBottom: 16 }} role="tablist">
          {(["edit", "sheet", "key"] as View[]).map((v) => (
            <button key={v} type="button" role="tab" aria-selected={view === v} className={view === v ? "primary" : ""} onClick={() => setView(v)}>
              {v === "edit" ? "Edit questions" : v === "sheet" ? "Student sheet" : "Answer key"}
            </button>
          ))}
          {view !== "edit" && (
            <button type="button" onClick={() => window.print()}>Print / Save as PDF</button>
          )}
        </div>
        {view !== "edit" && (
          <p className="muted">
            Tip: in the print dialog choose "Save as PDF" as the printer to get a PDF. Only the sheet
            below is printed.
          </p>
        )}
        {error && <div className="rl-banner">{error}</div>}
      </div>

      {view === "edit" && (
        <div>
          {a.questions.map((q, i) => (
            <div key={i} className="card">
              <div className="rl-head">
                <b>{i + 1}. {q.cipherName}</b>
                <div className="row">
                  <select value={q.direction} aria-label={`Question ${i + 1} direction`} disabled={busyIndex !== null}
                    onChange={(e) => regenerate(i, e.target.value as Direction)}>
                    <option value="encrypt">Encrypt</option>
                    <option value="decrypt">Decrypt</option>
                  </select>
                  <button type="button" disabled={busyIndex !== null} onClick={() => regenerate(i, q.direction)}>
                    {busyIndex === i ? "Working..." : "Regenerate"}
                  </button>
                </div>
              </div>
              <p style={{ marginBottom: 4 }}>{q.prompt}</p>
              <p className="muted" style={{ margin: 0 }}>
                Key <span className="mono">{q.keyText}</span> · answer <span className="mono">{q.answer}</span>
              </p>
            </div>
          ))}
          <p className="muted">Changing the direction or pressing Regenerate replaces only that question; it is stored right away.</p>
        </div>
      )}
      {view === "sheet" && <StudentSheet title={sheetTitle} questions={a.questions} />}
      {view === "key" && <AnswerKey title={sheetTitle} questions={a.questions} />}
    </div>
  );
}

function SourceLine({ q }: { q: AssignmentQuestion }) {
  return (
    <p className="rl-sheet-line">
      Key: <span className="mono">{q.keyText}</span>
      <span style={{ marginLeft: 24 }}>{q.direction === "decrypt" ? "Ciphertext" : "Plaintext"}: <span className="mono">{q.source}</span></span>
    </p>
  );
}

function StudentSheet({ title, questions }: { title: string; questions: AssignmentQuestion[] }) {
  return (
    <article className="rl-sheet" aria-label="Student sheet">
      <h1>{title}</h1>
      <div className="rl-fields">
        <span>Name</span><span className="rl-line" />
        <span>Date</span><span className="rl-line rl-short" />
      </div>
      <p className="rl-instructions">
        Answer every question. Show your working: write each letter as a number (A = 0 ... Z = 25),
        apply the cipher, and write the result.
      </p>
      {questions.map((q, i) => (
        <section key={i} className="rl-q">
          <p className="rl-q-title"><b>{i + 1}.</b> {q.prompt} <span className="muted">({q.cipherName})</span></p>
          <SourceLine q={q} />
          <div className="rl-write" aria-label="Working space" />
          <div className="rl-fields"><span>Answer</span><span className="rl-line" /></div>
        </section>
      ))}
    </article>
  );
}

function AnswerKey({ title, questions }: { title: string; questions: AssignmentQuestion[] }) {
  return (
    <article className="rl-sheet" aria-label="Answer key">
      <h1>{title}: answer key</h1>
      {questions.map((q, i) => (
        <section key={i} className="rl-q">
          <p className="rl-q-title"><b>{i + 1}.</b> {q.prompt} <span className="muted">({q.cipherName})</span></p>
          <SourceLine q={q} />
          <p>Answer: <b className="mono">{q.answer}</b></p>
          <ol className="rl-steps">
            {q.steps.map((s) => (
              <li key={s.index}>
                <b>{s.title}</b>
                {s.formula ? <>: <span className="mono">{s.formula}</span></> : <>: {s.input} &rarr; {s.output}</>}
                <div className="muted">{s.explanation}</div>
              </li>
            ))}
          </ol>
        </section>
      ))}
    </article>
  );
}
