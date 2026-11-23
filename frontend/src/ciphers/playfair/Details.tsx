const cellStyle = { border: "1px solid var(--border)", padding: "8px 12px", textAlign: "center" as const, fontFamily: "ui-monospace, monospace", fontSize: 18 };
export default function Details({ details }: { details: { matrix?: string[][]; key_cells?: number[][]; conventions?: string[] } }) {
  if (!details?.matrix) return null;
  const keyCells = new Set((details.key_cells ?? []).map(([r, c]) => r + ":" + c));
  return <div><h3>Playfair matrix</h3><table style={{ borderCollapse: "collapse" }} aria-label="Playfair 5 by 5 matrix"><tbody>
    {details.matrix.map((row, r) => <tr key={r}>{row.map((letter, c) => { const fromKey = keyCells.has(r + ":" + c); return <td key={c} style={{ ...cellStyle, background: fromKey ? "var(--accent)" : "var(--surface)", color: fromKey ? "var(--accent-text)" : "var(--text)", fontWeight: fromKey ? 700 : 400 }}>{letter}</td>; })}</tr>)}
  </tbody></table><p className="muted">Highlighted cells came from the key.</p><h4>Conventions</h4><ul>{(details.conventions ?? []).map((rule) => <li key={rule}>{rule}</li>)}</ul></div>;
}
