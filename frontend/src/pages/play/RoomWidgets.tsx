// Pieces shared by the student (/play) and professor (/teach) screens.
import type { BoardRow, ReviewItem, RoomError } from "./roomsApi";
import { clock, secs, useTick } from "./roomsApi";

export function OfflineBanner({ error }: { error: RoomError | null }) {
  if (!error || error.reason !== "offline") return null;
  return <div className="rl-banner" role="status">{error.message}</div>;
}

export function Timer({ endsAt, serverNow }: { endsAt: number | null; serverNow: () => number }) {
  useTick(250);
  if (!endsAt) return null;
  const left = endsAt - serverNow();
  return <span className={`rl-timer${left < 30_000 ? " rl-low" : ""}`} aria-label="Time left">{clock(left)}</span>;
}

export function Leaderboard({ rows, count, meId, big, limit }: {
  rows: BoardRow[]; count: number; meId?: number; big?: boolean; limit?: number;
}) {
  if (rows.length === 0) return <p className="muted">Nobody has joined yet.</p>;
  let shown = limit ? rows.slice(0, limit) : rows;
  const me = rows.find((r) => r.id === meId);
  if (me && !shown.includes(me)) shown = [...shown, me];
  return (
    <table className={`rl-table${big ? " rl-big" : ""}`}>
      <thead>
        <tr><th>#</th><th>Name</th><th className="rl-num">Correct</th><th>Progress</th><th className="rl-num">Time</th></tr>
      </thead>
      <tbody>
        {shown.map((r) => (
          <tr key={r.id} className={r.id === meId ? "rl-me" : ""}>
            <td>{r.rank}</td>
            <td>{r.name}{r.id === meId && " (you)"}</td>
            <td className="rl-num">{r.correct}</td>
            <td>
              <div className="rl-bar" title={`${r.answered} of ${count} answered`}>
                <div style={{ width: `${count ? (100 * r.answered) / count : 0}%` }} />
              </div>
            </td>
            <td className="rl-num">{secs(r.timeMs)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function Podium({ rows }: { rows: BoardRow[] }) {
  if (rows.length === 0) return <p className="muted">Nobody answered, so there is no podium.</p>;
  // classic layout: 2nd - 1st - 3rd
  const places = [rows[1], rows[0], rows[2]];
  const heights = [110, 150, 80];
  const labels = ["2nd", "1st", "3rd"];
  return (
    <div className="rl-podium" aria-label="Podium">
      {places.map((r, i) => r ? (
        <div key={r.id} className={`rl-place${i === 1 ? " rl-first" : ""}`}>
          <div className="rl-name">{r.name}</div>
          <div className="rl-step" style={{ height: heights[i] }}>
            {labels[i]}
            <small>{r.correct} correct · {secs(r.timeMs)}</small>
          </div>
        </div>
      ) : <div key={`empty-${i}`} className="rl-place" />)}
    </div>
  );
}

export function Review({ items, showMine }: { items: ReviewItem[]; showMine?: boolean }) {
  if (items.length === 0) return null;
  return (
    <div style={{ overflowX: "auto" }}>
      <table className="rl-table">
        <thead>
          <tr>
            <th>#</th><th>Cipher</th><th>Question</th><th>Key</th>
            {showMine && <th>Your answer</th>}<th>Correct answer</th>
          </tr>
        </thead>
        <tbody>
          {items.map((q) => (
            <tr key={q.index}>
              <td>{q.index + 1}</td>
              <td>{q.cipherName}</td>
              <td>
                {q.prompt}
                {q.kind === "step" && q.stepInput && <> (input <span className="mono">{q.stepInput}</span>)</>}
              </td>
              <td className="mono">{q.keyText}</td>
              {showMine && (
                <td className={q.mine ? (q.mine.correct ? "rl-ok" : "rl-bad") : "muted"}>
                  {q.mine ? `${q.mine.correct ? "✓" : "✗"} ${q.mine.given}` : "not answered"}
                </td>
              )}
              <td className="mono">{q.answer}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
