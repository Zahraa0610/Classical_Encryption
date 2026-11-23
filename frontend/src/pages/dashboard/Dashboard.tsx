import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listAttempts, listCiphers } from "../../core/api";
import type { Attempt, CipherInfo } from "../../core/types";
import { MIN_QUESTIONS, fmtSeconds, overall, statsByCipher, weakestCipher } from "./stats";

function Bar({ value }: { value: number | null }) {
  return (
    <div style={{ background: "var(--code-bg)", borderRadius: 3, height: 10, width: 120 }}>
      <div style={{ background: "var(--accent)", borderRadius: 3, height: 10, width: `${value ?? 0}%` }} />
    </div>
  );
}

export default function Dashboard() {
  const [attempts, setAttempts] = useState<Attempt[] | null>(null);
  const [ciphers, setCiphers] = useState<CipherInfo[]>([]);
  const [error, setError] = useState<string>();

  useEffect(() => {
    Promise.all([listAttempts(), listCiphers()])
      .then(([a, c]) => { setAttempts(Array.isArray(a) ? a : []); setCiphers(Array.isArray(c) ? c : []); })
      .catch(() => setError("Could not load your results. Is the Flask server running?"));
  }, []);

  if (error) return <div><h1>Dashboard</h1><p className="error">{error}</p></div>;
  if (!attempts) return <div><h1>Dashboard</h1><p className="muted">Loading...</p></div>;

  const name = (id: string) => ciphers.find((c) => c.id === id)?.name ?? id;
  const stats = statsByCipher(attempts);
  const weakest = weakestCipher(stats);
  const total = overall(attempts);
  const untried = ciphers.filter((c) => !stats.some((s) => s.cipherId === c.id));

  if (attempts.length === 0) {
    return (
      <div>
        <h1>Dashboard</h1>
        <div className="card">
          <h2>No training results yet</h2><p className="muted">Complete a practice run or speed test to see your accuracy and results by cipher. Workbench experiments do not save training results.</p><div className="row"><Link className="button primary" to="/practice">Start practice</Link><Link className="button" to="/speedtest">Set up a speed test</Link></div>
        </div>
      </div>
    );
  }

  return (
    <div>
      <h1>Dashboard</h1>
      <p className="muted">Saved practice and speed-test results. This guest session is shared on the server and resets when it restarts.</p>
      <div className="card">
        <div className="row" style={{ gap: 32 }}>
          <div><div className="muted">Attempts</div><h2 style={{ margin: 0 }}>{total.attempts}</h2></div>
          <div><div className="muted">Questions answered</div><h2 style={{ margin: 0 }}>{total.total}</h2></div>
          <div><div className="muted">Overall accuracy</div><h2 style={{ margin: 0 }}>{total.accuracy === null ? "-" : `${total.accuracy}%`}</h2></div>
        </div>
      </div>

      <div className="card" style={{ borderColor: "var(--accent)" }}>
        <h3 style={{ marginTop: 0 }}>Practise this next</h3>
        {weakest ? (
          <p>
            Your weakest cipher is <b>{name(weakest.cipherId)}</b> ({weakest.accuracy}% correct over{" "}
            {weakest.total} questions). <Link to={`/cipher/${weakest.cipherId}`}>Review it step by step</Link>{" "}
            or take a <Link to="/speedtest">Speed Test</Link>.
          </p>
        ) : (
          <p className="muted">Answer at least {MIN_QUESTIONS} questions on a cipher to get a recommendation.</p>
        )}
        {untried.length > 0 && (
          <p className="muted">Not tried yet: {untried.map((c, i) => (
            <span key={c.id}>{i > 0 && ", "}<Link to={`/cipher/${c.id}`}>{c.name}</Link></span>
          ))}.</p>
        )}
      </div>

      <div className="card" style={{ overflowX: "auto" }}>
        <h3 style={{ marginTop: 0 }}>Per cipher</h3>
        <table style={{ width: "100%", borderCollapse: "collapse" }}>
          <thead>
            <tr className="muted" style={{ textAlign: "left" }}>
              <th>Cipher</th><th>Attempts</th><th>Correct</th><th>Accuracy</th>
              <th>Best speed test</th><th>Latest speed test</th>
            </tr>
          </thead>
          <tbody>
            {stats.map((s) => (
              <tr key={s.cipherId} style={{ borderTop: "1px solid var(--border)",
                fontWeight: weakest?.cipherId === s.cipherId ? 700 : 400 }}>
                <td style={{ padding: "6px 0" }}><Link to={`/cipher/${s.cipherId}`}>{name(s.cipherId)}</Link></td>
                <td>{s.attempts}</td>
                <td>{s.correct} / {s.total}</td>
                <td><div className="row" style={{ gap: 8 }}><Bar value={s.accuracy} />{s.accuracy === null ? "-" : `${s.accuracy}%`}</div></td>
                <td>{fmtSeconds(s.bestMsPerQuestion)}{s.bestMsPerQuestion !== null && " / question"}</td>
                <td>{fmtSeconds(s.latestMsPerQuestion)}{s.latestMsPerQuestion !== null && " / question"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="muted" style={{ marginBottom: 0 }}>
          Speed-test times are average seconds per question, so tests of different lengths compare fairly.
        </p>
      </div>
    </div>
  );
}
