// Professor side: /teach (create a room, my rooms) and /teach?room=CODE (host screen).
import { type FormEvent, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { listCiphers } from "../../core/api";
import type { CipherInfo } from "../../core/types";
import "../play/rooms.css";
import { AssignmentBuilder, AssignmentsCard } from "./Assignment";
import { Leaderboard, OfflineBanner, Podium, Review, Timer } from "../play/RoomWidgets";
import {
  type MyRoom, type RoomMode, type RoomState, RoomError, OFFLINE,
  cleanCode, roomsApi, teacherToken, useRoomState, useTeacherToken,
} from "../play/roomsApi";

export default function Teach() {
  const [params, setParams] = useSearchParams();
  const code = cleanCode(params.get("room") ?? "");
  const assignment = Number(params.get("assignment"));
  if (code) return <HostRoom key={code} code={code} />;
  if (Number.isInteger(assignment) && assignment > 0) return <AssignmentBuilder key={assignment} id={assignment} />;
  return <TeachHome open={(c) => setParams({ room: c })} openAssignment={(id) => setParams({ assignment: String(id) })} />;
}

const errorText = (e: unknown) => (e instanceof RoomError ? e.message : OFFLINE);

// ------------------------------------------------------------------- home
function TeachHome({ open, openAssignment }: { open: (code: string) => void; openAssignment: (id: number) => void }) {
  const [token, setToken] = useState<string | null>(null);
  const [error, setError] = useState<string>();

  useEffect(() => {
    teacherToken().then(setToken).catch((e) => setError(errorText(e)));
  }, []);

  return (
    <div>
      <h1>Teach</h1>
      <p className="muted">
        Create a room, show the join code to your students, and start when everyone is in.
        Anyone can host. Log in to keep your rooms on every device; as a guest, this browser remembers them.
      </p>
      {error && <div className="rl-banner">{error}</div>}
      {token && <CreateRoom token={token} onCreated={open} />}
      {token && <MyRooms token={token} />}
      {token && <AssignmentsCard token={token} open={openAssignment} />}
    </div>
  );
}

const MODE_LABELS: Record<RoomMode, string> = {
  competition: "Competition: everyone answers at their own pace, live leaderboard",
  duel: "Duel: 1 v 1, students create these themselves on the Play page",
  exam: "Exam: no feedback, results for the professor (later piece)",
};
const AVAILABLE: RoomMode[] = ["competition"];

function CreateRoom({ token, onCreated }: { token: string; onCreated: (code: string) => void }) {
  const [ciphers, setCiphers] = useState<CipherInfo[] | null>(null);
  const [title, setTitle] = useState("");
  const [mode, setMode] = useState<RoomMode>("competition");
  const [chosen, setChosen] = useState<string[]>([]);
  const [count, setCount] = useState("10");
  const [minutes, setMinutes] = useState("10");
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

  const toggle = (id: string) =>
    setChosen(chosen.includes(id) ? chosen.filter((c) => c !== id) : [...chosen, id]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (chosen.length === 0) { setError("Choose at least one cipher."); return; }
    setBusy(true);
    try {
      const r = await roomsApi.create(
        { title, mode, ciphers: chosen, count: Number(count), timeLimitMin: Number(minutes) }, token);
      onCreated(r.code);
    } catch (err) {
      setError(errorText(err));
      setBusy(false);
    }
  }

  return (
    <form className="card rl-form" onSubmit={submit} style={{ maxWidth: "none" }}>
      <h3 style={{ margin: 0 }}>New room</h3>
      <label>Title
        <input value={title} maxLength={60} placeholder="Week 3 quiz: affine and mono"
          onChange={(e) => setTitle(e.target.value)} />
      </label>
      <label>Mode
        <select value={mode} onChange={(e) => setMode(e.target.value as RoomMode)}>
          {(Object.keys(MODE_LABELS) as RoomMode[]).map((m) => (
            <option key={m} value={m} disabled={!AVAILABLE.includes(m)}>{MODE_LABELS[m]}</option>
          ))}
        </select>
      </label>
      <div>
        <div style={{ marginBottom: 4 }}>Ciphers (each question uses one of them at random)</div>
        {ciphers === null ? <span className="muted">Loading ciphers...</span> : (
          <div className="row">
            {ciphers.map((c) => (
              <label key={c.id} className="row" style={{ gap: 4 }}>
                <input type="checkbox" checked={chosen.includes(c.id)} onChange={() => toggle(c.id)} />
                {c.name}
              </label>
            ))}
          </div>
        )}
      </div>
      <div className="row">
        <label>Number of questions (1-30)
          <input type="number" min={1} max={30} value={count} style={{ width: 100 }}
            onChange={(e) => setCount(e.target.value)} />
        </label>
        <label>Time limit in minutes (1-60)
          <input type="number" min={1} max={60} value={minutes} style={{ width: 100 }}
            onChange={(e) => setMinutes(e.target.value)} />
        </label>
      </div>
      <div><button type="submit" className="primary" disabled={busy || !ciphers}>{busy ? "Creating..." : "Create room"}</button></div>
      {error && <p className="error" style={{ margin: 0 }}>{error}</p>}
    </form>
  );
}

function MyRooms({ token }: { token: string }) {
  const [rooms, setRooms] = useState<MyRoom[] | null>(null);
  const [error, setError] = useState<string>();
  useEffect(() => {
    roomsApi.mine(token).then((r) => setRooms(r.rooms)).catch((e) => setError(errorText(e)));
  }, [token]);

  return (
    <div className="card">
      <h3 style={{ marginTop: 0 }}>My rooms</h3>
      {error && <p className="error">{error}</p>}
      {rooms && rooms.length === 0 && <p className="muted" style={{ marginBottom: 0 }}>No rooms yet. Create one above.</p>}
      {rooms && rooms.length > 0 && (
        <table className="rl-table">
          <thead><tr><th>Code</th><th>Title</th><th>Mode</th><th>Status</th><th className="rl-num">Players</th></tr></thead>
          <tbody>
            {rooms.map((r) => (
              <tr key={r.code}>
                <td className="mono"><Link to={`/teach?room=${r.code}`}>{r.code}</Link></td>
                <td>{r.title}</td>
                <td>{r.mode}</td>
                <td><span className={`rl-tag${r.status === "running" ? " rl-live" : ""}`}>{r.status}</span></td>
                <td className="rl-num">{r.players}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

// ------------------------------------------------------------------- host
function HostRoom({ code }: { code: string }) {
  const { token, error: tokenError } = useTeacherToken();
  const { state, error, refresh, serverNow } = useRoomState(code, token);
  const [actionError, setActionError] = useState<string>();
  const [busy, setBusy] = useState(false);

  async function act(fn: () => Promise<unknown>) {
    setBusy(true); setActionError(undefined);
    try { await fn(); await refresh(); } catch (e) { setActionError(errorText(e)); } finally { setBusy(false); }
  }

  const back = <Link to="/teach">&larr; All my rooms</Link>;
  if (tokenError) return <div><p>{back}</p><h1>Room {code}</h1><div className="rl-banner">{tokenError.message}</div></div>;
  if (!token) return <div><p>{back}</p><h1>Room {code}</h1><p className="muted">Connecting...</p></div>;
  if (error?.fatal) {
    const why = error.status === 403
      ? "Only the person who created this room can control it. Log in with the account that created it, or open it in the browser it was made in."
      : error.message;
    return <div><p>{back}</p><h1>Room {code}</h1><div className="rl-banner">{why}</div></div>;
  }
  if (!state) return <div><p>{back}</p><h1>Room {code}</h1><OfflineBanner error={error} /><p className="muted">Connecting...</p></div>;

  const { room } = state;
  return (
    <div>
      <p>{back}</p>
      <OfflineBanner error={error} />
      <div className="rl-head">
        <div>
          <h1 style={{ marginBottom: 4 }}>{room.title}</h1>
          <p className="muted" style={{ marginTop: 0 }}>
            {room.mode} · {room.count} questions · {Math.round((room.timeLimitS ?? 0) / 60)} min ·{" "}
            <span className={`rl-tag${room.status === "running" ? " rl-live" : ""}`}>{room.status}</span>
          </p>
        </div>
        {room.status === "running" && <Timer endsAt={room.endsAt} serverNow={serverNow} />}
      </div>
      {actionError && <div className="rl-banner">{actionError}</div>}
      {room.status === "lobby" && <HostLobby state={state} busy={busy}
        onStart={() => act(() => roomsApi.start(code, token))}
        onKick={(id, name) => { if (window.confirm(`Remove ${name} from the room?`)) act(() => roomsApi.kick(code, id, token)); }}
        onEnd={() => { if (window.confirm("Close this room without playing?")) act(() => roomsApi.end(code, token)); }} />}
      {room.status === "running" && <HostRunning state={state} busy={busy}
        onEnd={() => { if (window.confirm("End the room now? The podium is shown to everyone.")) act(() => roomsApi.end(code, token)); }} />}
      {room.status === "ended" && <HostEnded state={state} />}
    </div>
  );
}

function HostLobby({ state, busy, onStart, onKick, onEnd }: {
  state: RoomState; busy: boolean; onStart: () => void; onKick: (id: number, name: string) => void; onEnd: () => void;
}) {
  const link = `${window.location.origin}/play?room=${state.room.code}`;
  return (
    <>
      <div className="card" style={{ textAlign: "center" }}>
        <p className="muted" style={{ margin: 0 }}>Go to <b>{window.location.host}/play</b> and enter</p>
        <div className="rl-code" aria-label="Join code">{state.room.code}</div>
        <p className="muted" style={{ margin: 0 }}>or open <span className="mono">{link}</span></p>
      </div>
      <div className="card">
        <div className="rl-head">
          <h3 style={{ margin: 0 }}>Lobby: {state.players.length} joined</h3>
          <div className="row">
            <button type="button" onClick={onEnd} disabled={busy}>Close room</button>
            <button type="button" className="primary" onClick={onStart} disabled={busy || state.players.length === 0}>
              {busy ? "Working..." : "Start"}
            </button>
          </div>
        </div>
        {state.players.length === 0
          ? <p className="muted">Waiting for students to join...</p>
          : (
            <div className="rl-chips">
              {state.players.map((p) => (
                <span key={p.id} className="rl-chip">
                  {p.name}
                  <button type="button" title={`Remove ${p.name}`} aria-label={`Remove ${p.name}`}
                    onClick={() => onKick(p.id, p.name)} disabled={busy}>&times;</button>
                </span>
              ))}
            </div>
          )}
      </div>
    </>
  );
}

function HostRunning({ state, busy, onEnd }: { state: RoomState; busy: boolean; onEnd: () => void }) {
  const done = state.leaderboard.filter((r) => r.finished).length;
  return (
    <div className="card">
      <div className="rl-head">
        <h2 style={{ margin: 0 }}>Live leaderboard</h2>
        <div className="row">
          <span className="muted">{done} of {state.leaderboard.length} finished · room {state.room.code}</span>
          <button type="button" onClick={onEnd} disabled={busy}>End room now</button>
        </div>
      </div>
      <Leaderboard rows={state.leaderboard} count={state.room.count} big />
    </div>
  );
}

function HostEnded({ state }: { state: RoomState }) {
  return (
    <>
      <div className="card">
        <h2 style={{ marginTop: 0, textAlign: "center" }}>Podium</h2>
        <Podium rows={state.podium ?? []} />
      </div>
      <div className="card">
        <h3 style={{ marginTop: 0 }}>Final leaderboard</h3>
        <Leaderboard rows={state.leaderboard} count={state.room.count} big />
      </div>
      {state.review && state.review.length > 0 && (
        <details className="card">
          <summary><b>Questions and answers</b></summary>
          <Review items={state.review} />
        </details>
      )}
    </>
  );
}
