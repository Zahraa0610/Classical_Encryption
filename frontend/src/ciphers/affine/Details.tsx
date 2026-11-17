interface AffineDetails { a: number; b: number; a_inverse: number; plain: string; cipher: string }

const cell = {
  border: "1px solid var(--border)",
  padding: "4px 0",
  width: "3.6%",
  textAlign: "center" as const,
  fontFamily: "ui-monospace, monospace",
};
const head = { ...cell, width: "auto", padding: "4px 8px", color: "var(--muted)" };

export default function Details({ details }: { details: AffineDetails }) {
  if (!details?.plain) return null;
  const { a, b, a_inverse } = details;
  return (
    <div style={{ overflowX: "auto" }}>
      <h3>Key summary</h3>
      <p className="row">
        <span>Encrypt: <span className="mono">C = ({a} &times; P + {b}) mod 26</span></span>
        <span>Inverse: <span className="mono">a<sup>-1</sup> = {a_inverse}</span></span>
        <span>Decrypt: <span className="mono">P = {a_inverse} &times; (C - {b}) mod 26</span></span>
      </p>
      <table style={{ borderCollapse: "collapse", width: "100%", minWidth: 560 }}>
        <tbody>
          <tr>
            <th style={head}>Plain</th>
            {[...details.plain].map((ch, i) => <td key={i} style={cell}>{ch}</td>)}
          </tr>
          <tr>
            <th style={head}>Cipher</th>
            {[...details.cipher].map((ch, i) => (
              <td key={i} style={{ ...cell, background: "var(--code-bg)", fontWeight: 600 }}>{ch}</td>
            ))}
          </tr>
        </tbody>
      </table>
    </div>
  );
}
