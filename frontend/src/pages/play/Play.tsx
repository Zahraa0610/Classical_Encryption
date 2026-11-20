// Student side of rooms: /play (join) and /play?room=CODE (lobby, game, podium).
import { type FormEvent, useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import "./rooms.css";
import { CreateDuel, DuelRoom } from "./Duel";
import { Leaderboard, OfflineBanner, Podium, Review, Timer } from "./RoomWidgets";
import {
  type PlayerSession, type PublicQuestion, type RoomState, RoomError, OFFLINE,
  cleanCode, forgetPlayer, loadPlayer, roomsApi, savePlayer, useRoomState,
} from "./roomsApi";

export default function Play() {
  const [params, setParams] = useSearchParams();
  const code = cleanCode(params.get("room") ?? "");
  // key: a new code means a fresh screen with fresh state
  return <PlayFor key={code} code={code} go={(c) => setParams(c ? { room: c } : {})} />;
}

function PlayFor({ code, go }: { code: string; go: (code: string | null) => void }) {
  const [session, setSession] = useState<PlayerSession | null>(() => (code ? loadPlayer(code) : null));
  const [notice, setNotice] = useState<string>();

  if (!code || !session) {
    return (
      <JoinScreen initialCode={code} notice={notice}
        onJoined={(c, s) => { savePlayer(c, s); setNotice(undefined); if (c === code) setSession(s); else go(c); }} />
    );
  }
  return (
    <PlayerRoom code={code} session={session}
      onLost={(message) => { forgetPlayer(code); setNotice(message); setSession(null); }}
      onLeave={() => { forgetPlayer(code); go(null); }} />
  );
}

// ------------------------------------------------------------------- join
function JoinScreen({ initialCode, notice, onJoined }: {
  initialCode: string; notice?: string; onJoined: (code: string, s: PlayerSession) => void;
}) {
  const [code, setCode] = useState(initialCode);
  const [name, setName] = useState("");
  const [error, setError] = useState<string>();
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    const c = cleanCode(code);
    if (c.length !== 6) { setError("The room code has 6 characters, for example K7M2QX."); return; }
    if (!name.trim()) { setError("Type a display name."); return; }
    setBusy(true);
    try {
      const r = await roomsApi.join(c, name);
      onJoined(r.code, { token: r.token, playerId: r.playerId, name: r.name });
    } catch (err) {
      setError(err instanceof RoomError ? err.message : OFFLINE);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <h1>Play</h1>
      <p className="muted">Join a room your professor created. You only need the 6-character code.</p>
      {notice && <div className="rl-banner">{notice}</div>}
      <form className="card rl-form" onSubmit={submit}>
        <label>Room code
          <input className="mono" value={code} autoFocus={!initialCode} maxLength={9} autoComplete="off"
            spellCheck={false} placeholder="K7M2QX" style={{ fontSize: 24, letterSpacing: 4, textTransform: "uppercase" }}
            onChange={(e) => setCode(e.target.value)} />
        </label>
        <label>Display name (shown on the leaderboard)
          <input value={name} autoFocus={!!initialCode} maxLength={20} autoComplete="nickname"
            onChange={(e) => setName(e.target.value)} />
        </label>
        <div><button type="submit" className="primary" disabled={busy}>{busy ? "Joining..." : "Join"}</button></div>
        {error && <p className="error" style={{ margin: 0 }}>{error}</p>}
      </form>
      {!initialCode && <CreateDuel onCreated={onJoined} />}
    </div>
  );
}

// ------------------------------------------------------------------- room
function PlayerRoom({ code, session, onLost, onLeave }: {
  code: string; session: PlayerSession; onLost: (message: string) => void; onLeave: () => void;
}) {
  const { state, error, refresh, serverNow } = useRoomState(code, session.token);

  useEffect(() => {
    if (error?.fatal) {
      onLost(error.status === 404 ? `There is no room with the code ${code} any more.` : error.message);
    }
  }, [error]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!state) {
    return (
      <div>
        <h1>Room {code}</h1>
        <OfflineBanner error={error} />
        <p className="muted">Connecting...</p>
      </div>
    );
  }

  if (state.room.mode === "duel") {
    return <DuelRoom code={code} session={session} state={state} error={error} refresh={refresh}
      serverNow={serverNow} onLeave={onLeave} />;
  }

  const { room } = state;
  const leave = async () => {
    try { await roomsApi.leave(code, session.token); } catch { /* already gone or offline */ }
    onLeave();
  };
  return (
    <div>
      <OfflineBanner error={error} />
      <div className="rl-head">
        <div>
          <h1 style={{ marginBottom: 4 }}>{room.title}</h1>
          <p className="muted" style={{ marginTop: 0 }}>Room {room.code} · playing as <b>{session.name}</b></p>
        </div>
        {room.status === "running" && <Timer endsAt={room.endsAt} serverNow={serverNow} />}
      </div>
      {room.status === "lobby" && <Lobby state={state} onLeave={leave} />}
      {room.status === "running" && <Running state={state} code={code} token={session.token} refresh={refresh} />}
      {room.status === "ended" && <Ended state={state} onLeave={onLeave} />}
    </div>
  );
}

function Lobby({ state, onLeave }: { state: RoomState; onLeave: () => void }) {
  return (
    <div className="card">
      <h3 style={{ marginTop: 0 }}>You're in! Waiting for the professor to start...</h3>
      <p className="muted">
        {state.room.count} questions, {Math.round((state.room.timeLimitS ?? 0) / 60)} minutes in total. Answer at
        your own pace: most correct answers wins, and the fastest time breaks a tie.
      </p>
      <p className="muted" style={{ marginBottom: 0 }}>{state.players.length} in the room:</p>
      <div className="rl-chips">
        {state.players.map((p) => (
          <span key={p.id} className={`rl-chip${p.id === state.me?.id ? " rl-me" : ""}`}>
            {p.name}{p.id === state.me?.id && " (you)"}
          </span>
        ))}
      </div>
      <button type="button" onClick={onLeave}>Leave</button>
    </div>
  );
}

function Running({ state, code, token, refresh }: {
  state: RoomState; code: string; token: string; refresh: () => Promise<void>;
}) {
  const [last, setLast] = useState<{ index: number; correct: boolean } | null>(null);
  const me = state.me!;
  const q = state.question;

  return (
    <div className="rl-grid">
      <div>
        {last && (
          <p className={last.correct ? "rl-ok" : "rl-bad"} role="status">
            {last.correct ? "✓" : "✗"} Question {last.index + 1} was {last.correct ? "correct" : "wrong"}.
            {!last.correct && " The right answers are shown at the end."}
          </p>
        )}
        {q && !me.finished ? (
          <QuestionCard key={q.index} q={q} count={state.room.count} code={code} token={token}
            onAnswered={(r) => { setLast(r); refresh(); }} onStale={refresh} />
        ) : (
          <div className="card">
            <h3 style={{ marginTop: 0 }}>All done!</h3>
            <p className="muted" style={{ marginBottom: 0 }}>
              You answered all {state.room.count} questions. The podium appears when everyone has
              finished, the time runs out, or the professor ends the room.
            </p>
          </div>
        )}
      </div>
      <div className="card">
        <h3 style={{ marginTop: 0 }}>Leaderboard</h3>
        <Leaderboard rows={state.leaderboard} count={state.room.count} meId={me.id} limit={5} />
      </div>
    </div>
  );
}

function QuestionCard({ q, count, code, token, onAnswered, onStale }: {
  q: PublicQuestion; count: number; code: string; token: string;
  onAnswered: (r: { index: number; correct: boolean }) => void; onStale: () => void;
}) {
  const [given, setGiven] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const input = useRef<HTMLInputElement>(null);

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (busy) return;
    if (!given.trim()) { setError("Type an answer first."); return; }
    setBusy(true);
    try {
      const r = await roomsApi.answer(code, q.index, given, token);
      onAnswered({ index: r.index, correct: r.correct });
    } catch (err) {
      const re = err instanceof RoomError ? err : null;
      setError(re?.message ?? OFFLINE);
      if (re && (re.reason === "wrong_question" || re.reason === "ended")) onStale();
      setBusy(false);
      input.current?.focus();
    }
  }

  const sourceLabel = q.direction === "decrypt" ? "Ciphertext" : "Plaintext";
  return (
    <form className="card" onSubmit={submit}>
      <p className="muted" style={{ marginTop: 0 }}>Question {q.index + 1} of {count} · {q.cipherName}</p>
      <p>Key: <span className="mono">{q.keyText}</span></p>
      <h3>{q.prompt}</h3>
      {q.kind === "step"
        ? q.stepInput && <p>Input: <span className="mono">{q.stepInput}</span></p>
        : <p>{sourceLabel}: <span className="mono">{q.source}</span></p>}
      {q.hint && <p>{q.kind === "final" ? "Formula for the first letter" : "Formula"}: <span className="mono">{q.hint}</span></p>}
      <div className="row">
        <input ref={input} className="rl-answer mono" value={given} autoFocus autoComplete="off" spellCheck={false}
          maxLength={200} placeholder="Your answer" aria-label="Your answer"
          onChange={(e) => { setGiven(e.target.value); setError(undefined); }} />
        <button type="submit" className="primary" disabled={busy}>{busy ? "Checking..." : "Submit"}</button>
      </div>
      <p className="muted" style={{ marginBottom: 0 }}>Upper/lower case and spaces around your answer don't matter.</p>
      {error && <p className="error" style={{ marginBottom: 0 }}>{error}</p>}
    </form>
  );
}

function Ended({ state, onLeave }: { state: RoomState; onLeave: () => void }) {
  const me = state.leaderboard.find((r) => r.id === state.me?.id);
  return (
    <>
      <div className="card">
        <h2 style={{ marginTop: 0, textAlign: "center" }}>Final results</h2>
        <Podium rows={state.podium ?? []} />
        {me && (
          <p style={{ textAlign: "center" }}>
            You finished <b>#{me.rank}</b> of {state.leaderboard.length} with {me.correct} of {state.room.count} correct.
          </p>
        )}
      </div>
      <div className="card">
        <h3 style={{ marginTop: 0 }}>Leaderboard</h3>
        <Leaderboard rows={state.leaderboard} count={state.room.count} meId={state.me?.id} />
      </div>
      <div className="card">
        <h3 style={{ marginTop: 0 }}>Your answers</h3>
        <Review items={state.review ?? []} showMine />
      </div>
      <button type="button" onClick={onLeave}>Join another room</button>
    </>
  );
}
