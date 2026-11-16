// Two-row substitution table: plain alphabet on top, cipher alphabet below.
const cell = {
  border: "1px solid var(--border)",
  padding: "4px 0",
  width: "3.6%",
  textAlign: "center" as const,
  fontFamily: "ui-monospace, monospace",
};

export default function Details({ details }: { details: { plain: string; cipher: string } }) {
  if (!details?.plain || !details?.cipher) return null;
  return (
    <div style={{ overflowX: "auto" }}>
      <h3>Substitution table</h3>
      <table style={{ borderCollapse: "collapse", width: "100%", minWidth: 560 }}>
        <tbody>
          <tr>
            <th style={{ ...cell, width: "auto", padding: "4px 8px", color: "var(--muted)" }}>Plain</th>
            {[...details.plain].map((ch, i) => <td key={i} style={cell}>{ch}</td>)}
          </tr>
          <tr>
            <th style={{ ...cell, width: "auto", padding: "4px 8px", color: "var(--muted)" }}>Cipher</th>
            {[...details.cipher].map((ch, i) => (
              <td key={i} style={{ ...cell, background: "var(--code-bg)", fontWeight: 600 }}>{ch}</td>
            ))}
          </tr>
        </tbody>
      </table>
    </div>
  );
}
