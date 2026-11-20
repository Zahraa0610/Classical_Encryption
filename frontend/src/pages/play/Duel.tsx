// Duel (1 v 1): create form, Ready lobby, 3-2-1 countdown, the race, chat, end screen.
import { type FormEvent, useEffect, useRef, useState } from "react";
import { listCiphers } from "../../core/api";
import type { CipherInfo } from "../../core/types";
import { OfflineBanner } from "./RoomWidgets";
import {
  type DuelState, type PlayerSession, type PublicQuestion, type RoomState, RoomError, OFFLINE,
  clock, roomsApi, secs, useTick, useTypingPing,
} from "./roomsApi";

const errorText = (e: unknown) => (e instanceof RoomError ? e.message : OFFLINE);

export function TypingDots({ label }: { label: string }) {
  return (
    <span className="rl-dots" role="status" aria-label={label}>
      <span>•</span><span>•</span><span>•</span>
    </span>
  );
}

// ------------------------------------------------------------------ create
export function CreateDuel({ onCreated }: { onCreated: (code: string, s: PlayerSession) => void }) {
  const [ciphers, setCiphers] = useState<CipherInfo[] | null>(null);
  const [chosen, setChosen] = useState<string[]>([]);
  const [name, setName] = useState("");
  const [count, setCount] = useState("5");
  const [seconds, setSeconds] = useState("30");
  const [error, setError] = useState<string>();
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    listCiphers()
      .then((list) => {
        if (!Array.isArray(list)) throw new Error();
        setCiphers(list); setChosen(list.map((c) => c.id));
      })
      .catch(() => setError(OFFLINE));
  }, []);

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!name.trim()) { setError("Type your display name."); return; }
    if (chosen.length === 0) { setError("Choose at least one cipher."); return; }
    setBusy(true);
    try {
      const r = await roomsApi.createDuel({ name, ciphers: chosen, count: Number(count), questionTimeS: Number(seconds) });
      onCreated(r.code, { token: r.token, playerId: r.playerId, name: r.name });
    } catch (err) {
      setError(errorText(err)); setBusy(false);
    }
  }

  return (
    <form className="card rl-form" onSubmit={submit} style={{ maxWidth: "none" }}>
      <h3 style={{ margin: 0 }}>Challenge a friend to a duel</h3>
      <p className="muted" style={{ margin: 0 }}>
        1 v 1, no professor needed. You get a code to send to your opponent. On each question the
        first correct answer wins the point.
      </p>
      <label>Your display name
        <input value={name} maxLength={20} onChange={(e) => setName(e.target.value)} />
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
        <label>Questions (1-20)
          <input type="number" min={1} max={20} value={count} style={{ width: 90 }} onChange={(e) => setCount(e.target.value)} />
        </label>
        <label>Seconds per question (10-120)
          <input type="number" min={10} max={120} value={seconds} style={{ width: 90 }} onChange={(e) => setSeconds(e.target.value)} />
        </label>
      </div>
      <div><button type="submit" className="primary" disabled={busy || !ciphers}>{busy ? "Creating..." : "Create duel"}</button></div>
      {error && <p className="error" style={{ margin: 0 }}>{error}</p>}
    </form>
  );
}

// -------------------------------------------------------------------- room
/** The duel screens. Polling and "removed / wrong code" handling live in the parent
 *  (Play.tsx), which passes the latest room state down. */
export function DuelRoom({ code, session, state, error, refresh, serverNow, onLeave }: {
  code: string; session: PlayerSession; state: RoomState; error: RoomError | null;
  refresh: () => Promise<void>; serverNow: () => number; onLeave: () => void;
}) {
  const [actionError, setActionError] = useState<string>();

  async function act(fn: () => Promise<unknown>) {
    setActionError(undefined);
    try { await fn(); await refresh(); } catch (e) { setActionError(errorText(e)); }
  }

  if (!state.duel) return <p className="muted">Loading the duel...</p>;
  const d = state.duel;
  const status = state.room.status;
  const token = session.token;

  return (
    <div>
      <OfflineBanner error={error} />
      <h1 style={{ marginBottom: 4 }}>{state.room.title}</h1>
      <p className="muted" style={{ marginTop: 0 }}>Duel {state.room.code} · {d.count} questions · {d.questionTimeS} s each</p>
      {actionError && <div className="rl-banner">{actionError}</div>}
      <Scoreboard state={state} d={d} />
      <div className="rl-grid">
        <div>
          {status === "lobby" && (
            <DuelLobby state={state} d={d}
              onReady={(v) => act(() => roomsApi.ready(code, v, token))}
              onLeave={() => act(async () => { await roomsApi.leave(code, token); onLeave(); })} />
          )}
          {status === "countdown" && <Countdown startsAt={d.startsAt} serverNow={serverNow} />}
          {status === "running" && (state.question
            ? <DuelQuestion key={`${state.room.round}-${state.question.index}`} q={state.question} d={d}
                code={code} token={token} serverNow={serverNow} refresh={refresh} />
            : <Reveal state={state} d={d} serverNow={serverNow} />)}
          {status === "ended" && <DuelEnd state={state} d={d} onRematch={() => act(() => roomsApi.rematch(code, token))} />}
        </div>
        <Chat code={code} token={token} meId={state.me!.id} d={d} refresh={refresh} />
      </div>
    </div>
  );
}

function Scoreboard({ state, d }: { state: RoomState; d: DuelState }) {
  const me = state.me!;
  const opp = d.opponent;
  const running = state.room.status === "running";
  const qNumber = Math.min(d.currentQ + 1, d.count);
  return (
    <div className="card rl-score" aria-label="Score">
      <div>
        <div className="rl-name">{me.name} (you)</div>
        <div className="rl-pts">{d.scores[String(me.id)] ?? 0}</div>
      </div>
      <div className="muted">
        {running || state.room.status === "countdown" ? `Question ${qNumber} of ${d.count}` : "vs"}
      </div>
      <div>
        <div className="rl-name">{opp ? opp.name : <span className="muted">waiting...</span>}</div>
        <div className="rl-pts">{opp ? d.scores[String(opp.id)] ?? 0 : "-"}</div>
        <div style={{ minHeight: 20 }}>
          {opp?.typingAnswer && <TypingDots label={`${opp.name} is typing`} />}
        </div>
      </div>
    </div>
  );
}

function DuelLobby({ state, d, onReady, onLeave }: {
  state: RoomState; d: DuelState; onReady: (ready: boolean) => void; onLeave: () => void;
}) {
  const me = state.me!;
  const opp = d.opponent;
  const link = `${window.location.origin}/play?room=${state.room.code}`;
  return (
    <div className="card">
      {!opp && (
        <div style={{ textAlign: "center" }}>
          <p className="muted" style={{ margin: 0 }}>Send this code to your opponent</p>
          <div className="rl-code">{state.room.code}</div>
          <p className="muted" style={{ marginTop: 0 }}>or the link <span className="mono">{link}</span></p>
        </div>
      )}
      <div className="row" style={{ justifyContent: "center" }}>
        <div className={`rl-slot${me.ready ? " rl-ready" : ""}`}>
          <b>{me.name}</b> (you)<br />{me.ready ? <span className="rl-ok">Ready</span> : <span className="muted">Not ready</span>}
        </div>
        <div className={`rl-slot${opp?.ready ? " rl-ready" : ""}`}>
          {opp ? <><b>{opp.name}</b><br />{opp.ready ? <span className="rl-ok">Ready</span> : <span className="muted">Not ready</span>}</>
            : <span className="muted">Waiting for an opponent...</span>}
        </div>
      </div>
      <div className="row" style={{ justifyContent: "center", marginTop: 12 }}>
        <button type="button" className={me.ready ? "" : "primary"} onClick={() => onReady(!me.ready)}>
          {me.ready ? "Not ready" : "Ready"}
        </button>
        <button type="button" onClick={onLeave}>Leave</button>
      </div>
      <p className="muted" style={{ textAlign: "center", marginBottom: 0 }}>
        {!opp ? "The game starts when both players are ready."
          : me.ready && !opp.ready ? `Waiting for ${opp.name} to get ready...`
          : !me.ready && opp.ready ? `${opp.name} is ready. Press Ready to start!`
          : "Press Ready when you are."}
      </p>
    </div>
  );
}

function Countdown({ startsAt, serverNow }: { startsAt: number | null; serverNow: () => number }) {
  useTick(100);
  const left = Math.max(1, Math.ceil(((startsAt ?? 0) - serverNow()) / 1000));
  return (
    <div className="card" style={{ textAlign: "center" }}>
      <p className="muted" style={{ margin: 0 }}>Get ready...</p>
      <div className="rl-countdown" aria-live="assertive">{left}</div>
    </div>
  );
}

function DuelQuestion({ q, d, code, token, serverNow, refresh }: {
  q: PublicQuestion; d: DuelState; code: string; token: string;
  serverNow: () => number; refresh: () => Promise<void>;
}) {
  useTick(100);
  const [given, setGiven] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string>();
  const [lockedUntil, setLockedUntil] = useState<number | null>(d.lockedUntil);
  const input = useRef<HTMLInputElement>(null);
  const ping = useTypingPing(code, token, "answer");

  const now = serverNow();
  const lockLeft = Math.max(lockedUntil ?? 0, d.lockedUntil ?? 0) - now;
  const locked = lockLeft > 0;
  const timeLeft = (q.deadline ?? now) - now;

  // give the focus back when a lockout ends
  useEffect(() => { if (!locked) input.current?.focus(); }, [locked]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (busy || locked) return;
    if (!given.trim()) { setMessage("Type an answer first."); return; }
    setBusy(true); setMessage(undefined);
    try {
      const r = await roomsApi.answer(code, q.index, given, token);
      if (!r.correct) {
        setLockedUntil(r.lockedUntil ?? null);
        setMessage("✗ Wrong! Locked for 2 seconds.");
        input.current?.select();
      }
      await refresh();
    } catch (err) {
      const re = err instanceof RoomError ? err : null;
      setMessage(re?.message ?? OFFLINE);
      if (re?.reason === "locked") setLockedUntil(re.data.lockedUntil ?? null);
      if (re && ["too_late", "wrong_question", "ended"].includes(re.reason)) refresh();
    } finally {
      setBusy(false);
    }
  }

  const sourceLabel = q.direction === "decrypt" ? "Ciphertext" : "Plaintext";
  return (
    <form className="card" onSubmit={submit}>
      <div className="rl-head">
        <span className="muted">Question {q.index + 1} of {d.count} · {q.cipherName}</span>
        <span className={`rl-timer${timeLeft < 5000 ? " rl-low" : ""}`} aria-label="Time left for this question">{clock(timeLeft)}</span>
      </div>
      <p>Key: <span className="mono">{q.keyText}</span></p>
      <h3>{q.prompt}</h3>
      {q.kind === "step"
        ? q.stepInput && <p>Input: <span className="mono">{q.stepInput}</span></p>
        : <p>{sourceLabel}: <span className="mono">{q.source}</span></p>}
      {q.hint && <p>{q.kind === "final" ? "Formula for the first letter" : "Formula"}: <span className="mono">{q.hint}</span></p>}
      <div className="row">
        <input ref={input} className="rl-answer mono" value={given} autoFocus autoComplete="off" spellCheck={false}
          maxLength={200} placeholder={locked ? "Locked..." : "Your answer"} aria-label="Your answer" disabled={locked}
          onChange={(e) => { setGiven(e.target.value); setMessage(undefined); ping(); }} />
        <button type="submit" className="primary" disabled={busy || locked}>
          {locked ? `Locked ${(lockLeft / 1000).toFixed(1)} s` : "Submit"}
        </button>
      </div>
      {message && <p className={message.startsWith("✗") ? "rl-bad" : "error"} style={{ marginBottom: 0 }}>{message}</p>}
    </form>
  );
}

function Reveal({ state, d, serverNow }: { state: RoomState; d: DuelState; serverNow: () => number }) {
  useTick(200);
  const last = d.results[d.results.length - 1];
  const next = d.nextAt ? Math.max(0, Math.ceil((d.nextAt - serverNow()) / 1000)) : 0;
  if (!last) return <div className="card"><p className="muted">Loading the next question...</p></div>;
  const iWon = last.winnerId === state.me!.id;
  return (
    <div className="card" style={{ textAlign: "center" }}>
      <h2 style={{ marginTop: 0 }} className={last.winnerId === null ? "" : iWon ? "rl-ok" : "rl-bad"}>
        {last.winnerId === null ? "Time's up, nobody scores." : iWon ? "You got it!" : `${last.winnerName} got it first.`}
      </h2>
      <p>The answer was <span className="mono">{last.answer}</span>{last.winnerId !== null && ` (${secs(last.timeMs)})`}.</p>
      <p className="muted" style={{ marginBottom: 0 }}>Next question in {next}...</p>
    </div>
  );
}

function DuelEnd({ state, d, onRematch }: { state: RoomState; d: DuelState; onRematch: () => void }) {
  const me = state.me!;
  const opp = d.opponent;
  const mine = d.scores[String(me.id)] ?? 0;
  const theirs = opp ? d.scores[String(opp.id)] ?? 0 : 0;
  const headline = d.winnerId === null ? "It's a draw!" : d.winnerId === me.id ? "You win!" : `${opp?.name ?? "Your opponent"} wins!`;
  return (
    <div className="card">
      <h2 style={{ marginTop: 0, textAlign: "center" }}>{headline}</h2>
      <p style={{ textAlign: "center", fontSize: 24 }}><b>{mine}</b> : <b>{theirs}</b></p>
      <div style={{ overflowX: "auto" }}>
        <table className="rl-table">
          <thead><tr><th>#</th><th>Question</th><th>Answer</th><th>Point</th><th className="rl-num">Time</th></tr></thead>
          <tbody>
            {d.results.map((r) => (
              <tr key={r.index}>
                <td>{r.index + 1}</td>
                <td>{r.cipherName}: {r.prompt}</td>
                <td className="mono">{r.answer}</td>
                <td className={r.winnerId === me.id ? "rl-ok" : r.winnerId === null ? "muted" : ""}>
                  {r.winnerId === null ? "nobody" : r.winnerId === me.id ? "you" : r.winnerName}
                </td>
                <td className="rl-num">{r.winnerId === null ? "time up" : secs(r.timeMs)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p style={{ textAlign: "center", marginBottom: 0 }}>
        <button type="button" className="primary" onClick={onRematch}>Rematch</button>
      </p>
      <p className="muted" style={{ textAlign: "center", marginBottom: 0 }}>
        Rematch takes you both back to the Ready lobby with new questions.
      </p>
    </div>
  );
}

// -------------------------------------------------------------------- chat
function Chat({ code, token, meId, d, refresh }: {
  code: string; token: string; meId: number; d: DuelState; refresh: () => Promise<void>;
}) {
  const [text, setText] = useState("");
  const [error, setError] = useState<string>();
  const [cooling, setCooling] = useState(false);
  const list = useRef<HTMLDivElement>(null);
  const ping = useTypingPing(code, token, "chat");
  const opp = d.opponent;

  useEffect(() => {
    const el = list.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [d.messages.length]);

  async function send(message: string) {
    if (cooling) return;
    const clean = message.trim();
    if (!clean) return;
    setError(undefined); setCooling(true);
    window.setTimeout(() => setCooling(false), 1000);
    try {
      await roomsApi.chat(code, clean, token);
      if (message === text) setText("");
      refresh();
    } catch (e) {
      setError(errorText(e));
    }
  }

  return (
    <div className="card">
      <h3 style={{ marginTop: 0 }}>Chat</h3>
      <div className="rl-chat-list" ref={list} aria-live="polite">
        {d.messages.length === 0 && <p className="muted" style={{ margin: 0 }}>No messages yet. Say hi!</p>}
        {/* messages are rendered as plain text: React escapes them, nothing is parsed as HTML */}
        {d.messages.map((m) => (
          <div key={m.id} className={`rl-msg${m.fromId === meId ? " rl-mine" : ""}`}>
            <b>{m.fromId === meId ? "You" : m.name}:</b> {m.text}
          </div>
        ))}
      </div>
      <div style={{ minHeight: 22 }}>
        {opp?.typingChat && <span className="muted">{opp.name} is typing <TypingDots label={`${opp.name} is typing a message`} /></span>}
      </div>
      <div className="row" style={{ gap: 6, marginBottom: 8 }}>
        {d.quickMessages.map((q) => (
          <button type="button" key={q} onClick={() => send(q)} disabled={cooling} style={{ padding: "2px 8px" }}>{q}</button>
        ))}
      </div>
      <form className="row" style={{ gap: 6 }} onSubmit={(e) => { e.preventDefault(); send(text); }}>
        <input value={text} maxLength={200} placeholder="Message" aria-label="Chat message" style={{ flex: 1, minWidth: 0 }}
          onChange={(e) => { setText(e.target.value); if (e.target.value) ping(); }} />
        <button type="submit" disabled={cooling || !text.trim()}>Send</button>
      </form>
      <p className="muted" style={{ margin: "4px 0 0", fontSize: 12 }}>{text.length} / 200</p>
      {error && <p className="error" style={{ marginBottom: 0 }}>{error}</p>}
    </div>
  );
}
