interface HillDetails {
  matrix: number[][];
  determinant: number;
  determinant_mod_26: number;
  determinant_inverse: number;
  inverse: number[][];
}

function Matrix({ title, values }: { title: string; values: number[][] }) {
  return (
    <table aria-label={title} style={{ borderCollapse: "collapse" }}>
      <caption>{title}</caption>
      <tbody>{values.map((row, i) => <tr key={i}>{row.map((value, j) => (
        <td key={j} style={{ border: "1px solid var(--border)", padding: "8px 12px", textAlign: "center" }}>{value}</td>
      ))}</tr>)}</tbody>
    </table>
  );
}

export default function Details({ details }: { details: HillDetails }) {
  return (
    <div>
      <h3>Matrix and inverse</h3>
      <div className="row">
        <Matrix title="Key K" values={details.matrix} />
        <Matrix title="Inverse K⁻¹ (mod 26)" values={details.inverse} />
      </div>
      <p>det(K) = {details.determinant}; det(K) mod 26 = {details.determinant_mod_26};
        determinant inverse = {details.determinant_inverse}.</p>
      <p className="muted">Decrypt with P = K⁻¹ × C mod 26. Follow the steps below to see how the inverse and each block are calculated.</p>
    </div>
  );
}
